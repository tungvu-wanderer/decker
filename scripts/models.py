"""Generate 3D models for decker's own footprints into kicad-libraries/decker.3dshapes.

    uv run python scripts/models.py

SW_Gateron_LP3.step   Gateron LP 3.0 switch
SK12D07VG4.step       power switch (Shou Han datasheet drawing, rev 2, 2020-06-17)
nice_nano_v2.step     nice!nano v2 on two socket strips

The footprints link these through ${KIPRJMOD}/../kicad-libraries/decker.3dshapes/. The diode uses
KiCad's stock model; J1 has none (battery leads are soldered into its holes).

Frame: KiCad's 3D model frame, origin at the footprint origin, x right, y up (= -y of the
footprint), z up from the board's top face, mm.

Values are marked: [measured] with calipers, [datasheet], or [estimate] until measured. Only the
geometry the assembly check depends on is detailed; the rest is a plain envelope.
"""
import re
import uuid
from pathlib import Path

import cadquery as cq

OUT = Path(__file__).resolve().parent.parent / "kicad-libraries" / "decker.3dshapes"

# --- Gateron LP 3.0
LP_HOUSING = 14.0         # [measured] bottom housing, sits on the PCB
LP_HOUSING_H = 5.0        # [estimate] housing top above the PCB
LP_STEM = 4.0             # [estimate] stem cross section
LP_STEM_TOP = 8.5         # [estimate] stem top above the PCB, unpressed
LP_POST_D, LP_POST_L = 4.6, 4.0   # [measured] centre post, below the housing
LP_PEG_D, LP_PEG_L = 1.7, 3.0     # [estimate] MX side pegs
LP_PEG_X = 5.08
LP_PIN = (0.6, 1.2, 3.2)          # MX pin: x, y, length below the housing; no joint on the built board
                                  # reaches more than 1.6 below the PCB [measured]
LP_PINS = [(-3.81, 2.54), (2.54, 5.08)]   # footprint pins 1 and 2, y flipped

# --- SK12D07VG4 [datasheet]: body centred on the pin row, slider toward the front edge (-y here)
SK_BODY = (8.7, 4.4, 4.7)     # x, y, z
SK_SLIDER = 2.0               # square section
SK_SLIDER_L = 4.0             # out of the body face
SK_SLIDER_Z = 1.5             # slider underside above the PCB (scaled from the side view)
SK_TRAVEL = 2.0               # drawn at mid-travel
SK_PIN = (0.5, 0.8, 2.55)     # pins at 2.0 pitch; 1.2 wide at the body, tapering
SK_LEG = (0.4, 1.0, 2.5)      # frame legs at +-4.15
SK_PIN_X = (-2.0, 0.0, 2.0)
SK_LEG_X = 4.15

# --- nice!nano v2 on sockets
NN_W, NN_L = 18.0, 33.3       # [datasheet]
NN_T = 1.0                    # [estimate] PCB thickness
NN_ROW_X, NN_PITCH, NN_PINS = 7.62, 2.54, 13
SOCKET_H = 3.0                # [estimate] socket strip height, sets the nano's height
SOCKET_W = 2.54
USB = (9.0, 7.5, 4.0)         # USB-C shell, x, y, z; top is 8.0 above the PCB [measured]; 0.5 past the board's USB end
USB_OVERHANG = 0.5


def box(cx, cy, sx, sy, z0, z1):
    return cq.Workplane("XY").box(sx, sy, z1 - z0, centered=(True, True, False)).translate((cx, cy, z0))


def cyl(cx, cy, d, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).center(cx, cy).circle(d / 2).extrude(z1 - z0)


def lp3():
    parts = [box(0, 0, LP_HOUSING, LP_HOUSING, 0, LP_HOUSING_H),
             box(0, 0, LP_STEM, LP_STEM, LP_HOUSING_H, LP_STEM_TOP),
             cyl(0, 0, LP_POST_D, -LP_POST_L, 0)]
    parts += [cyl(s * LP_PEG_X, 0, LP_PEG_D, -LP_PEG_L, 0) for s in (-1, 1)]
    px, py, pl = LP_PIN
    parts += [box(x, y, px, py, -pl, 0) for x, y in LP_PINS]
    return parts


def sk12d07vg4():
    bx, by, bz = SK_BODY
    s = SK_SLIDER
    slider_y = -by / 2 - SK_SLIDER_L / 2
    parts = [box(0, 0, bx, by, 0, bz),
             box(0, slider_y, s, SK_SLIDER_L, SK_SLIDER_Z, SK_SLIDER_Z + s)]
    px, py, pl = SK_PIN
    parts += [box(x, 0, px, py, -pl, 0) for x in SK_PIN_X]
    lx, ly, ll = SK_LEG
    parts += [box(sx * SK_LEG_X, 0, lx, ly, -ll, 0) for sx in (-1, 1)]
    return parts


def nice_nano():
    col = NN_PITCH * NN_PINS
    z_pcb = SOCKET_H
    ux, uy, uz = USB
    usb_y = NN_L / 2 + USB_OVERHANG - uy / 2
    return [box(-NN_ROW_X, 0, SOCKET_W, col, 0, SOCKET_H),
            box(NN_ROW_X, 0, SOCKET_W, col, 0, SOCKET_H),
            box(0, 0, NN_W, NN_L, z_pcb, z_pcb + NN_T),
            box(0, usb_y, ux, uy, z_pcb + NN_T, z_pcb + NN_T + uz)]


def stable_step(path):
    """Pin what changes on every export of a STEP file: the timestamp and the random UUIDs that
    OpenCascade and CadQuery use as part names. Replaced in order of appearance, so an unchanged
    model writes an identical file."""
    s = Path(path).read_text()
    s = re.sub(r"(FILE_NAME\('[^']*',)'[^']*'", r"\1'2000-01-01T00:00:00'", s, count=1)
    ids = {}
    ns = uuid.UUID("6f1d5c2e-1d2a-4c4e-9a59-6465636b6572")
    s = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
               lambda m: ids.setdefault(m.group(0), str(uuid.uuid5(ns, f"step/{len(ids)}"))), s)
    Path(path).write_text(s)


MODELS = {"SW_Gateron_LP3": lp3, "SK12D07VG4": sk12d07vg4, "nice_nano_v2": nice_nano}


def fuse(parts):
    out = parts[0]
    for p in parts[1:]:
        out = out.union(p)
    return out


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, fn in MODELS.items():
        shape = fuse(fn())
        cq.exporters.export(shape, str(OUT / f"{name}.step"))
        stable_step(OUT / f"{name}.step")
        bb = shape.val().BoundingBox()
        print(f"wrote {name}.step  x {bb.xmin:.2f}..{bb.xmax:.2f}  y {bb.ymin:.2f}..{bb.ymax:.2f}  "
              f"z {bb.zmin:.2f}..{bb.zmax:.2f}")
