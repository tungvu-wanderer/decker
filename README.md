# decker

Unibody split ortholinear keyboard, 4 x 10 keys, built to sit on top of a 14" MacBook Pro's own keyboard (hence the name).

- 19.0 mm pitch, two 5 x 4 halves with a narrow centre column for the controller and battery
- Gateron low profile 3.0 switches (MX pin layout, larger centre post)
- nice!nano v2 on sockets, LiPo battery next to it, power switch
- Two identical PCBs stacked, one carrying the parts and one as the bottom cover, like [xiao_256](https://github.com/vuanhtung/xiao_256)
- 3D-printed cover over the controller and battery, and printed foot bars glued under the bottom PCB (foot geometry from banime40-case, tested on the MacBook)

Status: firmware and pin plan first, to bench-test the controllers. PCB and printed parts come next.

## Repository

| Path | What |
|---|---|
| `kicad-libraries/decker.pretty/` | footprints: `SW_Gateron_LP3`, `nice_nano_v2` and `Hole_M2` (generated); diode, power switch and battery header copied from xiao_256 |
| `kicad-libraries/decker.3dshapes/` | 3D models for the LP3 switch, the power switch and the nano on its sockets (generated) |
| `scripts/footprints.py` | generates the decker footprints |
| `scripts/models.py` | generates the 3D models (CadQuery) |
| `scripts/schematic.py` | generates `kicad/decker.kicad_sch` and `kicad-libraries/decker.kicad_sym` |
| `scripts/pcb.py` | builds `kicad/decker.kicad_pcb` from the schematic: footprints, nets, placement, outline |
| `scripts/route.py` | routes the board: every trace at a planned position, no autorouter |
| `kicad/` | KiCad project (design rules from xiao_256: 0.25 mm tracks, 0.2 mm clearance) |
| `case/` | 3D-printed parts (CadQuery, `uv run python case/case.py` writes `case/build/`) |
| `scripts/assembly.py` | puts the printed parts on the KiCad board, checks them for overlaps, writes `assembly/decker.step` |
| `pyproject.toml` | Python environment for the CadQuery scripts (`uv run ...` from the repo root) |
| `zmk/config/` | ZMK config: `west.yml` (ZMK v0.3), the `decker` shield and keymap |
| `zmk/build.sh` | firmware build, shared by CI and local builds |
| `.github/workflows/build.yml` | builds the firmware on push; the `.uf2` is in the run's `firmware` artifact |

## Pinout

nice!nano v2 has 2 x 13 pins: a Pro Micro's 2 x 12 plus one more row at the USB end (B− and B+). Seen from the component side, USB at the back edge of the keyboard:

```
                 ┌──── USB-C ────┐
          B−     │               │  B+          battery + (from the power switch)
  R0      D1     │               │  RAW         same net as B+
  R1      D0     │               │  GND
          GND    │               │  RST
          GND    │               │  VCC         unused
  R2      D2     │               │  D21   C9
  R3      D3     │               │  D20   C8
  C0      D4     │               │  D19   C7
  C1      D5     │               │  D18   C6
  C2      D6     │               │  D15   C5
  C3      D7     │               │  D14   spare
  C4      D8     │               │  D16   unused (NFC)
  spare   D9     │               │  D10   unused (NFC)
                 └───────────────┘
```

| Role | Pin | nRF | | Role | Pin | nRF |
|---|---|---|---|---|---|---|
| R0 | D1 | P0.06 | | C5 | D15 | P1.13 |
| R1 | D0 | P0.08 | | C6 | D18 | P1.15 |
| R2 | D2 | P0.17 | | C7 | D19 | P0.02 |
| R3 | D3 | P0.20 | | C8 | D20 | P0.29 |
| C0 | D4 | P0.22 | | C9 | D21 | P0.31 |
| C1 | D5 | P0.24 | | spare | D9 | P1.06 |
| C2 | D6 | P1.00 | | spare | D14 | P1.11 |
| C3 | D7 | P0.11 | | unused | D10, D16 | P0.09, P0.10 (NFC) |
| C4 | D8 | P1.04 | | | | |

- Matrix: 4 rows x 10 columns, `col2row` (diode anode on the column, cathode on the row; rows pulled down).
- Columns run left to right: C0-C4 the left half, C5-C9 the right half.
- D10 and D16 are the NFC pins, which ZMK v0.3 does not switch to GPIO on the nice!nano v2, so they stay unused.
- Battery: battery + → power switch → B+, battery − → B−.
- Pin map source: ZMK v0.3 `app/boards/arm/nice_nano/arduino_pro_micro_pins.dtsi`.
- Pins may still be swapped while routing the PCB; `zmk/config/boards/shields/decker/decker.overlay` follows the final routing.

## PCB

| Value | Result |
|---|---|
| Board | 214.0 x 76 mm, 1.6 mm corner radius |
| Pitch | 19.0 mm, two 5 x 4 halves |
| Centre column | inner key centres 43.0 mm apart (adds 24.0 mm to the grid); its width is set by the battery, nothing stands beside the nano |
| Cover | 23.4 mm wide (20 mm battery + 0.5 mm gaps + 1.2 mm walls), 0.7 mm from the inner DSA caps (keycaps on 19 mm pitch are 0.8 mm apart) |
| M2 holes | all 12 the same `Hole_M2`: 2.2 mm plated, 3.4 mm ring (the standoff base sits on copper, bolt heads overhang onto the mask) |
| Cover pillars | 4 M2 holes, 8.8 mm either side of the column centre: 2 just in front of the nano (y = 37.2 mm from the back edge, clear of the column traces under row 1), 2 at the front (3.2 mm from the front edge), as on xiao_256 |
| Stack clamps | 4 M2 holes per half, where four switches meet |
| nice!nano | 1.5 mm in from the back edge, USB-C at the back |
| Battery bay | 20 x 26.5 mm (for a 20 x 25 mm LiPo), from the middle pillars to the power switch, 0.5 mm in from the cover's inner walls |
| Power switch | SK12D07VG4 at the front edge, slider tip flush with the board edge so nothing catches in a bag (tip taken as 6.2 mm from the pad row: on xiao_256 the pads sit 5.0 mm from the edge and the slider sticks out about 1 mm) |
| Battery leads | J1, on the centre line between the middle pillars: two plated holes (1.0 mm drill, 1.7 mm pad, 2.54 mm apart; + right, − left) with no header fitted. Solder the leads straight into them and cut them flush, so nothing stands up into the cover. The footprint keeps its pin-header name and has no 3D model |
| Diodes | upright beside each switch on the column side, cathode toward the front: 9.5 mm from the key centre, 8.3 mm for the two inner columns (the body clears the 14 mm switch housing by 0.3 mm; the switch courtyard is the housing outline) |

The cover pillars follow the first banime40-case version: a brass M2 female-female standoff (Ø3.15) sits loose in a pocket in each printed pillar, standing on the main PCB. A bolt from below through both PCBs clamps the stack, and a bolt from above through the cover roof clamps the cover; no glue. The standoff length is the cover's inside height, set by the socket.

### Routing

Two layers, 0.25 mm signal tracks, 0.4 mm for B+ / GND / VBAT, 0.6 / 0.3 mm vias. All parts are through-hole on the top side, so the bottom layer only carries traces.

- Columns: a straight line on B.Cu through each column's pin-1 pads.
- Rows: a straight line on F.Cu through each row's diode cathodes, plus an F.Cu link from each switch's pin 2 to its diode's anode.
- Columns to the nano: a via drops each column onto an F.Cu lane in the gap between two switch rows, and the lane runs into a corridor beside the nano. Columns 0-2 and 8-9 use the gap below row 0, columns 3-7 the gap below row 1, ordered so nothing crosses.
- Rows to the nano: the left half's rows switch to B.Cu at the inner diode and climb the left corridor to the left pins; the right half's rows climb the right corridor on B.Cu and cross under the nano between its pins into the same left pins.
- Rows 2 and 3 pass the middle pillars on their outside, between the pillar and the inner diodes, then step in toward the nano.
- Power: GND runs on F.Cu from B− to the battery header; B+ runs on F.Cu from the nano down the column to the power switch; VBAT runs on B.Cu from the header to the switch's COM.

Routing under the battery is fine: the traces are under solder mask and the pouch is insulated.

### Regenerate

    python3 scripts/schematic.py
    KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
    $KPY scripts/pcb.py      # placement; refuses to overwrite a board that has tracks unless given --force
    $KPY scripts/route.py    # replaces every track and via on the board
    uv run python scripts/models.py   # 3D models, before the board if a model changed

Every generated file is stable: rerunning a script with nothing changed writes an identical file, so a diff shows only what changed. Board items get UUIDs derived from what they are (`scripts/stable_ids.py`: footprints by reference, pads by number, tracks by net, layer and end points), and STEP files have their timestamp and part IDs pinned. The exception is `scripts/fab.sh`, whose Gerbers, drill files and PDF carry a creation date, so run it only when ordering boards.

### Fabrication

`scripts/fab.sh` runs DRC (it stops on any violation), then writes:

- `kicad/fab/decker-gerbers.zip`: Gerbers and Excellon drills (PTH and NPTH separate) for JLCPCB
- `kicad/fab/decker-1to1.pdf`: a 1:1 paper print on A4 landscape, with copper, silkscreen, the fab and drawing layers, and holes at their real size. Print at 100 % ("actual size"); the board outline must measure 214.0 x 76 mm.

JLCPCB order: 2 layers, 1.6 mm FR-4, 214.0 x 76 mm, HASL (lead-free) or ENIG, any colour. One keyboard uses two boards (the main board and the bottom cover), so the minimum order of 5 builds two keyboards.

### 3D models

Every footprint links a 3D model, so KiCad's 3D viewer and STEP export show the assembled board. The diode uses KiCad's stock model (`${KICAD10_3DMODEL_DIR}`). The LP3 switch, the power switch, the nano come from `scripts/models.py` and are linked as `${KIPRJMOD}/../kicad-libraries/decker.3dshapes/`, so they work in any clone. The STEP files are committed.

| Model | Source |
|---|---|
| `SK12D07VG4` | Shou Han datasheet drawing (rev 2, 2020-06-17): body 8.7 x 4.4 x 4.7 mm, centred on the pin row; 2 x 2 mm slider, 4 mm out of the body face, 2 mm travel; pins 2.55 mm below |
| `SW_Gateron_LP3` | measured housing (14 x 14 mm) and centre post (Ø4.6, 4.0 mm below); the housing height, stem, pegs and pins are estimates |
| `nice_nano_v2` | 18 x 33.3 mm board on two socket strips; the socket height (3.0 mm), board thickness and USB-C shell are estimates |

Open: measure the LP3's housing height and pin length, and the socket height, and update the estimates in `scripts/models.py`.

## Printed parts

`uv run python case/case.py` writes `case/build/`. Positions (board size, nano, power switch, the cover pillar holes) are read from `kicad/decker.kicad_pcb`, so the parts follow the PCB.

| File | What |
|---|---|
| `cover.stl` | controller and battery cover, printed roof-down |
| `foot_bars.stl` | the two MacBook foot bars, printed glue-face-down, feet up |
| `coupon_switch.stl` | switch-fit coupon |

### Assembly check

`uv run python scripts/assembly.py` exports the board from KiCad with every component's 3D model, puts the cover, standoffs and foot bars on it, and writes `assembly/decker.step` for viewing the whole keyboard. It checks:

- the cover against the standoffs, both PCBs and the battery bay (no overlap), and its clearance to every component under it (at least 0.3 mm, then the inner-column diodes at 0.49 mm; the roof rests on the nano's USB-C, which is 8 mm above the PCB)
- the spacers against the pin and lead tails between the PCBs
- the foot bars against the bottom PCB, the M2 bolt heads and anything below the stack (nothing reaches it with the 1 mm spacer)

### Cover

| Value | Result |
|---|---|
| Outline | 23.4 x 76 mm, the full length of the centre column, 1.2 mm walls, 1.2 mm roof |
| Inside height | 8.0 mm, set by the standoff (`STANDOFF_L` = 8 mm); 9.2 mm overall |
| Pillars | 4, on the `Hole_M2` positions, open on the inside: the side wall is the pillar's outer curve (Ø3.4 mm pocket + 1.2 mm wall). The front pair is solid out to the front corners; the middle pair stops at the back of the pocket, short of the nano. Pocket open at the bottom, 8.0 mm deep; Ø2.5 mm bolt hole through the roof |
| Back wall | 13 mm wide opening, full inside height, for the USB-C plug at any socket height |
| Front wall | 10 x 6 mm notch around the power switch slider |
| Top | about 11.8 mm above the PCB, roughly level with the DSA caps |

The pillars follow the first banime40-case version: a brass M2 female-female standoff (Ø3.15, 8 mm) sits loose in each pocket, standing on the main PCB. The pocket is as deep as the standoff, so the walls stand on the PCB and the roof rests on the standoff. A bolt from below through both PCBs clamps the stack, and a bolt from above through the roof clamps the cover. Bolt heads sit proud. The bottom bolt and the standoff carry the clamping force; the top bolt only holds the cover down onto the standoff, which also holds the roof against the nano's USB-C (measured 8 mm above the PCB, rounded up, so there is no clearance to spare). The cover is located by the top bolts and the pockets' outer halves. Its back end, around the USB, is held by its own stiffness, as on xiao_256. `scripts/assembly.py` checks the cover and the standoffs against the parts beside them.

The nano's USB-C top is 8 mm above the PCB (caliper, rounded up), so the roof rests on it at the standoff height. `NANO_TOP` in `case.py` (press ribs) stays unset. This assumes low-profile sockets: standard 8.5 mm female headers put the nano at about 12-13 mm, too tall for an 8 mm standoff.

### Foot bars

Like banime40-case's bars, glued flat under the bottom PCB instead of sunk into a tray floor. The feet use banime40-case's tested values, 74 mm apart (4 rows of a 14" MacBook Pro), 2.0 mm wide with rounded ends and a 0.8 mm fillet on the contact edge, 1.4 mm proud of the bar, but run the full 14 mm width of the bar (banime: 12 mm) since the MacBook row gap is continuous.

| Value | Result |
|---|---|
| Bar | 14 x 76 x 1.0 mm plate, centred under the outermost key column at each end (banime's 16 mm would reach the nearest stack-clamp bolt head); 1.0 mm corner radius, matching the feet's rounded ends |
| Feet | one pair per bar, 14 x 2 mm, flush with the bar's edges, on the two foot lines |

With the 1 mm spacer, nothing sticks out under the stack: the LP3 centre posts end 0.2 mm inside the bottom PCB's holes, so the bars are plain plates with no post holes. `scripts/assembly.py` checks the bars against everything below the stack and the bolt heads. Print glue face down, feet up, and glue with CA, as in banime40-case.

PLA feet are hard: a layer of thin tape on the contact face protects the MacBook.

### Hardware

- 4 brass M2 female-female round standoffs, Ø3.15 x 8 mm (cover pillars)
- 12 M2 spacers, 1 mm thick, about Ø4 (between the PCBs, at every M2 hole)
- M2 x 6 mm bolts everywhere (pan or low-profile head, so 6 mm is the shank): 2 per pillar (one from each end), 1 per stack clamp (8), plus thin M2 nuts (about 1.2 mm) for the clamps

The stack is 1.6 + 1.0 + 1.6 = 4.2 mm: main PCB, spacer, bottom PCB. The clamp bolts reach through all three plus the thin nut (5.4 mm). The bottom pillar bolts have 1.8 mm in the standoff, the top ones 4.8 mm.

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

## Switch-fit coupon

`case/build/coupon_switch.stl`: a 1.6 mm plate with a 2 x 2 grid of `SW_Gateron_LP3` holes at 19.0 mm pitch, read straight from the footprint file. The column engraved `0` has the holes at PCB size; the one engraved `+0.3` has every hole 0.3 mm larger, because printed holes come out undersized. Pass: the switches seat flat on the plate with the pins and pegs through, and keycaps on neighbouring switches clear each other.

Result: positions confirmed. The switches seat only in the `+0.3` column, and snugly, so this printer makes holes about 0.3 mm small (elephant foot). The PCB keeps the nominal sizes, since drilled holes are accurate to about 0.1 mm. The positions also match a Gateron LP 3.0 test on a Horizon PCB with the stock MX footprint, where only the centre hole was too small.

## Bench test (bare nice!nano)

This needs the test keymap, where every matrix position types a different character, in place of the real one. It is in git history:

```
git show 5be3f17:zmk/config/boards/shields/decker/decker.keymap > zmk/config/boards/shields/decker/decker.keymap
```

```
        C0 C1 C2 C3 C4 | C5 C6 C7 C8 C9
  R0     q  w  e  r  t |  y  u  i  o  p
  R1     a  s  d  f  g |  h  j  k  l  ;
  R2     z  x  c  v  b |  n  m  ,  .  /
  R3     1  2  3  4  5 |  6  7  8  9  0
```

Touch a column pin to a row pin with a jumper wire; with one pair at a time no diode is needed. Never short two column pins together: they are driven outputs.

| Step | What | Pass if |
|---|---|---|
| 1 | Double-tap RST to GND, copy `decker-nice_nano_v2-zmk.uf2` onto the `NICENANO` drive | the Mac sees a keyboard |
| 2 | Ten shorts, each pin used at least once: C0-R0, C1-R1, C2-R2, C3-R3, C4-R0, C5-R1, C6-R2, C7-R3, C8-R0, C9-R1 | types `q s c 4 t h m 8 o l` |
| 3 | Optional: all 40 positions | the grid above |
| 4 | Unplug USB, connect a battery to B+ / B−, pair over Bluetooth | pairs, battery level shows on the Mac, step 2 still works |
| 5 | Plug USB back in with the battery connected | charging LED on |

## Keymap

`zmk/config/boards/shields/decker/decker.keymap` is the banime40 QMK keymap (`qmk_banime40`, `keymaps/tungvu`) ported to ZMK: the same three layers and hold-tap timing. FN2 also has what the wireless board needs: Bluetooth hosts 1-3 on Z, X, C, USB/Bluetooth output toggle on N, Bluetooth clear on `.`, ZMK Studio unlock on `/`, and the bootloader on Q (there is no reset button).

## Firmware

Built by GitHub Actions on push, in ZMK's build image. ZMK Studio is enabled (USB).

ZMK's reusable workflow can't build from a nested config folder, so `zmk/build.sh` copies `zmk/config` into a separate west workspace and builds there. The same script builds locally, from the repository root:

    docker run --rm -v "$PWD:/repo" -v decker-zmk-ws:/ws -e ZMK_WS=/ws \
      zmkfirmware/zmk-build-arm:stable /repo/zmk/build.sh /repo/zmk/build

The `decker-zmk-ws` volume keeps the west workspace between runs. The `.uf2` lands in `zmk/build/`.

## License

Copyright (c) 2026 Tung Vu. Licensed under [CC BY-SA 4.0](LICENSE).
