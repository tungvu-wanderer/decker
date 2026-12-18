# Printed parts

`uv run python case/plate.py` writes the bottom plate, and `uv run python case/case.py` the cover and the rest, both into `case/build/`. Positions (board size, nano, power switch, the cover pillar holes) are read from `kicad/decker.kicad_pcb`, so the parts follow the PCB.

| File | What |
|---|---|
| `plate.stl` | bottom plate with the MacBook feet, printed upside down |
| `plate_coupon.stl` | two cut-outs of the plate, to try on the real board first |
| `cover.stl` | controller and battery cover, printed roof-down |
| `coupon_switch.stl` | switch-fit coupon |
| `foot_bars.stl` | the two MacBook foot bars, for the [second-PCB alternative](#alternative-second-pcb-and-foot-bars) only |

The keycaps are not generated here; see the [parts list](../README.md#parts).

## Cover

| Value | Result |
|---|---|
| Outline | 23.4 x 76 mm, the full length of the centre column, 1.2 mm walls, 1.2 mm roof |
| Inside height | 8.0 mm, set by the standoff (`STANDOFF_L` = 8 mm); 9.2 mm overall |
| Pillars | 4, on the `Hole_M2` positions, open on the inside: the side wall is the pillar's outer curve (Ø3.4 mm pocket + 1.2 mm wall). The front pair is solid out to the front corners; the middle pair stops at the back of the pocket, short of the nano. Pocket open at the bottom, 8.0 mm deep; Ø2.5 mm bolt hole through the roof |
| Back wall | 13 mm wide opening, full inside height, for the USB-C plug at any socket height |
| Front wall | 10 x 6 mm notch around the power switch slider |
| Top | 9.2 mm above the PCB |

In each pillar, a brass M2 female-female standoff (Ø3.15, 8 mm) sits loose in each pocket, standing on the main PCB. The pocket is as deep as the standoff, so the walls stand on the PCB and the roof rests on the standoff. A bolt from below through the plate and the PCB clamps the stack, and a bolt from above through the roof clamps the cover. Bolt heads sit proud. The bottom bolt and the standoff carry the clamping force; the top bolt only holds the cover down onto the standoff, which also holds the roof against the nano's USB-C. The cover is located by the top bolts and the pockets' outer halves. Its back end, around the USB, is held by its own stiffness. `scripts/assembly.py` checks the cover and the standoffs against the parts beside them.

The nano's USB-C top is 8 mm above the PCB (caliper, rounded up), so the roof rests on it at the standoff height. `NANO_TOP` in `case.py` (press ribs) stays unset. This assumes low-profile sockets: standard 8.5 mm female headers put the nano at about 12-13 mm, too tall for an 8 mm standoff.

## Bottom plate

`uv run python case/plate.py` writes `plate.stl` and `plate_coupon.stl`. The plate closes the underside of the main PCB and carries the MacBook feet. It replaces the second PCB, the 1 mm spacers and the foot bars. Printed and fitted: it went on the built board without trouble.

| Value | Result |
|---|---|
| Size | 214 x 76 x 3.6 mm, rests flat on the main PCB's underside; the MacBook feet (14 x 2 x 1.4 mm, four, 74 mm apart: 4 rows of a 14" MacBook Pro) are printed into the other face, so the feet end 5.0 mm below the PCB's underside |
| Pockets | every pocket is 2.6 mm deep (the centre post stands 2.4 mm below the PCB) under a 1.0 mm solid ceiling, so there is one ceiling level and no step. Per switch: a rectangle round its two pins, a bar through its two pegs and a 5.5 mm square for the post, overlapping, with no wall between them (the widest solder joint is 2.7 mm, so a pin gets 3.5 mm, with a 0.4 mm flux margin). A 3.5 mm square per diode lead with plate between the two leads. Pockets less than 0.8 mm apart merge, and any scrap of plate that would be cut off is cut away. The tallest solder joint on the built board is 1.6 mm (a nano pin tail) |
| Other pockets | one slot per row of nano pins, one each for J1 and the power switch. Every pocket is a rectangle with square corners |
| Contact | the rest is solid and rests on bare PCB: about 68 % of the board |
| Bolt holes | 12, Ø2.6 mm, each with a countersink in the laptop face (Ø4.2 mm straight for 0.4 mm, then a 90° cone) for an M2 countersunk head. The head ends about 0.4 mm below the face (measured), and the MacBook only touches the 1.4 mm feet, so that is fine. The 8 clamp holes sit in the solid bars between the rows, the 4 pillar holes next to the nano slots and the front corners. At the middle pair the seat is only 0.26 mm from the nano slot in plan, the thinnest wall in the plate: if it breaks, the slot just opens into the seat |
| Bolt length | M2 x 8 countersunk. Measured on the finished plate: 1.8 mm of thread above a 1.2 mm thin nut on a clamp, so about 3.0 mm above the PCB top. At the pillars that is about 3.0 mm into the 8 mm standoff, and the M2 x 6 bolt from above (pan head, 1.2 mm roof) has 4.8 mm below the roof, so the two end 0.2 mm apart. An earlier 3.2 mm coupon (head 1.0 mm down, no nut) measured 5-6 mm above the PCB top. Predicting this from the head geometry is off by about 1 mm, so go by the measurement |

Print it upside down, PCB face on the bed: the contact face is flat and the widest pocket is 9.6 mm across, under a 1.0 mm ceiling. PLA, 0.2 mm layers, bridges at 20-30 mm/s with the fan at 100 %. Every pocket is a rectangle with square corners, with nothing round for a ceiling to curl over. The slicer picks each bridge's direction itself, and no setting or model change tried gets every line anchored on plate at both ends: forcing the bridge infill direction to 90° suits the key pockets but would run the nano slots' lines their full 30 mm, and ribbing the ceiling only moved the problem onto the ribs' own hanging wall loops. The prints came out fine regardless.

`plate_coupon.stl` is two cut-outs of the plate (57 x 40 and 40 x 38 mm) to try on the real board first, cut only through solid plate, never through a pocket or a bolt seat: the two inner key columns with the nano slots, J1 and the middle pillars, and the front-right corner (two columns of two rows with a clamp hole and a foot).

## Assembly check

`uv run python scripts/assembly.py --plate` exports the board from KiCad with every component's 3D model, puts the cover, standoffs and plate on it, and writes `assembly/decker_plate.step` for viewing the whole keyboard. It checks:

- the plate against the main PCB and every component below it (no overlap, at least 0.15 mm clear; the tightest is 0.19 mm), and the lowest point of the build (5.0 mm below the PCB's underside)
- the cover against the standoffs, the PCB and the battery bay (no overlap), and its clearance to every component under it (at least 0.3 mm, then the inner-column diodes at 0.49 mm; the roof rests on the nano's USB-C, which is 8 mm above the PCB)

Without `--plate` it checks the second-PCB stack instead (spacers, foot bars, bottom PCB) and writes `assembly/decker.step`.

## Switch-fit coupon

`case/build/coupon_switch.stl`: a 1.6 mm plate with a 2 x 2 grid of `SW_Gateron_LP3` holes at 19.0 mm pitch, read straight from the footprint file. The column engraved `0` has the holes at PCB size; the one engraved `+0.3` has every hole 0.3 mm larger, because printed holes come out undersized. Pass: the switches seat flat on the plate with the pins and pegs through, and keycaps on neighbouring switches clear each other.

Result: positions confirmed. The switches seat only in the `+0.3` column, and snugly, so this printer makes holes about 0.3 mm small (elephant foot). The PCB keeps the nominal sizes, since drilled holes are accurate to about 0.1 mm.

## Alternative: second PCB and foot bars

Instead of the plate, a second, bare copy of the PCB can be the bottom cover, 1 mm spacers at the 12 M2 holes (the centre posts stand 4.0 mm, more than two stacked 1.6 mm PCBs) and M2 x 6 bolts through both boards, with the foot bars stuck under it. `case.py` still writes the bars, and `scripts/assembly.py` without `--plate` checks this stack. The bars:

Flat bars stuck under the bottom PCB with double-sided tape. The feet are 74 mm apart (4 rows of a 14" MacBook Pro), 2.0 mm wide with rounded ends and a 0.8 mm fillet on the contact edge, 1.4 mm proud of the bar, and run the full 14 mm width of the bar, since the MacBook row gap is continuous.

| Value | Result |
|---|---|
| Bar | 14 x 76 x 1.0 mm plate, centred under the outermost key column at each end (16 mm would reach the nearest stack-clamp bolt head); 1.0 mm corner radius, matching the feet's rounded ends |
| Feet | one pair per bar, 14 x 2 mm, flush with the bar's edges, on the two foot lines |

With the 1 mm spacer, nothing sticks out under the stack: the LP3 centre posts end 0.2 mm inside the bottom PCB's holes, so the bars are plain plates with no post holes. `scripts/assembly.py` checks the bars against everything below the stack and the bolt heads. Print them feet up.
