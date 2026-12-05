"""Build kicad/decker.kicad_pcb from the schematic: footprints, nets, placement and outline.

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
        scripts/pcb.py [--force]

Runs with KiCad's bundled Python (needs pcbnew). Reads the netlist with kicad-cli, so every
footprint is linked to its schematic symbol (no "Update PCB from schematic" step needed).
Refuses to overwrite a board that already has tracks unless --force is given, so it can't wipe
routing.

Frame: KiCad board coordinates, x right, y down (y = 0 is the back edge, where the USB-C is).
"""
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew

from stable_ids import stabilize

ROOT = Path(__file__).resolve().parent.parent
SCH = ROOT / "kicad" / "decker.kicad_sch"
PCB = ROOT / "kicad" / "decker.kicad_pcb"
FP_LIB = str(ROOT / "kicad-libraries" / "decker.pretty")
KICAD_CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"

# --- grid ------------------------------------------------------------------------------------
PITCH = 19.0
ROWS, COLS_HALF = 4, 5
CAP = 18.2                  # DSA 1u at the base

# --- centre column (offsets from the column centre line) ---------------------------------------
NN_W, NN_L = 18.0, 33.3     # nice!nano board
NN_CLEAR = 0.3              # nano edge to anything beside it
STANDOFF_D = 3.15           # brass M2 standoff under each cover pillar
POCKET_D = 3.4              # standoff pocket in the cover pillars
COVER_WALL = 1.2
# The battery sets the column width: nothing stands beside the nano. The pillars are open on the
# inside, built into the side walls (the wall is the pillar's outer curve): two at the front
# corners, two just in front of the nano (as on xiao_256).
BATTERY_W = 20.0            # 20 x 25 mm LiPo
BAY_TO_WALL = 0.5           # battery bay side to the cover's inner wall
COVER_HALF = BATTERY_W / 2 + BAY_TO_WALL + COVER_WALL                  # 11.7
SCREW_X = COVER_HALF - COVER_WALL - POCKET_D / 2                       # 8.8
INNER_DIODE = 8.3           # inner columns: diode offset from the key centre, toward the column
                            # (the diode body clears the 14 mm switch housing by 0.3)
DIODE_TO_COVER = 1.5        # diode axis to the cover's outer face
INNER_KEY_X = COVER_HALF + INNER_DIODE + DIODE_TO_COVER                # 21.5, key centre to column centre

# --- along the column, from the back edge ---------------------------------------------------
NN_INSET = 1.5              # nano's back edge to the PCB's back edge, room for the cover's back wall
BOARD_H = ROWS * PITCH
SCREW_Y_FRONT = BOARD_H - (COVER_WALL + POCKET_D / 2 + 0.3)            # 72.8
# middle pillars: in front of the nano (it ends at 34.8), clear of the column lanes that run in
# under row 1 (up to y 35.1)
SCREW_Y_MID = 37.2
PILLAR_R = POCKET_D / 2 + COVER_WALL                                   # pillar's outer curve
# SK12D07VG4: pad row to the slider tip, placed flush with the front edge. xiao_256 has the pad
# row 5.0 mm from its edge and the slider sticks out ~1 mm, so the tip is ~6.0-6.2 (2.2 body +
# 4 mm slider); 6.2 keeps it from ever sticking out.
PWR_SLIDER_TIP = 6.2
PWR_BODY_BACK = 2.2         # pad row to the body's back face
BAY_TO_SWITCH = 0.5         # battery bay end to the switch body's back face
BAY_HALF = COVER_HALF - COVER_WALL - BAY_TO_WALL                       # 10.0

# --- diodes (as on xiao_256: upright in the gap beside the switch, cathode toward the front) ----
DIODE_X = 9.5               # outer columns
DIODE_Y = 4.12              # cathode pad below the key centre; anode 7.62 above it
DIODE_ROT = 90

BOARD_R = 1.6
ORIGIN = (20.0, 20.0)       # where the board's back-left corner sits on the KiCad page


def key_x(col):
    """Key centre x from the board's left edge, columns 0-9."""
    left_inner = PITCH / 2 + (COLS_HALF - 1) * PITCH
    centre = left_inner + INNER_KEY_X
    if col < COLS_HALF:
        return left_inner - (COLS_HALF - 1 - col) * PITCH
    return centre + INNER_KEY_X + (col - COLS_HALF) * PITCH


def column_centre():
    return PITCH / 2 + (COLS_HALF - 1) * PITCH + INNER_KEY_X


def board_w():
    return key_x(2 * COLS_HALF - 1) + PITCH / 2


def key_y(row):
    return PITCH / 2 + row * PITCH


def diode_x(col):
    inner = col in (COLS_HALF - 1, COLS_HALF)
    off = INNER_DIODE if inner else DIODE_X
    return key_x(col) + (off if col < COLS_HALF else -off)


def mount_holes():
    """(x, y, footprint): stack clamps where four switches meet (4 per half), and the 4 cover
    pillars. All use the same plated hole with a slim ring."""
    pts = []
    for cols in ((0, 1), (3, 4), (5, 6), (8, 9)):
        x = (key_x(cols[0]) + key_x(cols[1])) / 2
        for rows in ((0, 1), (2, 3)):
            pts.append((x, (key_y(rows[0]) + key_y(rows[1])) / 2, "Hole_M2"))
    cx = column_centre()
    for y in (SCREW_Y_MID, SCREW_Y_FRONT):
        pts += [(cx - SCREW_X, y, "Hole_M2"), (cx + SCREW_X, y, "Hole_M2")]
    return pts


# ---------------------------------------------------------------------------------------------
def netlist():
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "decker.xml"
        subprocess.run([KICAD_CLI, "sch", "export", "netlist", str(SCH), "--format", "kicadxml",
                        "-o", str(out)], check=True, capture_output=True)
        root = ET.parse(out).getroot()
    comps = {}
    for c in root.iter("comp"):
        comps[c.get("ref")] = {"footprint": c.findtext("footprint"), "value": c.findtext("value"),
                               "uuid": c.findtext("tstamps")}
    pads = {}
    for n in root.iter("net"):
        for node in n.iter("node"):
            pads[(node.get("ref"), node.get("pin"))] = n.get("name")
    return comps, pads


def mm(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(ORIGIN[0] + x), pcbnew.FromMM(ORIGIN[1] + y))


def place(fp, x, y, rot=0):
    fp.SetPosition(mm(x, y))
    fp.SetOrientationDegrees(rot)


def positions():
    pos = {}
    for r in range(ROWS):
        for c in range(2 * COLS_HALF):
            n = r * 2 * COLS_HALF + c + 1
            pos[f"SW{n}"] = (key_x(c), key_y(r), 0)
            pos[f"D{n}"] = (diode_x(c), key_y(r) + DIODE_Y, DIODE_ROT)
    cx = column_centre()
    pos["U1"] = (cx, NN_INSET + NN_L / 2, 0)
    pwr_y = BOARD_H - PWR_SLIDER_TIP
    pos["SW41"] = (cx, pwr_y, 0)
    # battery header on the centre line between the middle pillars, pins across the column:
    # pin 1 (+) right, pin 2 (-) left, toward B- / GND
    pos["J1"] = (cx + 1.27, SCREW_Y_MID, 270)
    return pos


def outline(board):
    w, h, r = board_w(), BOARD_H, BOARD_R
    segs = [((r, 0), (w - r, 0)), ((w, r), (w, h - r)), ((w - r, h), (r, h)), ((0, h - r), (0, r))]
    k = r * (1 - 0.5 ** 0.5)    # corner arc midpoint inset
    arcs = [((0, r), (k, k), (r, 0)), ((w - r, 0), (w - k, k), (w, r)),
            ((w, h - r), (w - k, h - k), (w - r, h)), ((r, h), (k, h - k), (0, h - r))]
    for a, b in segs:
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(mm(*a)); s.SetEnd(mm(*b))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.1))
        board.Add(s)
    for a, m, b in arcs:
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(mm(*a), mm(*m), mm(*b))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.1))
        board.Add(s)


def drawing_rect(board, x0, y0, x1, y1, layer, label=None):
    s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_RECT)
    s.SetStart(mm(x0, y0)); s.SetEnd(mm(x1, y1))
    s.SetLayer(layer); s.SetWidth(pcbnew.FromMM(0.1))
    board.Add(s)
    if label:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(label); t.SetPosition(mm((x0 + x1) / 2, (y0 + y1) / 2))
        t.SetLayer(layer); t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1), pcbnew.FromMM(1)))
        board.Add(t)


def build():
    comps, pads = netlist()
    board = pcbnew.BOARD()
    nets = {}
    for name in sorted(set(pads.values())):
        nets[name] = pcbnew.NETINFO_ITEM(board, name)
        board.Add(nets[name])

    pos = positions()
    for ref, c in sorted(comps.items()):
        lib, name = c["footprint"].split(":")
        fp = pcbnew.FootprintLoad(FP_LIB, name)
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetPath(pcbnew.KIID_PATH(f"/{c['uuid']}"))
        board.Add(fp)
        place(fp, *pos[ref])
        ref_text = fp.Reference()
        if ref.startswith("D") or ref == "SW41":   # these labels would land on outlines or pads
            ref_text.SetLayer(pcbnew.F_Fab)
        ref_text.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1), pcbnew.FromMM(1)))
        ref_text.SetTextThickness(pcbnew.FromMM(0.15))
        for pad in fp.Pads():
            net = pads.get((ref, pad.GetNumber()))
            if net in nets:
                pad.SetNet(nets[net])

    for i, (x, y, name) in enumerate(mount_holes(), 1):
        fp = pcbnew.FootprintLoad(FP_LIB, name)
        fp.SetReference(f"H{i}")
        fp.SetValue("M2")
        fp.SetFPID(pcbnew.LIB_ID("decker", name))
        fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        board.Add(fp)
        place(fp, x, y)

    outline(board)
    cx = column_centre()
    # cover footprint and battery bay, for reference while routing
    drawing_rect(board, cx - COVER_HALF, 0, cx + COVER_HALF, BOARD_H, pcbnew.Dwgs_User, "cover")
    bay_y0 = SCREW_Y_MID + PILLAR_R + 0.5
    bay_y1 = BOARD_H - PWR_SLIDER_TIP - PWR_BODY_BACK - BAY_TO_SWITCH
    drawing_rect(board, cx - BAY_HALF, bay_y0, cx + BAY_HALF, bay_y1, pcbnew.Dwgs_User,
                 f"battery {2 * BAY_HALF:g} x {bay_y1 - bay_y0:.1f}")
    return board


def main():
    force = "--force" in sys.argv
    if PCB.exists() and not force:
        old = pcbnew.LoadBoard(str(PCB))
        if len(old.GetTracks()) > 0:
            sys.exit(f"{PCB.name} has {len(old.GetTracks())} tracks/vias; not overwriting (use --force)")
    board = build()
    stabilize(board)
    pcbnew.SaveBoard(str(PCB), board)
    cx = column_centre()
    print(f"board {board_w():.2f} x {BOARD_H:g} mm, column centre x = {cx:.2f}")
    print(f"inner key centres {2 * INNER_KEY_X:.2f} mm apart (column adds {2 * INNER_KEY_X - PITCH:.2f})")
    print(f"cover {2 * COVER_HALF:.2f} mm wide, screws at +-{SCREW_X:.2f}, y = {SCREW_Y_MID:.2f} / {SCREW_Y_FRONT:.2f}")
    print(f"cap to cover clearance {INNER_KEY_X - COVER_HALF - CAP / 2:.2f} mm")


if __name__ == "__main__":
    main()
