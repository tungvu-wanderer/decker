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
| Inside height | 8.0 mm, set by the nano's USB-C top (`INSIDE_H`); 9.2 mm overall |
| Pillars | 4, identical, on the `Hole_M2` positions: a 5.8 mm wide block from the PCB to the roof, centred on the bolt, with the outer face flush with the cover's side wall. It reaches 3.2 mm in front of the bolt (at the front pair that is the front wall) and 2.1 mm behind it, which at the middle pair is 0.3 mm short of the nano (y = 40.9 mm). Each holds a thin M2 nut in a slot (below) |
| Nut slot | 4.2 mm wide between the side walls (the nut's flats, 4.0 mm, plus 0.2 mm; printed holes come out about 0.3 mm small, so the flats grip), its closed end 2.4 mm in front of the bolt (half the nut's 4.62 mm corner-to-corner, plus the squish), 1.4 mm high (nut 1.2 mm plus 0.2 mm), from 1.4 to 2.8 mm above the PCB. Walls of 0.8 mm on three sides: both sides and the end towards the front of the board. It opens 2.1 mm behind the bolt, towards the nano at the middle pillars, so the nut slides in along y with the cover upside down and is held by friction on its flats |
| Ledge | 1.4 mm of plastic under the nut with a 2.5 mm square hole, except in its top layer (0.2 mm, at the nut) where the hole is a slit running across the whole slot, wall to wall, 2.5 mm wide. Printed roof-down the ledge starts over the empty nut slot: its first layer is then two bands that bridge between the side walls, anchored at both ends, and the next layer closes the slit down to the square, so nothing hangs free and nothing round has to curl. The nut rests on the two bands, about 4 mm² of its corners (7.6 mm² with a plain 2.5 mm hole). The bolt pulls the nut down onto it, so the ledge clamps the pillar to the PCB and only takes compression |
| Bore | round, Ø2.5 mm above the nut (printed before the slot, so nothing bridges it), blind, to 4.4 mm above the PCB, for the bolt tip. The roof has no holes: nothing shows on top |
| Back wall | 13 mm wide opening, full inside height, for the USB-C plug at any socket height |
| Front wall | 10 x 6 mm notch around the power switch slider |
| Top | 9.2 mm above the PCB |

Each pillar is held by one M2 x 8 flat-head bolt from the bottom plate, through the plate, the PCB and the ledge, into the nut. By calculation the bolt leaves L - 4.2 mm of thread above the PCB top (3.8 mm for M2 x 8: the plate's counterbore is 1.0 mm deep), so it ends 1.2 mm past the nut. The roof rests on the nano's USB-C. The cover is located by the bolts and the walls on the PCB. Its back end, around the USB, is held by its own stiffness. `scripts/assembly.py` checks the cover and the nuts against the parts beside them.

Printed and fitted on the built board. Printed roof-down, the ledge starts as a bridge over the nut slot, like the plate's ceilings.

The nano's USB-C top is 8 mm above the PCB (caliper, rounded up), so the roof rests on it at the inside height. `NANO_TOP` in `case.py` (press ribs) stays unset. This assumes low-profile sockets: standard 8.5 mm female headers put the nano at about 12-13 mm, too tall for the 8 mm inside height.

## Bottom plate

`uv run python case/plate.py` writes `plate.stl` and `plate_coupon.stl`. The plate closes the underside of the main PCB and carries the MacBook feet. It replaces the second PCB, the 1 mm spacers and the foot bars. Printed and fitted: it went on the built board without trouble.

| Value | Result |
|---|---|
| Size | 214 x 76 x 3.6 mm, rests flat on the main PCB's underside; the MacBook feet (14 x 2 x 1.4 mm, four, 74 mm apart: 4 rows of a 14" MacBook Pro) are printed into the other face, so the feet end 5.0 mm below the PCB's underside |
| Pockets | every pocket is 2.6 mm deep (the centre post stands 2.4 mm below the PCB) under a 1.0 mm solid ceiling, so there is one ceiling level and no step. Per switch: a rectangle round its two pins, a bar through its two pegs and a 5.5 mm square for the post, overlapping, with no wall between them (the widest solder joint is 2.7 mm, so a pin gets 3.5 mm, with a 0.4 mm flux margin). A 3.5 mm square per diode lead with plate between the two leads. Pockets less than 0.8 mm apart merge, and any scrap of plate that would be cut off is cut away. The tallest solder joint on the built board is 1.6 mm (a nano pin tail) |
| Other pockets | one slot per row of nano pins, one each for J1 and the power switch. Every pocket is a rectangle with square corners |
| Contact | the rest is solid and rests on bare PCB: about 68 % of the board |
| Bolt holes | 12, Ø2.6 mm, each with a Ø4.4 mm counterbore, 1.0 mm deep, in the laptop face, for an M2 flat head (Ø4.0 x 1.0 mm, Phillips): the head ends flush, and the printed hole comes out about 0.3 mm small. The MacBook only touches the 1.4 mm feet. The 8 clamp holes sit in the solid bars between the rows, the 4 pillar holes next to the nano slots and the front corners. At the middle pair the seat is only 0.16 mm from the nano slot in plan. That is harmless: the 1.0 mm seat and the 2.6 mm slot meet but do not overlap in depth |
| Bolt length | flat head, length under the head: M2 x 6 at the 8 clamps and M2 x 8 at the 4 cover pillars, with thin 1.2 mm nuts, as built. By calculation, with the 3.6 mm plate and the 1.0 mm counterbore, thread above the PCB top is L - 4.2 mm: a clamp's 6 mm bolt goes 0.6 mm past its nut, and a pillar's 8 mm bolt 1.2 mm past its nut (a 6 mm bolt would not reach it) |

Print it upside down, PCB face on the bed: the contact face is flat and the widest pocket is 9.6 mm across, under a 1.0 mm ceiling. PLA, 0.2 mm layers, bridges at 20-30 mm/s with the fan at 100 %. Every pocket is a rectangle with square corners, with nothing round for a ceiling to curl over. The slicer picks each bridge's direction itself, and no setting or model change tried gets every line anchored on plate at both ends: forcing the bridge infill direction to 90° suits the key pockets but would run the nano slots' lines their full 30 mm, and ribbing the ceiling only moved the problem onto the ribs' own hanging wall loops. The prints came out fine regardless.

`plate_coupon.stl` is two cut-outs of the plate (57 x 40 and 40 x 38 mm) to try on the real board first, cut only through solid plate, never through a pocket or a bolt seat: the two inner key columns with the nano slots, J1 and the middle pillars, and the front-right corner (two columns of two rows with a clamp hole and a foot).

## Assembly check

`uv run python scripts/assembly.py --plate` exports the board from KiCad with every component's 3D model, puts the cover, its nuts and the plate on it, and writes `assembly/decker_plate.step` for viewing the whole keyboard. It checks:

- the plate against the main PCB and every component below it (no overlap, at least 0.15 mm clear; the tightest is 0.19 mm), and the lowest point of the build (5.0 mm below the PCB's underside)
- the cover against the nuts, the PCB and the battery bay (no overlap), and its clearance to every component under it (at least 0.3 mm, then the inner-column diodes at 0.49 mm; the roof rests on the nano's USB-C, which is 8 mm above the PCB). The nuts must clear every component by 0.2 mm: the tightest is a middle nut's corner, 0.23 mm from the nano (it sits in the slot's open end)

Without `--plate` it checks the second-PCB stack instead (spacers, foot bars, bottom PCB) and writes `assembly/decker.step`.

## Switch-fit coupon

`case/build/coupon_switch.stl`: a 1.6 mm plate with a 2 x 2 grid of `SW_Gateron_LP3` holes at 19.0 mm pitch, read straight from the footprint file. The column engraved `0` has the holes at PCB size; the one engraved `+0.3` has every hole 0.3 mm larger, because printed holes come out undersized. Pass: the switches seat flat on the plate with the pins and pegs through, and keycaps on neighbouring switches clear each other.

Result: positions confirmed. The switches seat only in the `+0.3` column, and snugly, so this printer makes holes about 0.3 mm small (elephant foot). The PCB keeps the nominal sizes, since drilled holes are accurate to about 0.1 mm.

## Alternative: second PCB and foot bars

Instead of the plate, a second, bare copy of the PCB can be the bottom cover, 1 mm spacers at the 12 M2 holes (the centre posts stand 4.0 mm, more than two stacked 1.6 mm PCBs) and M2 x 6 bolts through both boards, with the foot bars stuck under it. `case.py` still writes the bars, and `scripts/assembly.py` without `--plate` checks this stack. The cover's nut pillars have not been worked out for it: the stack is about 3 mm thicker under the PCB, so the pillar bolts would need to be about that much longer. The bars:

Flat bars stuck under the bottom PCB with double-sided tape. The feet are 74 mm apart (4 rows of a 14" MacBook Pro), 2.0 mm wide with rounded ends and a 0.8 mm fillet on the contact edge, 1.4 mm proud of the bar, and run the full 14 mm width of the bar, since the MacBook row gap is continuous.

| Value | Result |
|---|---|
| Bar | 14 x 76 x 1.0 mm plate, centred under the outermost key column at each end (16 mm would reach the nearest stack-clamp bolt head); 1.0 mm corner radius, matching the feet's rounded ends |
| Feet | one pair per bar, 14 x 2 mm, flush with the bar's edges, on the two foot lines |

With the 1 mm spacer, nothing sticks out under the stack: the LP3 centre posts end 0.2 mm inside the bottom PCB's holes, so the bars are plain plates with no post holes. `scripts/assembly.py` checks the bars against everything below the stack and the bolt heads. Print them feet up.
