#!/usr/bin/env bash
# Fabrication outputs for kicad/decker.kicad_pcb.
#
#     scripts/fab.sh
#
# kicad/fab/decker-gerbers.zip   Gerbers + Excellon drills for JLCPCB (2 layers, Protel extensions)
# kicad/fab/decker-1to1.pdf      1:1 paper print: copper, silkscreen, fab and drawing layers, holes
#                                at their real size. Print at 100 % / "actual size"; the board
#                                outline must measure 219.55 x 76 mm.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CLI="${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}"
PCB="$ROOT/kicad/decker.kicad_pcb"
FAB="$ROOT/kicad/fab"
GERBERS="$FAB/gerbers"

rm -rf "$GERBERS"
mkdir -p "$GERBERS"

"$CLI" pcb drc --schematic-parity --exit-code-violations -o "$FAB/drc.rpt" "$PCB"

"$CLI" pcb export gerbers -o "$GERBERS" \
    -l F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
    --subtract-soldermask "$PCB"
"$CLI" pcb export drill -o "$GERBERS/" --format excellon --excellon-units mm \
    --excellon-separate-th "$PCB"

rm -f "$FAB/decker-gerbers.zip"
(cd "$GERBERS" && zip -q "$FAB/decker-gerbers.zip" ./*)

"$CLI" pcb export pdf -o "$FAB/decker-1to1.pdf" --mode-single --scale 1 --black-and-white \
    --drill-shape-opt 2 -l F.Cu,F.SilkS,F.Fab,Dwgs.User,Edge.Cuts "$PCB"

echo "wrote kicad/fab/decker-gerbers.zip and kicad/fab/decker-1to1.pdf"
