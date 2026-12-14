"""The loop: a note goes in, an AI edits the scene, the edit is checked, and
a failed edit goes back to the AI with the exact reason.

    python3 tools/dailies.py scene.blend "give the hero a real jaw" \\
        [--locks locks.json] [--tries 3] [--model claude-sonnet-5-5] [--runs runs/]

Each attempt:
  1. Plan. The editing model sees the note, the scene's objects and
     materials, the locked list and any earlier rejection, and must answer
     with the parts it will touch plus a bpy script.
  2. Scope review. A second model call, with no access to the editor's
     reasoning, sees only the note and the declared parts and says whether
     the scope is the smallest that does the job. Too broad: rejected before
     anything runs. Bare wildcards are rejected by rule.
  3. Gate. tools/gate.py runs the script in headless Nalana and checks the
     scene record, the locks and the picture.
  4. Rejected: the reasons go back to step 1. Accepted: revised.blend is
     kept.

Everything is written under runs/<time>/: the plan, script, gate report and
renders for every attempt, plus ledger.jsonl with one line per attempt.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NALANA = os.environ.get("NALANA", "/Applications/Nalana.app/Contents/MacOS/Nalana")
BROAD = {"*", "objects/*", "materials/*", "objects/**", "scene/*"}

EDIT_PROMPT = """You are editing a 3D scene in Blender 5.1 (Nalana) to answer one director's note.
Change what the note asks for and nothing else.

Note: {note}

Scene objects and materials:
{inventory}

Locked (approved, must not change): {locks}
{feedback}
Answer with one JSON object in a ```json block and nothing after it:
{{"touch": ["objects/<Name>/*" or "materials/<Name>", ...],
  "why": "one sentence: why each part must change for this note",
  "script": "python using bpy that makes the change"}}

Rules: list every part the script changes, using the names above. Change only
those. The script runs headless with the scene already open; don't save, don't
render, don't import anything but bpy, bmesh, math, mathutils."""

SCOPE_PROMPT = """A director gave this note on a 3D scene: {note}

An artist plans to change only these parts: {touch}
Scene parts available: {names}

Is this the smallest set of parts that can answer the note? Lights, camera,
other characters and their materials should not be in it unless the note is
about them. Answer with one JSON object in a ```json block:
{{"ok": true or false, "reason": "one sentence"}}"""


def ask(prompt, model):
    """One headless Claude call; returns the last ```json block, parsed."""
    r = subprocess.run(["claude", "-p", "--model", model], input=prompt,
                       capture_output=True, text=True, timeout=600)
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", r.stdout, re.S)
    if not blocks:
        raise ValueError("no json block in reply: " + r.stdout[-400:])
    return json.loads(blocks[-1])


def nalana(scene, *gate_args):
    r = subprocess.run([NALANA, "-b", scene, "--python", os.path.join(HERE, "gate.py"),
                        "--", *gate_args], capture_output=True, text=True, timeout=900)
    return r.stdout + r.stderr


def main():
    p = argparse.ArgumentParser()
    p.add_argument("scene")
    p.add_argument("note")
    p.add_argument("--locks")
    p.add_argument("--tries", type=int, default=3)
    p.add_argument("--model", default="claude-sonnet-5-5")
    p.add_argument("--runs", default="runs")
    a = p.parse_args()

    run = os.path.join(a.runs, datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    os.makedirs(run)
    inv_path = os.path.join(run, "inventory.json")
    nalana(a.scene, "--inventory", inv_path)
    inv = json.load(open(inv_path))
    names = [f"objects/{o['name']}" for o in inv["objects"]] + \
            [f"materials/{m}" for m in inv["materials"]]
    locks = json.load(open(a.locks))["locked"] if a.locks else []
    ledger = open(os.path.join(run, "ledger.jsonl"), "a")
    feedback = ""

    for n in range(1, a.tries + 1):
        d = os.path.join(run, f"attempt-{n}")
        os.makedirs(d)
        row = {"attempt": n, "note": a.note}
        try:
            plan = ask(EDIT_PROMPT.format(note=a.note, inventory=json.dumps(inv, indent=1),
                                          locks=locks or "none", feedback=feedback), a.model)
        except Exception as e:
            row.update(verdict="no plan", reasons=[str(e)])
            ledger.write(json.dumps(row) + "\n")
            feedback = "\nYour last answer could not be read as JSON. Follow the format.\n"
            continue
        json.dump(plan, open(os.path.join(d, "plan.json"), "w"), indent=1)
        touch = plan.get("touch", [])
        row["touch"] = touch

        if not touch and plan.get("why"):
            # The agent declined (usually a locked asset). That's a question
            # for the director, not something to retry.
            row.update(verdict="needs director", reasons=[plan["why"]])
            ledger.write(json.dumps(row) + "\n")
            print(f"attempt {n}: needs director:", plan["why"])
            return 2
        broad = [t for t in touch if t in BROAD]
        if broad or not touch:
            reasons = [f"scope too broad: {broad}" if broad else "no scope declared"]
        else:
            review = ask(SCOPE_PROMPT.format(note=a.note, touch=touch, names=names), a.model)
            row["scope_review"] = review
            reasons = [] if review.get("ok") else ["scope review: " + review.get("reason", "")]

        if not reasons:
            script = os.path.join(d, "edit.py")
            open(script, "w").write(plan.get("script", ""))
            out = os.path.join(d, "revised.blend")
            gate_args = ["--edit", script, "--allow", *touch, "--out", out, "--render", d]
            if a.locks:
                gate_args += ["--locks", a.locks]
            log = nalana(a.scene, *gate_args)
            open(os.path.join(d, "nalana.log"), "w").write(log)
            line = next((l for l in log.splitlines() if l.startswith("GATE ")), None)
            report = json.loads(line[5:]) if line else {"verdict": "rejected",
                                                        "reasons": ["gate did not report"]}
            row["gate"] = {k: report.get(k) for k in ("changed", "picture", "verdict")}
            reasons = report.get("reasons", [])

        row["verdict"] = "rejected" if reasons else "accepted"
        row["reasons"] = reasons
        ledger.write(json.dumps(row) + "\n")
        ledger.flush()
        print(f"attempt {n}: {row['verdict']}", "; ".join(reasons))
        if not reasons:
            shutil.copy(os.path.join(d, "revised.blend"), os.path.join(run, "revised.blend"))
            print("kept:", os.path.join(run, "revised.blend"))
            return 0
        feedback = ("\nYour previous attempt was rejected for these reasons; fix them:\n- "
                    + "\n- ".join(reasons) + "\n")
    print("no attempt passed; see", run)
    return 1


if __name__ == "__main__":
    sys.exit(main())
