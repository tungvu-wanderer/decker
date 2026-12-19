"""3D-printed parts for decker.

    uv run python case/case.py     # writes case/build/

cover.stl          controller and battery cover, printed roof-down
foot_bars.stl      two MacBook foot bars, taped under the bottom PCB, printed feet up
coupon_switch.stl  switch-fit coupon (2 x 2 SW_Gateron_LP3 holes, nominal and +HOLE_COMP)

scripts/assembly.py places these parts on the KiCad board and checks them for overlaps.

Positions (board size, nano, power switch, the cover pillar holes) are read from
kicad/decker.kicad_pcb, so the parts follow the PCB.

Frame: typing view, x right, y up, origin at the PCB's front-left corner, z up from the main PCB's
top face (the bottom PCB is below z = -PCB_T - SPACER).
"""
import math
import re
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parent.parent
FOOTPRINT = ROOT / "kicad-libraries" / "decker.pretty" / "SW_Gateron_LP3.kicad_mod"
PCB_FILE = ROOT / "kicad" / "decker.kicad_pcb"
OUT_DIR = Path(__file__).resolve().parent / "build"
KICAD_ORIGIN = (20.0, 20.0)   # where scripts/pcb.py puts the board's back-left corner

PITCH = 19.0
PCB_T = 1.6
SPACER = 1.0           # between the two PCBs, at every M2 hole: the stack is 4.2 mm, so the LP3
                       # centre post (4.0 below the housing) ends inside the bottom PCB's hole

# --- switch-fit coupon --------------------------------------------------------------------
HOLE_COMP = 0.3        # added to every hole diameter in the right column
LABEL_BAND = 6.0       # strip under the switches for the engraved labels
LABEL_DEPTH = 0.4

# --- cover: each pillar holds a thin M2 nut in a slot, the bolt comes up from the bottom plate ---
INSIDE_H = 8.0                 # the nano's USB-C top is 8 mm above the PCB and the roof rests on it
COVER_Z0 = 0.0                 # the walls and pillars stand on the PCB
ROOF = 1.2
BOLT_D = 2.5                   # the ledge's square hole and the blind bore above the nut
NUT_AF, NUT_T = 4.0, 1.2       # thin M2 nut: across flats, thickness
LEDGE = 1.4                    # plastic between the nut and the PCB: the nut pulls the pillar down through it
SLOT_H = NUT_T + 0.2
SLOT_W = NUT_AF + 0.2          # between the side walls: the nut's flats; the printed hole comes out about 0.3 smaller
SLOT_L = 4.85                  # along the slot, to the closed end: the nut's corners (4.62) plus the squish
BORE_TOP = 4.4                 # blind bore above the nut for the bolt tip (M2 x 8: about 3.8 above the PCB)
SLOT_OPEN = NUT_AF / 2 + 0.1    # from the bolt to the slot's open end (the nut's corner pokes out 0.2 mm)
SLIT_H = 0.2                   # the ledge's first layer over the nut slot: a slit across the whole slot
PILLAR_WALL = 0.8              # plastic around the slot: both side walls and the closed end
WALL = 1.2
NN_W, NN_L, NN_CLEAR = 18.0, 33.3, 0.3
# The battery sets the width (nothing stands beside the nano). Open pillars, two at the front
# corners and two just in front of the nano: no plastic on their inner side, the pillar's outer
# curve (pocket + WALL) is the cover's side wall. Matches scripts/pcb.py.
BATTERY_W, BAY_TO_WALL = 20.0, 0.5
COVER_HALF = BATTERY_W / 2 + BAY_TO_WALL + WALL     # 11.7
COVER_R = 1.0                  # vertical edge fillet
USB_NOTCH_W = 13.0             # full-height opening in the back wall
PWR_NOTCH_W, PWR_NOTCH_H = 10.0, 6.0   # front wall, around the power switch slider
# Set to the measured height of the nano's top above the PCB (on its socket) to add press ribs;
# None leaves the roof flat at the inside height.
NANO_TOP = None
PRESS = 0.2                    # rib interference with the nano

# --- foot bars: MacBook feet (tested on the 14" MBP) ----------------------
FOOT_SPAN = 74.0       # between the two foot lines, centred front to back
FOOT_W = 2.0
FOOT_H = 1.4           # proud of the bar's underside
FOOT_FILLET = 0.8
# Each bar is a plain plate taped under the bottom PCB, centred under the outermost key column.
# Nothing sticks out under the stack with the spacer, so the bar needs no post holes.
BAR_W, BAR_T = 14.0, 1.0      # 16 would reach the nearest stack-clamp bolt head
FOOT_L = BAR_W         # the full width of the bar; the MacBook row gap is continuous
BAR_R = FOOT_W / 2     # same as the foot's rounded end, which sits centred FOOT_W / 2 from the bar's end


# ------------------------------------------------------------------------------------------
def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


def cyl(x, y, r, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(z1 - z0)


def union_all(parts):
    out = None
    for p in parts:
        out = p if out is None else out.union(p)
    return out


def board_info():
    """Board size and footprint positions from the KiCad board, in this file's frame."""
    s = PCB_FILE.read_text()
    xs, ys = [], []
    for m in re.finditer(r'\(gr_(?:line|arc)\s.*?\(layer "Edge\.Cuts"\)', s, re.S):
        for p in re.finditer(r'\((?:start|end|mid) ([-\d.]+) ([-\d.]+)\)', m.group(0)):
            xs.append(float(p.group(1))); ys.append(float(p.group(2)))
    x0, y0 = min(xs), min(ys)
    w, h = max(xs) - x0, max(ys) - y0
    fps = {}
    for m in re.finditer(r'\(footprint "([^"]+)"\s*\(layer "[^"]+"\)\s*\(uuid "[^"]+"\)\s*'
                         r'\(at ([-\d.]+) ([-\d.]+)[^)]*\).*?\(property "Reference" "([^"]+)"', s, re.S):
        name, x, y, ref = m.group(1), float(m.group(2)), float(m.group(3)), m.group(4)
        fps[ref] = (name, x - x0, h - (y - y0))
    return w, h, fps


def footprint_holes(path):
    """(x, y, drill) of every hole in a .kicad_mod, converted to y up."""
    pads = re.findall(r'\(pad "[^"]*" (?:np_)?thru_hole \w+ \(at ([-\d.]+) ([-\d.]+)\).*?\(drill ([\d.]+)\)',
                      path.read_text())
    return [(float(x), -float(y), float(d)) for x, y, d in pads]


# ------------------------------------------------------------------------------------------
def build_coupon():
    w, h = 2 * PITCH, 2 * PITCH + LABEL_BAND
    plate = cq.Workplane("XY").box(w, h, PCB_T, centered=False).edges("|Z").fillet(1.0)
    holes = footprint_holes(FOOTPRINT)
    for col in range(2):
        comp = HOLE_COMP if col else 0.0
        for row in range(2):
            cx, cy = PITCH / 2 + col * PITCH, LABEL_BAND + PITCH / 2 + row * PITCH
            for x, y, d in holes:
                plate = plate.cut(cq.Workplane("XY").center(cx + x, cy + y)
                                  .circle((d + comp) / 2).extrude(PCB_T))
        label = "0" if col == 0 else f"+{HOLE_COMP:g}"
        plate = plate.cut(cq.Workplane("XY").workplane(offset=PCB_T)
                          .center(PITCH / 2 + col * PITCH, LABEL_BAND / 2)
                          .text(label, 4, -LABEL_DEPTH, combine=False))
    return plate


def pillars(fps, cx):
    """The cover pillar holes: the Hole_M2 footprints inside the cover's footprint."""
    return [(x, y) for name, x, y in fps.values()
            if name.endswith(":Hole_M2") and abs(x - cx) < COVER_HALF]


def nut(x, y):
    """A thin M2 nut seated on the ledge, corners towards +-y (flats against the slot's side walls)."""
    r = NUT_AF / 2 / math.cos(math.radians(30))
    pts = [(x + r * math.cos(math.radians(90 + 60 * k)), y + r * math.sin(math.radians(90 + 60 * k)))
           for k in range(6)]
    return cq.Workplane("XY").workplane(offset=LEDGE).polyline(pts).close().extrude(NUT_T)


def build_cover(w, h, fps):
    _, cx, ny = fps["U1"]
    pts = pillars(fps, cx)
    assert len(pts) == 4, pts
    zi = COVER_Z0 + INSIDE_H
    zt = zi + ROOF
    x0, x1 = cx - COVER_HALF, cx + COVER_HALF
    limit = ny - NN_L / 2 - NN_CLEAR        # the middle pillars stop here, in front of the nano
    outer = box(x0, x1, 0, h, COVER_Z0, zt).edges("|Z").fillet(COVER_R)
    cavity = box(x0 + WALL, x1 - WALL, WALL, h - WALL, COVER_Z0 - 0.1, zi)
    half = SLOT_W / 2 + PILLAR_WALL          # 2.9: the block's outer face is the cover's side wall
    blocks, slots = [], []
    for x, y in pts:
        # the same block and slot at all four pillars (the front pair's block meets the front wall);
        # the slot opens at y + SLOT_OPEN, which is as far as the middle pair can go in front of the nano
        ya, yb = y - SLOT_L / 2 - PILLAR_WALL, y + SLOT_OPEN
        assert yb <= limit + 1e-6 or y < 10, (y, yb, limit)
        blocks.append(box(x - half, x + half, max(ya, 0), yb, COVER_Z0, zi))
        # walls on three sides; the slot opens at the back (+y), so the nut slides in along y
        # with the cover upside down, flats against the side walls
        slots.append(box(x - SLOT_W / 2, x + SLOT_W / 2, y - SLOT_L / 2, yb + 0.1,
                         COVER_Z0 + LEDGE, COVER_Z0 + LEDGE + SLOT_H))
    body = outer.cut(cavity).union(union_all(blocks).intersect(outer))
    for sl in slots:
        body = body.cut(sl)
    for x, y in pts:
        # the ledge's hole is a bridge when printed roof-down, over the empty nut slot. Its first layer is a
        # slit across the whole slot, wall to wall, so the plastic either side bridges between the walls;
        # the next layer closes it down to the square (straight edges, nothing round to curl). The bore
        # above the nut is printed first, so it stays round
        half = BOLT_D / 2
        body = body.cut(box(x - half, x + half, y - half, y + half, COVER_Z0 - 0.1, COVER_Z0 + LEDGE - SLIT_H))
        body = body.cut(box(x - SLOT_W / 2, x + SLOT_W / 2, y - half, y + half,
                            COVER_Z0 + LEDGE - SLIT_H, COVER_Z0 + LEDGE + 0.1))
        body = body.cut(cyl(x, y, BOLT_D / 2, COVER_Z0 + LEDGE + SLOT_H - 0.1, BORE_TOP))
    # back wall (y = h): USB-C opening, full inside height
    body = body.cut(box(cx - USB_NOTCH_W / 2, cx + USB_NOTCH_W / 2, h - WALL - 0.1, h + 0.1, COVER_Z0 - 0.1, zi))
    # front wall (y = 0): power switch slider
    _, sx, _ = fps["SW41"]
    body = body.cut(box(sx - PWR_NOTCH_W / 2, sx + PWR_NOTCH_W / 2, -0.1, WALL + 0.1, COVER_Z0 - 0.1, PWR_NOTCH_H))
    if NANO_TOP is not None and NANO_TOP - PRESS < zi:
        rib = box(cx - 9.0, cx + 9.0, ny - 1.0, ny + 1.0, NANO_TOP - PRESS, zi + 0.1)
        body = body.union(rib)
    return body


def foot(x, y, z0, z1):
    """A FOOT_L x FOOT_W strip along x with rounded ends and its contact edge (at z1) filleted."""
    f = cq.Workplane("XY").workplane(offset=z0).center(x, y).slot2D(FOOT_L, FOOT_W).extrude(z1 - z0)
    return f.faces(">Z").edges().fillet(min(FOOT_FILLET, FOOT_W / 2 - 0.2))


def key_centres(fps):
    return [(x, y) for name, x, y in fps.values() if name.endswith(":SW_Gateron_LP3")]


def build_foot_bar(w, h, fps, left):
    """One bar in print orientation: tape face (against the bottom PCB) on the bed at z = 0, feet up."""
    keys = key_centres(fps)
    bx = min(x for x, _ in keys) if left else max(x for x, _ in keys)
    plate = box(bx - BAR_W / 2, bx + BAR_W / 2, 0, h, 0, BAR_T).edges("|Z").fillet(BAR_R)
    feet = [foot(bx, h / 2 + s * FOOT_SPAN / 2, BAR_T - 0.1, BAR_T + FOOT_H) for s in (-1, 1)]
    return union_all([plate] + feet)


def installed_foot_bar(bar):
    """Flip a bar from print orientation to under the bottom PCB."""
    return bar.mirror("XY").translate((0, 0, -2 * PCB_T - SPACER))


def report(name, wp):
    s = wp.val()
    bb = s.BoundingBox()
    print(f"{name:10s} vol={s.Volume() / 1000:6.2f} cm3  "
          f"bbox={bb.xlen:6.1f} x {bb.ylen:5.1f} x {bb.zlen:4.1f}  valid={s.isValid()}")


def export(wp, name):
    cq.exporters.export(wp, str(OUT_DIR / name), tolerance=0.01, angularTolerance=0.1)


def main():
    OUT_DIR.mkdir(exist_ok=True)
    w, h, fps = board_info()
    _, cx, _ = fps["U1"]
    print(f"board {w:.2f} x {h:.2f}, column centre x = {cx:.2f}, pillars {pillars(fps, cx)}")

    coupon = build_coupon()
    report("coupon", coupon)
    export(coupon, "coupon_switch.stl")

    cover = build_cover(w, h, fps)
    report("cover", cover)
    zt = COVER_Z0 + INSIDE_H + ROOF
    export(cover.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, h, zt)), "cover.stl")

    bars = [build_foot_bar(w, h, fps, left) for left in (True, False)]
    for b, n in zip(bars, ("bar_left", "bar_right")):
        report(n, b)
    # print both bars side by side, moved next to each other
    b0, b1 = (b.val().BoundingBox() for b in bars)
    export(bars[0].union(bars[1].translate((b0.xmax + 6.0 - b1.xmin, 0, 0))), "foot_bars.stl")


if __name__ == "__main__":
    main()
