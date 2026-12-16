"""Generate the decker-specific footprints into kicad-libraries/decker.pretty.

    python3 scripts/footprints.py

SW_Gateron_LP3   Gateron low profile 3.0, 5-pin: MX pins and side pegs, larger centre post.
nice_nano_v2     nice!nano v2 on sockets, 2 x 13 pins, component side up, USB toward -y (the
                 keyboard's back edge). The 13th row (B- / B+) is the one a Pro Micro lacks.

Frame: KiCad footprint coordinates, x right, y down, origin at the switch centre / board centre.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "kicad-libraries" / "decker.pretty"

# --- Gateron LP 3.0 (measured: centre post Ø4.6, sticks out 4.0 below the housing; 14 x 14 housing)
SW_HOUSING = 14.0
SW_CAP = 18.2           # assumed 1u cap base, for the spacing drawing only
SW_PITCH = 19.0
SW_CENTRE_DRILL = 5.0   # post Ø4.6 + 0.2 per side
SW_PEG_DRILL = 1.75     # MX side pegs
SW_PEG_X = 5.08
SW_PIN_DRILL = 1.5      # MX pins
SW_PIN_PAD = 2.2
SW_PINS = [("1", -3.81, -2.54), ("2", 2.54, -5.08)]

# --- nice!nano v2
NN_W, NN_L = 18.0, 33.3
NN_ROW_X = 7.62         # half of the 15.24 mm header spacing
NN_PITCH = 2.54
NN_DRILL, NN_PAD = 1.0, 1.7
# top to bottom (USB end first), component side up
NN_LEFT = ["B-", "D1", "D0", "GND", "GND", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9"]
NN_RIGHT = ["B+", "RAW", "GND", "RST", "VCC", "D21", "D20", "D19", "D18", "D15", "D14", "D16", "D10"]


# 3D models: ours from scripts/models.py, found relative to the project so any clone works
MODEL_DIR = "${KIPRJMOD}/../kicad-libraries/decker.3dshapes"


# --- M2 holes (stack clamps and cover pillars)
M2_DRILL = 2.2
M2_RING = 3.4


def line(x0, y0, x1, y1, layer, w=0.12):
    return (f'  (fp_line (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) '
            f'(stroke (width {w:g}) (type solid)) (layer "{layer}"))')


def rect(w, h, layer, cx=0.0, cy=0.0, lw=0.12):
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
    return "\n".join([line(x0, y0, x1, y0, layer, lw), line(x1, y0, x1, y1, layer, lw),
                      line(x1, y1, x0, y1, layer, lw), line(x0, y1, x0, y0, layer, lw)])


def text(kind, value, x, y, layer, size=1.0, hide=False):
    h = " hide" if hide else ""
    t = size * 0.15
    return (f'  (fp_text {kind} "{value}" (at {x:g} {y:g}) (layer "{layer}"){h}\n'
            f'    (effects (font (size {size:g} {size:g}) (thickness {t:g}))))')


def npth(x, y, d):
    return (f'  (pad "" np_thru_hole circle (at {x:g} {y:g}) (size {d:g} {d:g}) (drill {d:g}) '
            f'(layers "*.Cu" "*.Mask"))')


def tht(num, x, y, pad, drill, shape="circle"):
    return (f'  (pad "{num}" thru_hole {shape} (at {x:g} {y:g}) (size {pad:g} {pad:g}) '
            f'(drill {drill:g}) (layers "*.Cu" "*.Mask"))')


def model(name):
    return (f'  (model "{MODEL_DIR}/{name}.step"\n'
            '    (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')


def footprint(name, descr, body, attr="through_hole"):
    return (f'(footprint "{name}" (version 20221018) (generator "decker-footprints.py")\n'
            f'  (layer "F.Cu")\n  (descr "{descr}")\n  (attr {attr})\n'
            + "\n".join(body) + "\n)\n")


def switch():
    h = SW_HOUSING / 2
    body = [
        text("reference", "REF**", 0, h + 1.2, "F.SilkS"),
        text("value", "Gateron_LP3", 0, h + 2.6, "F.Fab"),
        rect(SW_HOUSING, SW_HOUSING, "F.SilkS"),
        rect(SW_HOUSING, SW_HOUSING, "F.Fab", lw=0.1),
        # courtyard at the housing: the inner-column diodes sit 0.3 mm from it
        rect(SW_HOUSING, SW_HOUSING, "F.CrtYd", lw=0.05),
        rect(SW_CAP, SW_CAP, "Dwgs.User", lw=0.1),
        rect(SW_PITCH, SW_PITCH, "Dwgs.User", lw=0.05),
        npth(0, 0, SW_CENTRE_DRILL),
        npth(-SW_PEG_X, 0, SW_PEG_DRILL),
        npth(SW_PEG_X, 0, SW_PEG_DRILL),
    ] + [tht(n, x, y, SW_PIN_PAD, SW_PIN_DRILL) for n, x, y in SW_PINS] + [model("SW_Gateron_LP3")]
    return footprint("SW_Gateron_LP3",
                     "Gateron low profile 3.0, 5-pin, MX pin layout, Ø5.0 centre hole", body)


def nice_nano():
    y0 = -(len(NN_LEFT) - 1) * NN_PITCH / 2
    body = [
        text("reference", "REF**", 0, 3.0, "F.SilkS"),     # under the nano, between the pin labels
        text("value", "nice_nano_v2", 0, 6.0, "F.Fab"),
        rect(NN_W, NN_L, "F.SilkS"),
        rect(NN_W, NN_L, "F.Fab", lw=0.1),
        # courtyard at the board outline: the nano sits high on its socket, and the cover
        # standoffs stand 0.3 mm from its edges
        rect(NN_W, NN_L, "F.CrtYd", lw=0.05),
        rect(9.0, 7.5, "F.Fab", cy=-NN_L / 2 + 3.25, lw=0.1),   # USB-C shell
        text("user", "USB", 0, -NN_L / 2 + 3.5, "F.Fab", 0.8),
    ]
    # pads: 1..13 down the left column, 14..26 up the right column (DIP order)
    for i, name in enumerate(NN_LEFT):
        y = y0 + i * NN_PITCH
        body.append(tht(i + 1, -NN_ROW_X, y, NN_PAD, NN_DRILL, "rect" if i == 0 else "circle"))
        body.append(text("user", name, -NN_ROW_X + 2.3, y, "F.SilkS", 0.8))
    for i, name in enumerate(NN_RIGHT):
        y = y0 + i * NN_PITCH
        body.append(tht(26 - i, NN_ROW_X, y, NN_PAD, NN_DRILL))
        body.append(text("user", name, NN_ROW_X - 2.3, y, "F.SilkS", 0.8))
    body.append(model("nice_nano_v2"))
    return footprint("nice_nano_v2",
                     "nice!nano v2, 2 x 13 on sockets, component side up, USB at -y", body)


def m2_hole():
    """Plated M2 clearance hole with a slim ring, for every M2 hole on the board: the stack clamps
    and the cover pillars. The ring matches the standoff's Ø3.15 base, which sits on copper; bolt
    heads (Ø3.7-4.15) overhang it slightly onto the solder mask."""
    body = [
        text("reference", "REF**", 0, 3.0, "F.Fab"),
        text("value", "Hole_M2", 0, 4.4, "F.Fab"),
        f'  (fp_circle (center 0 0) (end {M2_RING / 2 + 0.1:g} 0) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))',
        tht("1", 0, 0, M2_RING, M2_DRILL),
    ]
    return footprint("Hole_M2", "M2 clearance hole, plated, Ø3.4 ring", body,
                     attr="board_only exclude_from_pos_files exclude_from_bom")


if __name__ == "__main__":
    for name, fp in [("SW_Gateron_LP3", switch()), ("nice_nano_v2", nice_nano()),
                     ("Hole_M2", m2_hole())]:
        (OUT / f"{name}.kicad_mod").write_text(fp)
        print("wrote", name)
