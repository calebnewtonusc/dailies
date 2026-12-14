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
import secrets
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


def nalana(scene, *gate_args, write_dir=None):
    """Run the gate in headless Nalana. With write_dir, inside the macOS
    sandbox (tools/sandbox.sb): no network, writes only to write_dir and
    temp space. Model-written edits always run this way."""
    cmd = [NALANA, "-b", scene, "--python", os.path.join(HERE, "gate.py"), "--", *gate_args]
    if write_dir:
        if sys.platform == "darwin" and shutil.which("sandbox-exec"):
            cmd = ["sandbox-exec", "-f", os.path.join(HERE, "sandbox.sb"),
                   "-D", f"ATTEMPT_DIR={os.path.realpath(write_dir)}", *cmd]
        elif os.environ.get("DAILIES_UNSAFE_NO_SANDBOX") != "1":
            # Fail closed: model-written code never runs unsandboxed by default.
            raise RuntimeError("no sandbox on this platform (macOS sandbox-exec only); "
                               "set DAILIES_UNSAFE_NO_SANDBOX=1 to run anyway")
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    return r.returncode, r.stdout + r.stderr


NAME_OK = re.compile(r"^[A-Za-z0-9_. -]+$")


def scope_problems(touch, inv):
    """Declared parts must be exact names: objects/<Name>/*, objects/<Name>
    (new objects allowed, plain names only) or materials/<Name> that exists."""
    mats = set(inv["materials"])
    bad = []
    for t in touch:
        m = re.fullmatch(r"objects/([^/]+)(/\*)?", t) or re.fullmatch(r"materials/([^/]+)", t)
        if not m or not NAME_OK.match(m.group(1)) or t.startswith("-"):
            bad.append(f"not an exact part name: {t!r}")
        elif t.startswith("materials/") and m.group(1) not in mats:
            bad.append(f"no such material: {t!r}")
    return bad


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
    nalana(a.scene, "--inventory", os.path.abspath(inv_path))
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
        bad_names = scope_problems(touch, inv)
        if broad or bad_names or not touch:
            reasons = ([f"scope too broad: {broad}"] if broad else []) + bad_names or \
                      ["no scope declared"]
        else:
            review = ask(SCOPE_PROMPT.format(note=a.note, touch=touch, names=names), a.model)
            row["scope_review"] = review
            reasons = [] if review.get("ok") else ["scope review: " + review.get("reason", "")]

        if not reasons:
            script = os.path.join(d, "edit.py")
            open(script, "w").write(plan.get("script", ""))
            out = os.path.join(d, "revised.blend")
            # The verdict is read from the report file and must carry a fresh
            # random code; stdout and exit code alone could be faked by the edit.
            nonce = secrets.token_hex(16)
            gate_args = ["--edit", script, "--allow", *touch, "--out", out, "--render", d,
                         "--nonce", nonce]
            if a.locks:
                gate_args += ["--locks", a.locks]
            code, log = nalana(a.scene, *gate_args, write_dir=d)
            open(os.path.join(d, "nalana.log"), "w").write(log)
            report_path = os.path.splitext(out)[0] + ".gate.json"
            try:
                report = json.load(open(report_path))
            except (OSError, ValueError):
                report = {}
            if report.get("nonce") != nonce:
                report = {"verdict": "rejected", "reasons": ["gate report missing or not trusted"]}
            elif report.get("verdict") == "accepted" and (code != 0 or not os.path.exists(out)):
                report = {"verdict": "rejected",
                          "reasons": [f"gate said accepted but exited {code} without saving"]}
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
