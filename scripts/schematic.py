"""Generate the decker symbol library and schematic.

    python3 scripts/schematic.py

Writes kicad-libraries/decker.kicad_sym and kicad/decker.kicad_sch. Nets are joined with labels,
not wires. UUIDs are derived from the reference designators, so regenerating keeps the PCB's
links to the schematic.

Matrix: col2row. COLc -> switch -> diode anode, diode cathode -> ROWr.
Pins follow the pin table in zmk/README.md and zmk/config/boards/shields/decker/decker.overlay.
"""
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SYM_LIB = ROOT / "kicad-libraries" / "decker.kicad_sym"
SCH = ROOT / "kicad" / "decker.kicad_sch"

ROWS, COLS = 4, 10
# nice!nano D-number for each row / column (zmk/README.md pin table)
ROW_PINS = ["D1", "D0", "D2", "D3"]
COL_PINS = ["D4", "D5", "D6", "D7", "D8", "D15", "D18", "D19", "D20", "D21"]
# nice!nano pins, same order and pad numbers as the nice_nano_v2 footprint
NN_LEFT = ["B-", "D1", "D0", "GND", "GND", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9"]
NN_RIGHT = ["B+", "RAW", "GND", "RST", "VCC", "D21", "D20", "D19", "D18", "D15", "D14", "D16", "D10"]

NS = uuid.UUID("6f1d5c2e-1d2a-4c4e-9a59-6465636b6572")   # fixed namespace for stable uuids


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(str(p) for p in parts)))


ROOT_UUID = uid("schematic")
FONT = "(effects (font (size 1.27 1.27)))"
HIDE = "(effects (font (size 1.27 1.27)) hide)"


# ---------------------------------------------------------------- symbols (library coordinates, y up)
def pin(num, name, x, y, angle, length=2.54):
    return (f'(pin passive line (at {x:g} {y:g} {angle}) (length {length:g}) '
            f'(name "{name}" {FONT}) (number "{num}" {FONT}))')


def rectangle(x0, y0, x1, y1):
    return (f'(rectangle (start {x0:g} {y0:g}) (end {x1:g} {y1:g}) '
            f'(stroke (width 0.254) (type default)) (fill (type background)))')


def polyline(*pts):
    xy = " ".join(f"(xy {x:g} {y:g})" for x, y in pts)
    return f'(polyline (pts {xy}) (stroke (width 0.254) (type default)) (fill (type none)))'


SYMBOLS = {
    # name: (reference prefix, footprint, hide pin names, graphics, pins)
    "SW": ("SW", "decker:SW_Gateron_LP3", True,
           [polyline((-2.54, 0), (2.54, 1.27)), polyline((-2.54, 0), (-3.81, 0)), polyline((2.54, 0), (3.81, 0))],
           [pin("1", "1", -5.08, 0, 0, 1.27), pin("2", "2", 5.08, 0, 180, 1.27)]),
    "D": ("D", "decker:D_DO-35_SOD27_P7.62mm_Horizontal", True,
          [polyline((1.27, 1.27), (1.27, -1.27), (-1.27, 0), (1.27, 1.27)), polyline((-1.27, 1.27), (-1.27, -1.27))],
          [pin("1", "K", -3.81, 0, 0), pin("2", "A", 3.81, 0, 180)]),
    "SW_SPDT": ("SW", "decker:SK12D07VG4", False,
                [rectangle(-2.54, 3.81, 2.54, -3.81)],
                [pin("COM", "COM", -5.08, 0, 0), pin("1", "1", 5.08, 2.54, 180), pin("2", "2", 5.08, -2.54, 180)]),
    "Battery": ("J", "decker:PinHeader_1x02_P2.54mm_Vertical", False,
                [rectangle(-2.54, 3.81, 2.54, -1.27)],
                [pin("1", "+", 5.08, 2.54, 180), pin("2", "-", 5.08, 0, 180)]),
    "nice_nano_v2": ("U", "decker:nice_nano_v2", False,
                     [rectangle(-10.16, 17.78, 10.16, -17.78)],
                     [pin(i + 1, n, -12.7, 15.24 - 2.54 * i, 0) for i, n in enumerate(NN_LEFT)]
                     + [pin(26 - i, n, 12.7, 15.24 - 2.54 * i, 180) for i, n in enumerate(NN_RIGHT)]),
}


def symbol_def(name, lib_prefix=""):
    ref, fp, hide_names, graphics, pins = SYMBOLS[name]
    pn = "(pin_names (offset 0.254) hide)" if hide_names else "(pin_names (offset 0.254))"
    return "\n".join([
        f'  (symbol "{lib_prefix}{name}" {pn} (in_bom yes) (on_board yes)',
        f'    (property "Reference" "{ref}" (at 0 5.08 0) {FONT})',
        f'    (property "Value" "{name}" (at 0 -5.08 0) {FONT})',
        f'    (property "Footprint" "{fp}" (at 0 0 0) {HIDE})',
        f'    (property "Datasheet" "" (at 0 0 0) {HIDE})',
        f'    (symbol "{name}_0_1" {" ".join(graphics)})',
        f'    (symbol "{name}_1_1" {" ".join(pins)})',
        "  )"])


def symbol_lib():
    body = "\n".join(symbol_def(n) for n in SYMBOLS)
    return f'(kicad_symbol_lib (version 20220914) (generator "decker-schematic.py")\n{body}\n)\n'


# ---------------------------------------------------------------- schematic (sheet coordinates, y down)
def pin_xy(name, number, x, y, rot):
    """Sheet position of a symbol pin, for a symbol placed at (x, y) rotated by rot (0 or 180)."""
    for p in SYMBOLS[name][4]:
        if f'(number "{number}"' in p:
            px, py = (float(v) for v in p.split("(at ")[1].split()[:2])
            break
    if rot == 180:
        px, py = -px, -py
    return round(x + px, 4), round(y - py, 4)


class Sheet:
    def __init__(self):
        self.items = []

    def symbol(self, name, ref, value, x, y, rot=0):
        fp = SYMBOLS[name][1]
        pins = " ".join(f'(pin "{p.split(chr(34))[3]}" (uuid {uid(ref, "pin", i)}))'
                        for i, p in enumerate(SYMBOLS[name][4]))
        self.items.append("\n".join([
            f'  (symbol (lib_id "decker:{name}") (at {x:g} {y:g} {rot}) (unit 1)',
            f'    (in_bom yes) (on_board yes) (dnp no) (uuid {uid(ref)})',
            f'    (property "Reference" "{ref}" (at {x:g} {y - 3.81:g} 0) {FONT})',
            f'    (property "Value" "{value}" (at {x:g} {y + 3.81:g} 0) {HIDE})',
            f'    (property "Footprint" "{fp}" (at {x:g} {y:g} 0) {HIDE})',
            f'    (property "Datasheet" "" (at {x:g} {y:g} 0) {HIDE})',
            f'    {pins}',
            f'    (instances (project "decker" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))',
            "  )"]))

    def label(self, net, xy, right=True):
        x, y = xy
        angle, justify = (0, "left bottom") if right else (180, "right bottom")
        self.items.append(f'  (label "{net}" (at {x:g} {y:g} {angle}) '
                          f'(effects (font (size 1.27 1.27)) (justify {justify})) (uuid {uid("label", net, x, y)}))')

    def no_connect(self, xy):
        x, y = xy
        self.items.append(f'  (no_connect (at {x:g} {y:g}) (uuid {uid("nc", x, y)}))')

    def text(self, s, x, y):
        self.items.append(f'  (text "{s}" (at {x:g} {y:g} 0) (effects (font (size 2 2)) (justify left bottom)) '
                          f'(uuid {uid("text", s)}))')

    def render(self):
        libs = "\n".join(symbol_def(n, "decker:") for n in SYMBOLS)
        return "\n".join([
            f'(kicad_sch (version 20230121) (generator "decker-schematic.py")',
            f'  (uuid {ROOT_UUID})',
            '  (paper "A3")',
            '  (title_block (title "decker") (comment 1 "Generated by scripts/schematic.py, do not edit by hand"))',
            f'  (lib_symbols\n{libs}\n  )',
            *self.items,
            '  (sheet_instances (path "/" (page "1")))',
            ")", ""])


def build():
    s = Sheet()
    g = 1.27
    # --- key matrix: one cell per key, row-major numbering (SW1..SW40, D1..D40)
    x0, y0, dx, dy = 30 * g, 40 * g, 28 * g, 14 * g
    s.text("Key matrix (col2row): COL -> switch -> diode -> ROW", x0 - 5 * g, y0 - 8 * g)
    for r in range(ROWS):
        for c in range(COLS):
            n = r * COLS + c + 1
            x, y = x0 + c * dx, y0 + r * dy
            s.symbol("SW", f"SW{n}", "Gateron_LP3", x, y)
            # diode rotated 180: anode (pin 2) on the left, on the switch's pin 2
            s.symbol("D", f"D{n}", "1N4148", x + 8.89, y, 180)
            s.label(f"COL{c}", pin_xy("SW", "1", x, y, 0), right=False)
            s.label(f"ROW{r}", pin_xy("D", "1", x + 8.89, y, 180))
    # --- controller
    ux, uy = 60 * g, 140 * g
    s.text("nice!nano v2 (component side up, USB at the back edge)", ux - 25 * g, uy - 18 * g)
    s.symbol("nice_nano_v2", "U1", "nice_nano_v2", ux, uy)
    nets = {p: f"ROW{i}" for i, p in enumerate(ROW_PINS)}
    nets.update({p: f"COL{i}" for i, p in enumerate(COL_PINS)})
    nets.update({"B-": "GND", "B+": "B+"})
    for side, names, first in [(-1, NN_LEFT, 1), (1, NN_RIGHT, 26)]:
        for i, name in enumerate(names):
            num = first + i if side < 0 else first - i
            xy = pin_xy("nice_nano_v2", str(num), ux, uy, 0)
            if name in nets:
                s.label(nets[name], xy, right=side > 0)
            else:
                s.no_connect(xy)
    # --- battery and power switch: battery + -> COM, position 1 -> B+, position 2 open
    bx, by = 140 * g, 132 * g
    s.text("Battery: + -> power switch -> nice!nano B+, - -> B-", bx - 10 * g, by - 10 * g)
    s.symbol("Battery", "J1", "Battery", bx, by)
    s.label("VBAT", pin_xy("Battery", "1", bx, by, 0))
    s.label("GND", pin_xy("Battery", "2", bx, by, 0))
    sx, sy = bx + 30 * g, by
    s.symbol("SW_SPDT", "SW41", "SK12D07VG4", sx, sy)
    s.label("VBAT", pin_xy("SW_SPDT", "COM", sx, sy, 0), right=False)
    s.label("B+", pin_xy("SW_SPDT", "1", sx, sy, 0))
    s.no_connect(pin_xy("SW_SPDT", "2", sx, sy, 0))
    return s


if __name__ == "__main__":
    SYM_LIB.write_text(symbol_lib())
    SCH.parent.mkdir(exist_ok=True)
    SCH.write_text(build().render())
    print("wrote", SYM_LIB.relative_to(ROOT), "and", SCH.relative_to(ROOT))
