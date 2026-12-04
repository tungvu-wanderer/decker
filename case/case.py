"""3D-printed parts for decker.

    uv run python case.py          # writes build/

cover.stl          controller and battery cover, printed roof-down
foot_bars.stl      two MacBook foot bars, glued under the bottom PCB, printed glue-face-down, feet up
coupon_switch.stl  switch-fit coupon (2 x 2 SW_Gateron_LP3 holes, nominal and +HOLE_COMP)
decker.step        cover, standoffs and foot bars around the PCB stack, for viewing

Positions (board size, nano, power switch, the cover pillar holes) are read from
kicad/decker.kicad_pcb, so the parts follow the PCB.

Frame: typing view, x right, y up, origin at the PCB's front-left corner, z up from the main PCB's
top face (the bottom PCB is below z = -PCB_T).
"""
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

# --- switch-fit coupon --------------------------------------------------------------------
HOLE_COMP = 0.3        # added to every hole diameter in the right column
LABEL_BAND = 6.0       # strip under the switches for the engraved labels
LABEL_DEPTH = 0.4

# --- cover: brass M2 female-female standoffs, loose in the pillars, one bolt from each end ---
# (as in the first banime40-case version)
STANDOFF_L, STANDOFF_D = 10.0, 3.15
POCKET_D = 3.4
POCKET_H = STANDOFF_L - 0.2    # the standoff carries the clamp; the walls float 0.2 above the PCB
COVER_Z0 = STANDOFF_L - POCKET_H
ROOF = 2.0                     # solid under the top bolt head
BOLT_D = 2.5
WALL = 1.2
PILLAR_INNER = 0.8             # pillar plastic around the pocket; the outer side merges into the walls
COVER_HALF = 14.7              # matches scripts/pcb.py COVER_HALF
NN_W, NN_L, NN_CLEAR = 18.0, 33.3, 0.3
COVER_R = 1.0                  # vertical edge fillet
USB_NOTCH_W = 13.0             # full-height opening in the back wall
PWR_NOTCH_W, PWR_NOTCH_H = 10.0, 6.0   # front wall, around the power switch slider
# Set to the measured height of the nano's top above the PCB (on its socket) to add press ribs;
# None leaves the roof flat at the inside height.
NANO_TOP = None
PRESS = 0.2                    # rib interference with the nano

# --- foot bars: MacBook feet from banime40-case (tested on the 14" MBP) ----------------------
FOOT_SPAN = 74.0       # between the two foot lines, centred front to back
FOOT_W = 2.0
FOOT_H = 1.4           # proud of the bar's underside
FOOT_FILLET = 0.8
# Each bar is a plate glued under the bottom PCB, centred under the outermost key column, with
# holes for the switch centre posts (the only thing left sticking out once pin tails are trimmed).
BAR_W, BAR_T = 14.0, 1.0      # 16 (banime) would reach the nearest stack-clamp bolt head
FOOT_L = BAR_W         # the full width of the bar (banime: 12 on a 16 bar); the MacBook row gap is continuous
BAR_R = FOOT_W / 2     # same as the foot's rounded end, which sits centred FOOT_W / 2 from the bar's end
POST_D = 4.6                  # Gateron LP 3.0 centre post, sticks out 0.8 below the bottom PCB
POST_HOLE_FIT = 0.4           # per side: 0.3 like banime's foot holes, plus 0.1 for post position
BOLT_HEAD_D = 4.15            # M2 flat head, for the clearance check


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


def build_cover(w, h, fps):
    _, cx, _ = fps["U1"]
    pts = pillars(fps, cx)
    assert len(pts) == 4, pts
    z0, zi, zt = COVER_Z0, COVER_Z0 + POCKET_H, COVER_Z0 + POCKET_H + ROOF
    x0, x1 = cx - COVER_HALF, cx + COVER_HALF
    outer = box(x0, x1, 0, h, z0, zt).edges("|Z").fillet(COVER_R)
    cavity = box(x0 + WALL, x1 - WALL, WALL, h - WALL, z0 - 0.1, zi)
    # each pillar: a cylinder around the pocket, plus a solid block out to its corner of the cover
    posts = union_all(
        cyl(x, y, POCKET_D / 2 + PILLAR_INNER, z0, zi).union(
            box(min(x, x0 if x < cx else x1), max(x, x0 if x < cx else x1),
                min(y, 0 if y < h / 2 else h), max(y, 0 if y < h / 2 else h), z0, zi))
        for x, y in pts)
    body = outer.cut(cavity).union(posts.intersect(outer))
    for x, y in pts:
        body = body.cut(cyl(x, y, POCKET_D / 2, z0 - 0.1, zi)).cut(cyl(x, y, BOLT_D / 2, zi - 0.1, zt + 0.1))
    # back wall (y = h): USB-C opening, full inside height
    body = body.cut(box(cx - USB_NOTCH_W / 2, cx + USB_NOTCH_W / 2, h - WALL - 0.1, h + 0.1, z0 - 0.1, zi))
    # front wall (y = 0): power switch slider
    _, sx, _ = fps["SW41"]
    body = body.cut(box(sx - PWR_NOTCH_W / 2, sx + PWR_NOTCH_W / 2, -0.1, WALL + 0.1, z0 - 0.1, PWR_NOTCH_H))
    if NANO_TOP is not None and NANO_TOP - PRESS < zi:
        _, nx, ny = fps["U1"]
        rib = box(nx - 9.0, nx + 9.0, ny - 1.0, ny + 1.0, NANO_TOP - PRESS, zi + 0.1)
        body = body.union(rib)
    return body


def foot(x, y, z0, z1):
    """A FOOT_L x FOOT_W strip along x with rounded ends and its contact edge (at z1) filleted."""
    f = cq.Workplane("XY").workplane(offset=z0).center(x, y).slot2D(FOOT_L, FOOT_W).extrude(z1 - z0)
    return f.faces(">Z").edges().fillet(min(FOOT_FILLET, FOOT_W / 2 - 0.2))


def key_centres(fps):
    return [(x, y) for name, x, y in fps.values() if name.endswith(":SW_Gateron_LP3")]


def build_foot_bar(w, h, fps, left):
    """One bar in print orientation: glue face (against the bottom PCB) on the bed at z = 0, feet up."""
    keys = key_centres(fps)
    bx = min(x for x, _ in keys) if left else max(x for x, _ in keys)
    plate = box(bx - BAR_W / 2, bx + BAR_W / 2, 0, h, 0, BAR_T).edges("|Z").fillet(BAR_R)
    for x, y in keys:
        if abs(x - bx) < 1e-6:
            plate = plate.cut(cyl(x, y, POST_D / 2 + POST_HOLE_FIT, -0.1, BAR_T + 0.1))
    feet = [foot(bx, h / 2 + s * FOOT_SPAN / 2, BAR_T - 0.1, BAR_T + FOOT_H) for s in (-1, 1)]
    return union_all([plate] + feet)


def installed_foot_bar(bar):
    """Flip a bar from print orientation to under the bottom PCB."""
    return bar.mirror("XY").translate((0, 0, -2 * PCB_T))


def keepouts(fps):
    """What lives under the cover, as boxes from the PCB up to the cover's inside height."""
    zi = COVER_Z0 + POCKET_H
    _, nx, ny = fps["U1"]
    _, sx, sy = fps["SW41"]
    _, jx, jy = fps["J1"]
    c = NN_CLEAR
    nano = box(nx - NN_W / 2 - c, nx + NN_W / 2 + c, ny - NN_L / 2 - c, ny + NN_L / 2 + c, 0, zi)
    bay_top = ny - NN_L / 2 - 0.5
    battery = box(nx - NN_W / 2, nx + NN_W / 2, sy + 2.2 + 0.5, bay_top, 0, zi)
    switch = box(sx - 4.4, sx + 4.4, sy - 2.2, sy + 2.2, 0, 4.0)        # body, slider is in the notch
    header = box(jx - 1.27, jx + 1.27, jy - 1.27, jy + 1.27 + 2.54, 0, 8.5)   # 2-pin male header
    return {"nano": nano, "battery": battery, "switch": switch, "header": header}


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
    zt = COVER_Z0 + POCKET_H + ROOF
    export(cover.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, h, zt)), "cover.stl")

    bars = [build_foot_bar(w, h, fps, left) for left in (True, False)]
    for b, n in zip(bars, ("bar_left", "bar_right")):
        report(n, b)
    # print both bars side by side, moved next to each other
    b0, b1 = (b.val().BoundingBox() for b in bars)
    export(bars[0].union(bars[1].translate((b0.xmax + 6.0 - b1.xmin, 0, 0))), "foot_bars.stl")

    pcbs = union_all([box(0, w, 0, h, -PCB_T, 0), box(0, w, 0, h, -2 * PCB_T, -PCB_T)])
    standoffs = union_all(cyl(x, y, STANDOFF_D / 2, 0, STANDOFF_L) for x, y in pillars(fps, cx))
    asm = (cq.Assembly().add(pcbs, name="pcbs", color=cq.Color(0.1, 0.3, 0.1))
           .add(cover, name="cover").add(standoffs, name="standoffs", color=cq.Color(0.8, 0.6, 0.2)))
    for b, n in zip(bars, ("bar_left", "bar_right")):
        asm.add(installed_foot_bar(b), name=n)
    asm.save(str(OUT_DIR / "decker.step"))

    checks = [(cover, standoffs, "cover/standoffs"), (cover, pcbs, "cover/PCBs")]
    checks += [(cover, k, f"cover/{n}") for n, k in keepouts(fps).items()]
    for a, b, label in checks:
        print(f"overlap {label:18s} {a.intersect(b).val().Volume():8.3f} mm3")
    posts = union_all(cyl(x, y, POST_D / 2, -2 * PCB_T - 0.8, -2 * PCB_T) for x, y in key_centres(fps))
    heads = union_all(cyl(x, y, BOLT_HEAD_D / 2, -2 * PCB_T - 0.9, -2 * PCB_T)
                      for name, x, y in fps.values() if name.endswith(":Hole_M2"))
    for b, n in zip(bars, ("bar_left", "bar_right")):
        ib = installed_foot_bar(b)
        for other, on in [(pcbs, "PCBs"), (posts, "switch posts"), (heads, "bolt heads")]:
            print(f"overlap {n}/{on:13s}    {ib.intersect(other).val().Volume():8.3f} mm3")


if __name__ == "__main__":
    main()
