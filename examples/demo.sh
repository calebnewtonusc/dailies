#!/bin/bash
# One note, two edits, one gate. Run from the repo root:
#   NALANA=/Applications/Nalana.app/Contents/MacOS/Nalana examples/demo.sh /tmp/svlab
set -u
NALANA="${NALANA:-/Applications/Nalana.app/Contents/MacOS/Nalana}"
OUT="${1:-/tmp/svlab}"
mkdir -p "$OUT"

"$NALANA" -b --factory-startup --python examples/make_scene.py -- "$OUT/scene.blend" >/dev/null

echo "== clean edit: reshape the face only"
"$NALANA" -b "$OUT/scene.blend" --python tools/gate.py -- \
  --edit examples/fix_face.py --allow 'objects/Hero_Head/*' --out "$OUT/clean.blend" | grep '^GATE'
echo "exit $?  (saved: $(test -f "$OUT/clean.blend" && echo yes || echo no))"

echo "== sloppy edit: fixes the face, then brightens the key and recolors the robe"
"$NALANA" -b "$OUT/scene.blend" --python tools/gate.py -- \
  --edit examples/sloppy_fix.py --allow 'objects/Hero_Head/*' --out "$OUT/sloppy.blend" | grep '^GATE'
echo "(saved: $(test -f "$OUT/sloppy.blend" && echo yes || echo no))"
