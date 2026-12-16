# PCB

One board design, used twice: the main board carries the parts, and a second bare one is the bottom cover. All commands run from the repository root.

## Board

| Value | Result |
|---|---|
| Board | 214.0 x 76 mm, 1.6 mm corner radius |
| Pitch | 19.0 mm, two 5 x 4 halves |
| Centre column | inner key centres 43.0 mm apart (adds 24.0 mm to the grid); its width is set by the battery, nothing stands beside the nano |
| Cover | 23.4 mm wide (20 mm battery + 0.5 mm gaps + 1.2 mm walls) |
| M2 holes | all 12 the same `Hole_M2`: 2.2 mm plated, 3.4 mm ring (the standoff base sits on copper, bolt heads overhang onto the mask) |
| Cover pillars | 4 M2 holes, 8.8 mm either side of the column centre: 2 just in front of the nano (y = 37.2 mm from the back edge, clear of the column traces under row 1), 2 at the front (3.2 mm from the front edge), as on xiao_256 |
| Stack clamps | 4 M2 holes per half, where four switches meet |
| nice!nano | 1.5 mm in from the back edge, USB-C at the back |
| Battery bay | 20 x 26.5 mm (for a 20 x 25 mm LiPo), from the middle pillars to the power switch, 0.5 mm in from the cover's inner walls |
| Power switch | SK12D07VG4 at the front edge, slider tip flush with the board edge so nothing catches in a bag (tip taken as 6.2 mm from the pad row: on xiao_256 the pads sit 5.0 mm from the edge and the slider sticks out about 1 mm) |
| Battery leads | J1, on the centre line between the middle pillars: two plated holes (1.0 mm drill, 1.7 mm pad, 2.54 mm apart; + right, − left) with no header fitted. Solder the leads straight into them and cut them flush, so nothing stands up into the cover. The footprint keeps its pin-header name and has no 3D model |
| Diodes | upright beside each switch on the column side, cathode toward the front: 9.5 mm from the key centre, 8.3 mm for the two inner columns (the body clears the 14 mm switch housing by 0.3 mm; the switch courtyard is the housing outline) |

The cover pillars follow the first banime40-case version: a brass M2 female-female standoff (Ø3.15) sits loose in a pocket in each printed pillar, standing on the main PCB. A bolt from below through both PCBs clamps the stack, and a bolt from above through the cover roof clamps the cover; no glue. See [case/](../case/README.md#cover).


## Routing

Two layers, 0.25 mm signal tracks, 0.4 mm for B+ / GND / VBAT, 0.6 / 0.3 mm vias. All parts are through-hole on the top side, so the bottom layer only carries traces.

- Columns: a straight line on B.Cu through each column's pin-1 pads.
- Rows: a straight line on F.Cu through each row's diode cathodes, plus an F.Cu link from each switch's pin 2 to its diode's anode.
- Columns to the nano: a via drops each column onto an F.Cu lane in the gap between two switch rows, and the lane runs into a corridor beside the nano. Columns 0-2 and 8-9 use the gap below row 0, columns 3-7 the gap below row 1, ordered so nothing crosses.
- Rows to the nano: the left half's rows switch to B.Cu at the inner diode and climb the left corridor to the left pins; the right half's rows climb the right corridor on B.Cu and cross under the nano between its pins into the same left pins.
- Rows 2 and 3 pass the middle pillars on their outside, between the pillar and the inner diodes, then step in toward the nano.
- Power: GND runs on F.Cu from B− to J1; B+ runs on F.Cu from the nano down the column to the power switch; VBAT runs on B.Cu from J1 to the switch's COM.

Routing under the battery is fine: the traces are under solder mask and the pouch is insulated.

## Footprints

`SW_Gateron_LP3`: Gateron low profile 3.0, 5-pin. Same pins and side pegs as an MX switch, but the centre post is larger, so the stock MX footprint does not fit.

| Measured | Value |
|---|---|
| Centre post | Ø4.6 mm, 4.0 mm below the housing |
| Housing on the PCB | 14 x 14 mm |
| Side pegs | yes, MX position |

| Hole | Position (mm) | Drill (mm) |
|---|---|---|
| Centre post | 0, 0 | 5.0 (post + 0.2 per side) |
| Side pegs | ±5.08, 0 | 1.75 |
| Pin 1 / pin 2 | -3.81, -2.54 / 2.54, -5.08 | 1.5 |

The centre post sticks out 4.0 mm, more than two stacked 1.6 mm PCBs (3.2 mm), so the 1 mm spacer between the boards (4.2 mm stack) keeps it inside the bottom PCB's hole.

`nice_nano_v2`: 2 x 13 pins on 15.24 mm rows, component side up, USB toward the back edge. Pads 1-13 run down the left column, 14-26 up the right.

## 3D models

Every footprint links a 3D model, so KiCad's 3D viewer and STEP export show the assembled board. The diode uses KiCad's stock model (`${KICAD10_3DMODEL_DIR}`). The LP3 switch, the power switch, and the nano come from `scripts/models.py` and are linked as `${KIPRJMOD}/../kicad-libraries/decker.3dshapes/`, so they work in any clone. The STEP files are committed.

| Model | Source |
|---|---|
| `SK12D07VG4` | Shou Han datasheet drawing (rev 2, 2020-06-17): body 8.7 x 4.4 x 4.7 mm, centred on the pin row; 2 x 2 mm slider, 4 mm out of the body face, 2 mm travel; pins 2.55 mm below |
| `SW_Gateron_LP3` | measured housing (14 x 14 mm) and centre post (Ø4.6, 4.0 mm below); the housing height, stem, pegs and pins are estimates |
| `nice_nano_v2` | 18 x 33.3 mm board on two socket strips; the USB-C top is measured (8 mm above the PCB); the socket height (3.0 mm) and board thickness are estimates |

The LP3's housing height and pin length are still unmeasured.

## Regenerating

    python3 scripts/schematic.py
    KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
    $KPY scripts/pcb.py      # placement; refuses to overwrite a board that has tracks unless given --force
    $KPY scripts/route.py    # replaces every track and via on the board
    uv run python scripts/models.py   # 3D models, before the board if a model changed

Every generated file is stable: rerunning a script with nothing changed writes an identical file, so a diff shows only what changed. Board items get UUIDs derived from what they are (`scripts/stable_ids.py`: footprints by reference, pads by number, tracks by net, layer and end points), and STEP files have their timestamp and part IDs pinned. The exception is `scripts/fab.sh`, whose Gerbers, drill files and PDF carry a creation date, so run it only when ordering boards.

## Ordering

`scripts/fab.sh` runs DRC (it stops on any violation), then writes:

- `kicad/fab/decker-gerbers.zip`: Gerbers and Excellon drills (PTH and NPTH separate) for JLCPCB
- `kicad/fab/decker-1to1.pdf`: a 1:1 paper print on A4 landscape, with copper, silkscreen, the fab and drawing layers, and holes at their real size. Print at 100 % ("actual size"); the board outline must measure 214.0 x 76 mm.

JLCPCB order: 2 layers, 1.6 mm FR-4, 214.0 x 76 mm, HASL (lead-free) or ENIG, any colour. One keyboard uses two boards (the main board and the bottom cover), so the minimum order of 5 builds two keyboards.
