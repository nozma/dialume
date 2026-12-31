#!/bin/sh
# Run in the project root. Review artifacts only, not approved for production.
set -eu
mkdir -p work
export KICAD_CONFIG_HOME="$PWD/work/settings"
for side in left right sensor; do
  base="hardware/$side/dialume"
  fab="work/fab-check/$side"
  mkdir -p "$fab"
  kicad-cli sch erc --exit-code-violations -o "work/$side.erc" "$base.kicad_sch"
  kicad-cli sch export netlist --format kicadxml -o "work/$side.xml" "$base.kicad_sch"
  kicad-cli pcb drc --refill-zones --schematic-parity --exit-code-violations -o "work/$side.drc" "$base.kicad_pcb"
  kicad-cli pcb export gerbers --check-zones --no-netlist --no-x2 -l F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts -o "$fab/" "$base.kicad_pcb"
  kicad-cli pcb export drill --excellon-separate-th -o "$fab/" "$base.kicad_pcb"
done
python3 scripts/check_link.py
python3 scripts/check_display.py
