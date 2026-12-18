"""Put the printed parts on the KiCad board, check them for overlaps, and write the assembly.

    uv run python scripts/assembly.py          # writes assembly/decker.step
    uv run python scripts/assembly.py --plate  # the printed bottom plate (case/plate.py) instead of
                                               # the bottom PCB, spacers and foot bars: decker_plate.step

The board comes from KiCad (kicad-cli pcb export step) with every component's 3D model: the
main PCB with its parts, the bottom PCB as the bare board. The cover, standoffs and foot bars
come from case/case.py. decker.step is for viewing the whole keyboard; nothing in it is printed.

Checks:
- standoffs: clearance to the parts beside them (open pillars: no plastic between)
- cover: overlap with the standoffs, both PCBs and the battery bay, and its clearance to every
  component under it (flagged below MIN_CLEARANCE)
- spacers: overlap with the pin and lead tails between the PCBs
- foot bars: overlap with the bottom PCB, the M2 bolt heads and anything sticking out below the
  stack. Pin and lead tails are listed but don't fail the check: they can be trimmed flush.

Frame: case/case.py's, x right, y up, origin at the board's front-left corner, z = 0 at the main
PCB's top face.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "case"))
import case  # noqa: E402
import plate as plate_mod  # noqa: E402
from models import stable_step  # noqa: E402

PCB = ROOT / "kicad" / "decker.kicad_pcb"
OUT = ROOT / "assembly" / "decker.step"
OUT_PLATE = ROOT / "assembly" / "decker_plate.step"
MIN_PLATE_CLEARANCE = 0.15  # plate to anything below the PCB: the channels are 0.2 deeper than the tallest joint
KICAD_CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"

MIN_CLEARANCE = 0.3        # cover to components
TAIL_W = 2.0               # an overlap narrower than this is a pin or lead tail, trimmed flush
BOLT_HEAD_D, BOLT_HEAD_H = 4.15, 0.9    # M2 flat head under the bottom PCB
SPACER_D = 4.0             # M2 spacer between the PCBs at every M2 hole, case.SPACER long
BATTERY_GAP = 0.5          # battery bay: to the power switch body, the middle pillars and the walls


def kicad_step(tmp, name, *flags):
    out = Path(tmp) / f"{name}.step"
    origin = f"{case.KICAD_ORIGIN[0]}x{case.KICAD_ORIGIN[1]}mm"
    subprocess.run([KICAD_CLI, "pcb", "export", "step", "-f", "--subst-models", "--user-origin", origin,
                    *flags, "-o", str(out), str(PCB)], check=True, capture_output=True)
    return cq.importers.importStep(str(out))


def nearest_ref(fps, bb):
    """The footprint a component solid belongs to: the nearest footprint origin to its centre."""
    cx, cy = (bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2
    return min((ref for ref, (name, _, _) in fps.items() if not name.endswith(":Hole_M2")),
               key=lambda r: (fps[r][1] - cx) ** 2 + (fps[r][2] - cy) ** 2)


def battery_bay(fps):
    """From the middle pillars' outer curve to the power switch body, between the walls."""
    _, cx, _ = fps["U1"]
    _, _, sy = fps["SW41"]
    h = case.board_info()[1]
    mid_y = min((y for _, y in case.pillars(fps, cx) if 6 < y < h - 6))   # case frame: y up
    zi = case.COVER_Z0 + case.POCKET_H
    half = case.COVER_HALF - case.WALL - BATTERY_GAP
    return case.box(cx - half, cx + half, sy + 2.2 + BATTERY_GAP,
                    mid_y - case.POCKET_D / 2 - case.WALL - BATTERY_GAP, 0, zi)


def overlap(a, b):
    return a.intersect(b).val().Volume()


def check_plate(plate, main_pcb, parts, fps):
    """The plate against the main PCB and everything that hangs below it."""
    ok = True
    v = overlap(plate, main_pcb)
    ok &= v < 1e-3
    print(f"plate / main PCB               overlap {v:8.3f} mm3")
    below = [s for s in parts if s.BoundingBox().zmin < -case.PCB_T]
    pcb_z = -case.PCB_T
    compound = cq.Compound.makeCompound(below)
    v = plate.val().intersect(compound).Volume()
    ok &= v < 1e-3
    print(f"plate / parts below the PCB    overlap {v:8.3f} mm3   ({len(below)} solids)")
    gaps = {}
    for s in below:
        ref = nearest_ref(fps, s.BoundingBox())
        gaps[ref] = min(gaps.get(ref, 1e9), plate.val().distance(s))
    worst = sorted(gaps.items(), key=lambda kv: kv[1])[:4]
    for ref, d in worst:
        print(f"plate / {ref:22s} clearance {d:6.2f} mm")
    good = min(gaps.values()) >= MIN_PLATE_CLEARANCE - 1e-3
    ok &= good
    if not good:
        print(f"plate clearance below {MIN_PLATE_CLEARANCE} mm")
    bb = plate.val().BoundingBox()
    print(f"plate lowest point {bb.zmin - pcb_z:.2f} mm below the PCB underside")
    return ok


def main(use_plate=False):
    w, h, fps = case.board_info()
    _, cx, _ = fps["U1"]
    t = case.PCB_T
    bottom = -2 * t - case.SPACER     # underside of the stack
    with tempfile.TemporaryDirectory() as tmp:
        board = kicad_step(tmp, "board").translate((0, h, -t))
        bare = None if use_plate else kicad_step(tmp, "bare", "--board-only").translate((0, h, bottom + t))
    # the main board's body is the one solid spanning the whole board; the rest are components
    solids = board.solids().vals()
    pcb_main = [s for s in solids if s.BoundingBox().xlen > w - 1][0]
    parts = [s for s in solids if s is not pcb_main]
    print(f"board {w:.2f} x {h:.2f}, {len(parts)} component solids")

    cover = case.build_cover(w, h, fps)
    bars = [] if use_plate else [case.installed_foot_bar(case.build_foot_bar(w, h, fps, left)) for left in (True, False)]
    standoffs = case.union_all(case.cyl(x, y, case.STANDOFF_D / 2, 0, case.STANDOFF_L)
                               for x, y in case.pillars(fps, cx))
    holes = [(x, y) for name, x, y in fps.values() if name.endswith(":Hole_M2")]
    heads = case.union_all(case.cyl(x, y, BOLT_HEAD_D / 2, bottom - BOLT_HEAD_H, bottom) for x, y in holes)
    spacers = case.union_all(case.cyl(x, y, SPACER_D / 2, -t - case.SPACER, -t) for x, y in holes)
    plate = plate_mod.build_plate(w, h, fps, plate_mod.rotations())[0] if use_plate else None
    main_pcb = cq.Workplane().add(pcb_main)

    # --- cover
    ok = True
    for label, other in [("standoffs", standoffs), ("main PCB", main_pcb), ("bottom PCB", bare),
                         ("battery bay", battery_bay(fps))]:
        if other is None:
            continue
        v = overlap(cover, other)
        ok &= v < 1e-3
        print(f"cover / {label:22s} overlap {v:8.3f} mm3")
    cb = cover.val().BoundingBox()
    near = [s for s in parts if s.BoundingBox().xmax > cb.xmin - 2 and s.BoundingBox().xmin < cb.xmax + 2]
    gaps = {}
    for s in near:
        ref = nearest_ref(fps, s.BoundingBox())
        gaps[ref] = min(gaps.get(ref, 1e9), cover.val().distance(s))
    for ref, d in sorted(gaps.items(), key=lambda kv: kv[1]):
        need = 0.0 if ref == "U1" else MIN_CLEARANCE   # the roof rests on the USB-C by design
        good = d >= need - 1e-3
        ok &= good
        print(f"cover / {ref:22s} clearance {d:6.2f} mm{'' if good else f'   < {need}'}")

    # --- standoffs: no plastic on the inside of the pillars, so check them directly
    gaps = {}
    for sd in standoffs.solids().vals():
        sb = sd.BoundingBox()
        for s in parts:
            pb = s.BoundingBox()
            if pb.xmax > sb.xmin - 2 and pb.xmin < sb.xmax + 2 and pb.ymax > sb.ymin - 2 and pb.ymin < sb.ymax + 2:
                ref = nearest_ref(fps, pb)
                gaps[ref] = min(gaps.get(ref, 1e9), sd.distance(s))
    for ref, d in sorted(gaps.items(), key=lambda kv: kv[1]):
        need = 0.0 if ref == "U1" else MIN_CLEARANCE   # the roof rests on the USB-C by design
        good = d >= need - 1e-3
        ok &= good
        print(f"standoff / {ref:19s} clearance {d:6.2f} mm{'' if good else f'   < {MIN_CLEARANCE}'}")

    if use_plate:
        ok &= check_plate(plate, main_pcb, parts, fps)
        bars = []
    else:
        # --- spacers
        v = sum(spacers.val().intersect(s).Volume() for s in parts)
        ok &= v < 1e-3
        print(f"spacers / components           overlap {v:8.3f} mm3")
        lowest = min(s.BoundingBox().zmin for s in parts)
        print(f"lowest component point {lowest:.2f} mm, stack underside {bottom:.2f} mm")

    # --- foot bars
    for n, bar in zip(("bar_left", "bar_right"), bars):
        for label, other in [("bottom PCB", bare), ("bolt heads", heads)]:
            v = overlap(bar, other)
            ok &= v < 1e-3
            print(f"{n} / {label:18s} overlap {v:8.3f} mm3")
        bb = bar.val().BoundingBox()
        hits, tails = [], []
        for s in parts:
            sb = s.BoundingBox()
            if sb.zmin < bb.zmax and sb.xmax > bb.xmin and sb.xmin < bb.xmax:
                for piece in bar.val().intersect(s).Solids():
                    if piece.Volume() < 1e-4:
                        continue
                    pb = piece.BoundingBox()
                    ref = nearest_ref(fps, sb)
                    (tails if max(pb.xlen, pb.ylen) < TAIL_W else hits).append(
                        (ref, pb.zmax - pb.zmin, piece.Volume()))
        for ref, dz, v in hits:
            print(f"{n} / {ref:18s} overlap {v:8.3f} mm3")
        ok &= not hits
        if not hits:
            print(f"{n} / components         nothing below the stack in the way")
        if tails:
            refs = sorted({r for r, _, _ in tails}, key=lambda r: int(r[2:]) if r[2:].isdigit() else 0)
            print(f"{n} / pin tails          {len(tails)} reach {max(dz for _, dz, _ in tails):.2f} mm into "
                  f"the bar, trim flush: {' '.join(refs)}")

    out = OUT_PLATE if use_plate else OUT
    out.parent.mkdir(exist_ok=True)
    # no colours: OpenCascade writes them in a different order on every run
    asm = cq.Assembly().add(board, name="main_pcb").add(cover, name="cover").add(standoffs, name="standoffs")
    if use_plate:
        asm.add(plate, name="plate")
    else:
        asm.add(bare, name="bottom_pcb").add(spacers, name="spacers")
        for n, bar in zip(("bar_left", "bar_right"), bars):
            asm.add(bar, name=n)
    asm.export(str(out))
    stable_step(out)
    print(f"wrote {out.relative_to(ROOT)}", "- all checks pass" if ok else "- CHECKS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(use_plate="--plate" in sys.argv))
