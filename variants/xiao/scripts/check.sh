set -e
export KICAD_CONFIG_HOME=$PWD/work/settings
f=hardware/right/dialume
kicad-cli sch erc --exit-code-violations -o work/r.erc $f.kicad_sch
kicad-cli pcb drc --refill-zones --schematic-parity --exit-code-violations -o work/r.drc $f.kicad_pcb
