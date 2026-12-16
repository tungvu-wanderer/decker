# Printed parts

`uv run python case/case.py` writes `case/build/`. Positions (board size, nano, power switch, the cover pillar holes) are read from `kicad/decker.kicad_pcb`, so the parts follow the PCB.

| File | What |
|---|---|
| `cover.stl` | controller and battery cover, printed roof-down |
| `foot_bars.stl` | the two MacBook foot bars, printed glue-face-down, feet up |
| `coupon_switch.stl` | switch-fit coupon |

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

The pillars follow the first banime40-case version: a brass M2 female-female standoff (Ø3.15, 8 mm) sits loose in each pocket, standing on the main PCB. The pocket is as deep as the standoff, so the walls stand on the PCB and the roof rests on the standoff. A bolt from below through both PCBs clamps the stack, and a bolt from above through the roof clamps the cover. Bolt heads sit proud. The bottom bolt and the standoff carry the clamping force; the top bolt only holds the cover down onto the standoff, which also holds the roof against the nano's USB-C. The cover is located by the top bolts and the pockets' outer halves. Its back end, around the USB, is held by its own stiffness, as on xiao_256. `scripts/assembly.py` checks the cover and the standoffs against the parts beside them.

The nano's USB-C top is 8 mm above the PCB (caliper, rounded up), so the roof rests on it at the standoff height. `NANO_TOP` in `case.py` (press ribs) stays unset. This assumes low-profile sockets: standard 8.5 mm female headers put the nano at about 12-13 mm, too tall for an 8 mm standoff.

## Foot bars

Like banime40-case's bars, glued flat under the bottom PCB instead of sunk into a tray floor. The feet use banime40-case's tested values, 74 mm apart (4 rows of a 14" MacBook Pro), 2.0 mm wide with rounded ends and a 0.8 mm fillet on the contact edge, 1.4 mm proud of the bar, but run the full 14 mm width of the bar (banime: 12 mm) since the MacBook row gap is continuous.

| Value | Result |
|---|---|
| Bar | 14 x 76 x 1.0 mm plate, centred under the outermost key column at each end (banime's 16 mm would reach the nearest stack-clamp bolt head); 1.0 mm corner radius, matching the feet's rounded ends |
| Feet | one pair per bar, 14 x 2 mm, flush with the bar's edges, on the two foot lines |

With the 1 mm spacer, nothing sticks out under the stack: the LP3 centre posts end 0.2 mm inside the bottom PCB's holes, so the bars are plain plates with no post holes. `scripts/assembly.py` checks the bars against everything below the stack and the bolt heads. Print glue face down, feet up, and glue with CA, as in banime40-case.

PLA feet are hard: a layer of thin tape on the contact face protects the MacBook.

## Assembly check

`uv run python scripts/assembly.py` exports the board from KiCad with every component's 3D model, puts the cover, standoffs and foot bars on it, and writes `assembly/decker.step` for viewing the whole keyboard. It checks:

- the cover against the standoffs, both PCBs and the battery bay (no overlap), and its clearance to every component under it (at least 0.3 mm, then the inner-column diodes at 0.49 mm; the roof rests on the nano's USB-C, which is 8 mm above the PCB)
- the spacers against the pin and lead tails between the PCBs
- the foot bars against the bottom PCB, the M2 bolt heads and anything below the stack (nothing reaches it with the 1 mm spacer)

## Switch-fit coupon

`case/build/coupon_switch.stl`: a 1.6 mm plate with a 2 x 2 grid of `SW_Gateron_LP3` holes at 19.0 mm pitch, read straight from the footprint file. The column engraved `0` has the holes at PCB size; the one engraved `+0.3` has every hole 0.3 mm larger, because printed holes come out undersized. Pass: the switches seat flat on the plate with the pins and pegs through, and keycaps on neighbouring switches clear each other.

Result: positions confirmed. The switches seat only in the `+0.3` column, and snugly, so this printer makes holes about 0.3 mm small (elephant foot). The PCB keeps the nominal sizes, since drilled holes are accurate to about 0.1 mm. The positions also match a Gateron LP 3.0 test on a Horizon PCB with the stock MX footprint, where only the centre hole was too small.
