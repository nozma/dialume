#!/bin/sh
# Run in the project root. Review artifacts only, not approved for production.
set -eu
cd "$(dirname "$0")/.."
mkdir -p work
export PYTHONPATH="$PWD/scripts"
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
export KICAD_CONFIG_HOME="$PWD/work/settings"
for side in left right sensor; do
  base="hardware/$side/dialume"
  fab="work/fab-check/$side"
  mkdir -p "$fab"
  kicad-cli sch erc --exit-code-violations -o "work/$side.erc" "$base.kicad_sch"
  kicad-cli sch export netlist --format kicadxml -o "work/$side.xml" "$base.kicad_sch"
  kicad-cli pcb drc --refill-zones --schematic-parity --exit-code-violations -o "work/$side.drc" "$base.kicad_pcb"
  kicad-cli pcb export gerbers --check-zones --no-netlist --no-x2 -l F.Cu,B.Cu,F.Paste,B.Paste,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts -o "$fab/" "$base.kicad_pcb"
  kicad-cli pcb export drill --excellon-separate-th -o "$fab/" "$base.kicad_pcb"
done
python3 scripts/check_link.py
python3 scripts/check_display.py

python3 scripts/led_fit_board.py
python3 scripts/prototype_bom.py
python3 scripts/make_pcba.py
python3 scripts/inspect_cpl.py
python3 scripts/review.py
python3 scripts/pcba_edges.py
python3 scripts/check_fab.py
python3 scripts/templates.py
python3 scripts/rgbfw_verify.py --board --hardware-only
