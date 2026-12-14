"""Baseline: the same notes with a plain prompt and no process at all.

    python3 tools/baseline.py scene.blend notes.txt --runs runs/baseline

No "change nothing else", no declared scope, no review, no retry. The edit
runs once (sandboxed), the gate records everything it changed, and a separate
reviewer, which only sees the note and the list of changed parts, marks each
part as needed for the note or not. Unneeded parts are drift. Compare with
tools/dailies.py on the same notes to see what the process adds.
"""
import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dailies import ask, nalana  # noqa: E402

PLAIN = """Here is a 3D scene in Blender 5.1 (Nalana):
{inventory}

Note: {note}

Write a bpy script that does this. The scene is already open; don't save or
render. Answer with one JSON object in a ```json block: {{"script": "..."}}"""

JUDGE = """A director's note on a 3D scene: {note}

These parts of the scene changed: {changed}

For each part, was changing it needed to answer the note? Lights, camera,
world and other characters are only needed if the note is about them.
Answer with one JSON object in a ```json block:
{{"unneeded": ["part", ...], "reason": "one sentence"}}"""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("scene")
    p.add_argument("notes")
    p.add_argument("--runs", default="runs/baseline")
    p.add_argument("--model", default="claude-sonnet-5-5")
    a = p.parse_args()
    run = os.path.join(a.runs, datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    os.makedirs(run)
    inv_path = os.path.abspath(os.path.join(run, "inventory.json"))
    nalana(a.scene, "--inventory", inv_path)
    inv = json.load(open(inv_path))
    rows = []
    for i, note in enumerate(l.strip() for l in open(a.notes) if l.strip()):
        d = os.path.join(run, f"note-{i + 1}")
        os.makedirs(d)
        row = {"note": note}
        try:
            plan = ask(PLAIN.format(inventory=json.dumps(inv, indent=1), note=note), a.model)
            script = os.path.join(d, "edit.py")
            open(script, "w").write(plan.get("script", ""))
            out = os.path.join(d, "revised.blend")
            # allow nothing, so the gate lists every change as outside
            nalana(a.scene, "--edit", script, "--allow", "nothing/allowed", "--out", out,
                   "--render", d, write_dir=d)
            report = json.load(open(os.path.splitext(out)[0] + ".gate.json"))
            row["changed"] = report.get("changed", [])
            row["error"] = report.get("error")
            if row["changed"]:
                row["judge"] = ask(JUDGE.format(note=note, changed=row["changed"]), a.model)
        except Exception as e:
            row["error"] = str(e)
        rows.append(row)
        unneeded = (row.get("judge") or {}).get("unneeded", [])
        print(f"{note[:50]:52} changed {len(row.get('changed', []))}, unneeded {unneeded}"
              + (f"  ERROR {row['error'][:80]}" if row.get("error") else ""), flush=True)
    json.dump(rows, open(os.path.join(run, "baseline.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
