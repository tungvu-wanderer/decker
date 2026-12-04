"""3D-printed parts for decker.

    uv run python case.py          # writes build/

For now only the switch-fit coupon: a 2 x 2 plate, as thick as one PCB, with the holes of
SW_Gateron_LP3 read straight from the footprint file, so the print tests the same geometry the
PCB gets. The left column has the holes at nominal size, the right column at nominal + HOLE_COMP,
since printed holes come out undersized.

Frame: x right, y up (typing view), origin at the plate's bottom-left corner, z up.
"""
import re
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parent.parent
FOOTPRINT = ROOT / "kicad-libraries" / "decker.pretty" / "SW_Gateron_LP3.kicad_mod"
OUT_DIR = Path(__file__).resolve().parent / "build"

PITCH = 19.0
PCB_T = 1.6
HOLE_COMP = 0.3        # added to every hole diameter in the right column
LABEL_BAND = 6.0       # strip under the switches for the engraved labels
LABEL_DEPTH = 0.4


def footprint_holes(path):
    """(x, y, drill) of every hole in a .kicad_mod, converted to y up."""
    pads = re.findall(r'\(pad "[^"]*" (?:np_)?thru_hole \w+ \(at ([-\d.]+) ([-\d.]+)\).*?\(drill ([\d.]+)\)',
                      path.read_text())
    return [(float(x), -float(y), float(d)) for x, y, d in pads]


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


def report(name, wp):
    s = wp.val()
    bb = s.BoundingBox()
    print(f"{name:8s} vol={s.Volume() / 1000:6.2f} cm3  "
          f"bbox={bb.xlen:5.1f} x {bb.ylen:5.1f} x {bb.zlen:4.1f}  valid={s.isValid()}")


def main():
    OUT_DIR.mkdir(exist_ok=True)
    print("holes (x, y, drill):", footprint_holes(FOOTPRINT))
    coupon = build_coupon()
    report("coupon", coupon)
    cq.exporters.export(coupon, str(OUT_DIR / "coupon_switch.stl"), tolerance=0.01, angularTolerance=0.1)


if __name__ == "__main__":
    main()
