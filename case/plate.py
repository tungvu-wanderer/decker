"""Printed bottom plate: takes the place of the bottom PCB, the 1 mm spacers and the
foot bars.

    uv run python case/plate.py     # writes case/build/plate.stl and plate_coupon.stl

The plate sits flat on the main PCB's underside. Everything that sticks out below the PCB gets its
own pocket, so most of the plate is solid and rests on the bare PCB: for each switch a rectangle round
its pins, a bar through its pegs and a square for its post (overlapping), a square per diode lead with plate between the two leads, a slot per row of nano
pins, and one each for J1 and the power switch. Pockets open towards the PCB, each with a margin for
flux. Every pocket is 2.6 mm deep, the post's height, under a 1.0 mm ceiling.

Printed upside down: the PCB face on the bed, so the contact face is perfectly flat and the
pocket ceilings are bridges. All pockets are rectangles with square corners,
nothing round for a ceiling to curl over. The slicer picks each bridge's direction itself; see case/README.md.

Heights are measured on the built board where noted: the tallest solder joint is 1.6 mm (a nano pin
tail) and the widest is 2.7 mm (a switch pin). The LP3's centre post is 4.0 mm below its housing.

Frame: case.py's (x right, y up, origin at the PCB's front-left corner, z = 0 at the main PCB's top
face), so the plate occupies z = -PCB_T - PLATE_T .. -PCB_T and its feet reach below that.
"""
import math
import re
import sys
from pathlib import Path

import cadquery as cq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import case  # noqa: E402
from case import PCB_T, box, cyl, union_all  # noqa: E402

LIB = case.ROOT / "kicad-libraries" / "decker.pretty"

# --- measured / chosen --------------------------------------------------------------------------
CONE_D, CONE_H = 2.7, 1.6      # [measured] widest solder joint, tallest solder joint
POST_D, POST_H = 4.6, 2.4      # [measured] LP3 centre post, below the PCB underside (4.0 - 1.6)
PEG_D = 1.75
FLUX = 0.4                     # margin around every joint for flux and uneven solder
POST_MARGIN = 0.45             # per side, the post pocket's clearance
DEPTH = 2.6                    # every pocket: the centre post's height, POST_H + 0.2, so one ceiling level
CEILING = 1.0                  # solid over every pocket
PLATE_T = DEPTH + CEILING      # 3.6
CORNER_R = 1.6                 # the board's corner radius
BOLT_HOLE_D = 2.6              # M2, loose
SEAT_D, SEAT_STRAIGHT = 4.2, 0.4   # countersink for an M2 flat head (Ø3.7, 0.45 rim): straight, then a 90 degree
                                   # cone. Drawn for a head 0.2 mm below the face; an earlier 1.0 mm straight
                                   # part came out 0.8 drawn, 1.0 measured, so expect 0.4
MIN_GAP = 0.8                  # a wall thinner than this between two pockets is filled in
END_MARGIN = 0.1               # at the ends of the nano slots, next to the middle pillars' seats


def lib_pads(name):
    """(number, kind, x, y, drill) of every pad of a decker footprint, y as in KiCad (down)."""
    text = (LIB / f"{name}.kicad_mod").read_text()
    return [(num, kind, float(x), float(y), float(d))
            for num, kind, x, y, d in re.findall(
                r'\(pad "([^"]*)" (\w+) \w+ \(at ([-\d.]+) ([-\d.]+)\)[^\n]*?\(drill ([\d.]+)\)', text)]


def rotations():
    s = case.PCB_FILE.read_text()
    return {m.group(5): float(m.group(4) or 0) for m in re.finditer(
        r'\(footprint "([^"]+)"\s*\(layer "[^"]+"\)\s*\(uuid "[^"]+"\)\s*'
        r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\).*?\(property "Reference" "([^"]+)"', s, re.S)}


def placed_pads(fps, rots, ref):
    """(number, kind, x, y, drill) of a footprint's pads on the board, in the case frame."""
    name, x, y = fps[ref]
    th = math.radians(rots[ref])
    out = []
    for num, kind, px, py, drill in lib_pads(name.split(":")[1]):
        dx = px * math.cos(th) + py * math.sin(th)
        dy = -px * math.sin(th) + py * math.cos(th)       # KiCad frame, y down
        out.append((num, kind, x + dx, y - dy, drill))
    return out


# --- what the plate has to clear ----------------------------------------------------------------
def features(w, h, fps, rots):
    """Pockets as ('rect', x0, y0, x1, y1, depth), plus the bolt holes.

    Per switch a rectangle round its pins, a bar through its pegs and a square for its post, overlapping (no wall
    between them), a square per diode
    lead with plate between the two leads, a slot per row of nano pins, and one each for J1 and the power
    switch. Pockets closer than MIN_GAP get a connector, so no sliver of wall is left between them. All corners are square."""
    _, cx, _ = fps["U1"]
    keys = {r: (x, y) for r, (n, x, y) in fps.items() if n.endswith(":SW_Gateron_LP3")}
    pockets = []

    def sq(x, y, size, depth=DEPTH):
        return ("rect", x - size / 2, y - size / 2, x + size / 2, y + size / 2, depth)

    def bbox(pads, end=FLUX):
        m, e = CONE_D / 2 + FLUX, CONE_D / 2 + end
        return ("rect", min(p[2] for p in pads) - m, min(p[3] for p in pads) - e,
                max(p[2] for p in pads) + m, max(p[3] for p in pads) + e, DEPTH)

    for r in keys:       # the switch: a rectangle round its pins, a bar through its pegs, a square for the post
        groups = {"pins": [], "pegs": [], "post": []}
        for num, kind, x, y, drill in placed_pads(fps, rots, r):
            half = (CONE_D / 2 + FLUX if kind == "thru_hole"
                    else POST_D / 2 + POST_MARGIN if drill > 4 else PEG_D / 2 + FLUX)
            groups["pins" if kind == "thru_hole" else "post" if drill > 4 else "pegs"].append(
                (x - half, y - half, x + half, y + half))
        for boxes in groups.values():
            pockets.append(("rect", min(b[0] for b in boxes), min(b[1] for b in boxes),
                            max(b[2] for b in boxes), max(b[3] for b in boxes), DEPTH))
    for r, (n, x, y) in fps.items():                       # the diodes: a square per lead, plate between them
        if n.endswith(":D_DO-35_SOD27_P7.62mm_Horizontal"):
            for num, kind, px, py, drill in placed_pads(fps, rots, r):
                pockets.append(sq(px, py, CONE_D + 2 * FLUX))

    nano = placed_pads(fps, rots, "U1")
    pockets.append(bbox([p for p in nano if p[2] < cx], END_MARGIN))
    pockets.append(bbox([p for p in nano if p[2] >= cx], END_MARGIN))
    pockets.append(bbox(placed_pads(fps, rots, "J1")))
    pockets.append(bbox(placed_pads(fps, rots, "SW41")))
    pockets += connectors(pockets)
    for _ in range(5):                                     # no island: a scrap of plate cut off by pockets is cut away
        scraps = islands(w, h, pockets)[1:]
        if not scraps:
            break
        pockets += [("rect", *box_, DEPTH) for _, _, _, box_ in scraps]
    holes = [(x, y) for n, x, y in fps.values() if n.endswith(":Hole_M2")]
    return pockets, holes


def connectors(rects):
    """Fill every gap narrower than MIN_GAP between two pockets, over the span where they face each other."""
    out = []
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            gx = max(a[1] - b[3], b[1] - a[3])
            gy = max(a[2] - b[4], b[2] - a[4])
            ox = min(a[3], b[3]) - max(a[1], b[1])
            oy = min(a[4], b[4]) - max(a[2], b[2])
            if 0 < gx < MIN_GAP and oy > 1.0:
                x0, x1 = (a[3], b[1]) if a[3] < b[1] else (b[3], a[1])
                out.append(("rect", x0, max(a[2], b[2]), x1, min(a[4], b[4]), a[5]))
            elif 0 < gy < MIN_GAP and ox > 1.0:
                y0, y1 = (a[4], b[2]) if a[4] < b[2] else (b[4], a[2])
                out.append(("rect", max(a[1], b[1]), y0, min(a[3], b[3]), y1, a[5]))
    return out


def feet_xy(w, h, fps):
    keys = case.key_centres(fps)
    xs = (min(x for x, _ in keys), max(x for x, _ in keys))
    return [(x, h / 2 + s * case.FOOT_SPAN / 2) for x in xs for s in (-1, 1)]


# --- 2D checks ------------------------------------------------------------------------------------
def dist_circle_pocket(cx, cy, r, p):
    if p[0] == "rect":
        _, x0, y0, x1, y1, _ = p
        dx, dy = max(x0 - cx, 0, cx - x1), max(y0 - cy, 0, cy - y1)
        return math.hypot(dx, dy) - r
    return math.hypot(cx - p[1], cy - p[2]) - r - p[3]


def walls(pockets, holes):
    """Plan-view distance from each bolt seat to the nearest pocket. A seat and a pocket are on
    opposite faces, so they only need a wall if their depths add up to more than the plate."""
    out = []
    for x, y in holes:
        d = min(dist_circle_pocket(x, y, SEAT_D / 2, p) for p in pockets)
        out.append((d, x, y))
    return sorted(out)


# --- solids ---------------------------------------------------------------------------------------
Z_PCB = -PCB_T
Z_LAP = -PCB_T - PLATE_T          # the face towards the MacBook


def seat(x, y):
    """Bolt hole with a recess in the laptop face: straight, then a 90 degree cone."""
    r0, r1 = SEAT_D / 2, BOLT_HOLE_D / 2
    cone_h = r0 - r1
    z = Z_LAP - 0.1
    straight = cyl(x, y, r0, z, Z_LAP + SEAT_STRAIGHT)
    cone = cq.Workplane("XY").add(cq.Solid.makeCone(
        r0, r1, cone_h, cq.Vector(x, y, Z_LAP + SEAT_STRAIGHT), cq.Vector(0, 0, 1)))
    return union_all([straight, cone, cyl(x, y, r1, Z_LAP - 0.1, Z_PCB + 0.1)])


def foot_down(x, y):
    """A foot below the laptop face, its contact edge filleted."""
    f = case.foot(x, y, 0, case.FOOT_H + 0.1).mirror("XY")          # z -(FOOT_H + 0.1) .. 0
    return f.translate((0, 0, Z_LAP + 0.1))


def build_plate(w, h, fps, rots):
    pockets, holes = features(w, h, fps, rots)
    plate = box(0, w, 0, h, Z_LAP, Z_PCB).edges("|Z").fillet(CORNER_R)
    tools = []
    for _, x0, y0, x1, y1, d in pockets:
        tools.append(box(x0, x1, y0, y1, Z_PCB - d, Z_PCB + 0.1))
    tools += [seat(x, y) for x, y in holes]
    plate = plate.cut(union_all(tools))
    plate = plate.union(union_all([foot_down(x, y) for x, y in feet_xy(w, h, fps)]))
    return plate, pockets, holes


def print_orientation(wp, ymid):
    """Upside down: the PCB face on the bed (z = 0), feet up. A rotation of 180 degrees about the x
    axis, through y = ymid."""
    return wp.rotate((0, ymid, 0), (1, ymid, 0), 180).translate((0, 0, -PCB_T))


def check_cuts(crops, pockets, holes):
    """A coupon's cut edges must not run through a bolt seat: half a circle would print as an overhang.
    (The areas in build_coupons are also chosen to cut through solid plate only, never a pocket.)"""
    rounds = [(p[1], p[2], p[3]) for p in pockets if p[0] == "circle"] + [(x, y, SEAT_D / 2) for x, y in holes]
    for x0, x1, y0, y1 in crops:
        for x, y, r in rounds:
            inside = x0 <= x - r and x + r <= x1 and y0 <= y - r and y + r <= y1
            outside = x + r <= x0 or x - r >= x1 or y + r <= y0 or y - r >= y1
            if not (inside or outside):
                raise ValueError(f"coupon cut x {x0:.1f}..{x1:.1f}, y {y0:.1f}..{y1:.1f} runs through the "
                                 f"round feature at ({x:.1f}, {y:.1f}), r {r:.2f}")


def build_coupons(plate, w, h, fps, pockets, holes):
    _, cx, _ = fps["U1"]
    zlo, zhi = Z_LAP - case.FOOT_H - 1, 1.0
    # cut edges only through solid plate: between pockets, never through a pocket or a bolt seat
    areas = [(cx - 28.6, cx + 28.6, 36.0, h),          # the two inner key columns, nano slots, J1, middle pillars
             (w - 40.4, w, 0, 38.4)]                   # two columns x two rows, a clamp hole, a foot to D39
    check_cuts(areas, pockets, holes)
    crops = [box(x0, x1, y0, y1, zlo, zhi) for x0, x1, y0, y1 in areas]
    pieces = []
    x_off = 0.0
    for c in crops:
        piece = plate.intersect(c)
        bb = piece.val().BoundingBox()
        pieces.append(piece.translate((x_off - bb.xmin, -bb.ymin, 0)))
        x_off += bb.xlen + 6.0
    return pieces


def islands(w, h, pockets, step=0.5):
    """Pieces of solid plate cut off from the rest by pockets: a list of (area mm2, x, y), biggest piece
    first. The plate should be one piece, so every entry after the first is an island."""
    nx, ny = int(w / step), int(h / step)
    solid = [[True] * nx for _ in range(ny)]
    for _, x0, y0, x1, y1, d in pockets:
        for j in range(max(0, int(y0 / step)), min(ny, int(y1 / step) + 1)):
            row = solid[j]
            for i in range(max(0, int(x0 / step)), min(nx, int(x1 / step) + 1)):
                row[i] = False
    seen = [[False] * nx for _ in range(ny)]
    found = []
    for j0 in range(ny):
        for i0 in range(nx):
            if solid[j0][i0] and not seen[j0][i0]:
                stack, n, sx, sy = [(i0, j0)], 0, 0, 0
                lo_i, hi_i, lo_j, hi_j = i0, i0, j0, j0
                seen[j0][i0] = True
                while stack:
                    i, j = stack.pop()
                    n, sx, sy = n + 1, sx + i, sy + j
                    lo_i, hi_i, lo_j, hi_j = min(lo_i, i), max(hi_i, i), min(lo_j, j), max(hi_j, j)
                    for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                        if 0 <= a < nx and 0 <= b < ny and solid[b][a] and not seen[b][a]:
                            seen[b][a] = True
                            stack.append((a, b))
                found.append((n * step * step, sx / n * step, sy / n * step,
                              (lo_i * step, lo_j * step, (hi_i + 1) * step, (hi_j + 1) * step)))
    return sorted(found, reverse=True)


def face_area(wp, z):
    return sum(f.Area() for f in wp.faces().vals() if abs(f.Center().z - z) < 1e-6 and f.normalAt().z > 0.99)


def main():
    case.OUT_DIR.mkdir(exist_ok=True)
    w, h, fps = case.board_info()
    rots = rotations()
    plate, pockets, holes = build_plate(w, h, fps, rots)
    v = plate.val()
    contact = face_area(plate, Z_PCB)
    bb = v.BoundingBox()
    print(f"plate: {PLATE_T:.1f} mm thick, feet {case.FOOT_H:.1f} mm, {bb.zmax - bb.zmin:.2f} mm in all; "
          f"{len(pockets)} pockets, {len(holes)} bolt seats")
    print(f"       contact with the PCB {contact:.0f} mm2 = {100 * contact / (w * h):.0f} % of the board; "
          f"vol {v.Volume() / 1000:.1f} cm3, valid {v.isValid()}")
    w_min = walls(pockets, holes)
    seat_depth = SEAT_STRAIGHT + (SEAT_D - BOLT_HOLE_D) / 2
    room = PLATE_T - seat_depth - DEPTH
    print(f"       bolt seat {seat_depth:.1f} mm + pocket depth {DEPTH:.1f} mm "
          + (f"leave {room:.1f} mm of plate between them" if room > 0 else f"overlap in depth by {-room:.1f} mm")
          + "; nearest in plan: "
          + ", ".join(f"{d:.2f} at ({x:.0f},{y:.0f})" for d, x, y in w_min[:3]))
    pieces = islands(w, h, pockets)
    print(f"       solid plate: {len(pieces)} piece(s), the biggest {pieces[0][0]:.0f} mm2"
          + "".join(f"; island of {a:.1f} mm2 at ({x:.0f},{y:.0f})" for a, x, y, _ in pieces[1:6]))
    print(f"       every pocket is {DEPTH:.1f} mm deep under a {CEILING:.1f} mm ceiling; the widest single square is "
          f"{max(min(p[3] - p[1], p[4] - p[2]) for p in pockets):.1f} mm")
    case.export(print_orientation(plate, h / 2), "plate.stl")
    pieces = build_coupons(plate, w, h, fps, pockets, holes)
    for i, pc in enumerate(pieces):
        bb = pc.val().BoundingBox()
        print(f"coupon {i}: {bb.xlen:.0f} x {bb.ylen:.0f} mm")
    compound = cq.Workplane("XY").add(cq.Compound.makeCompound([p.val() for p in pieces]))
    ymax = max(p.val().BoundingBox().ymax for p in pieces)
    case.export(print_orientation(compound, ymax / 2), "plate_coupon.stl")
    return plate


if __name__ == "__main__":
    main()
