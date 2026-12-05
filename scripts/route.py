"""Route kicad/decker.kicad_pcb: every trace at a planned position, no autorouter.

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
        scripts/route.py

Replaces all tracks and vias on the board. Run scripts/pcb.py first (placement); this reads the
pad positions from the placed board.

Plan (board frame: x right, y down, y = 0 at the back edge):
- Columns: B.Cu vertical through each column's pin-1 pads.
- Rows: F.Cu horizontal through each row's diode cathodes; F.Cu link from each switch's pin 2 to
  its diode's anode.
- Column exits: a via drops each column onto an F.Cu lane in the gap between two switch rows,
  which runs to a corridor beside the nano and turns to the column's nano pin. Lanes are ordered
  so nothing crosses: in the gap below row 0 the columns turn down to their pins, in the gap below
  row 1 they turn up.
- Left-half rows: switch to B.Cu at the inner diode's cathode and climb the left corridor to the
  nano's left pins. Rows 2 and 3 pass the middle cover pillar on its outside first.
- Right-half rows: B.Cu up the right corridor, then left under the nano between its pins, and into
  the same left pins from the inside.
- Power: GND from B- to the battery header (between the middle pillars) on F.Cu; B+ from the
  nano down the column to the power switch on F.Cu; VBAT from the header to the switch on B.Cu.
"""
from pathlib import Path

import pcbnew

from stable_ids import stabilize

ROOT = Path(__file__).resolve().parent.parent
PCB = ROOT / "kicad" / "decker.kicad_pcb"
ORIGIN = (20.0, 20.0)

SIGNAL_W = 0.25
POWER_W = 0.4
VIA_D, VIA_DRILL = 0.6, 0.3
LANE_PITCH = 0.65           # lanes that pass a via: 0.3 via radius + 0.2 clearance + 0.125 half track
GAP_LANE0 = 5.3             # first lane below a row, from the row's key centre (cathode pad ends at +4.92)

ROWS, COLS = 4, 10
# nice!nano pad numbers (nice_nano_v2 footprint: 1-13 down the left column, 14-26 up the right)
ROW_PAD = ["2", "3", "6", "7"]                                    # D1 D0 D2 D3
COL_PAD = ["8", "9", "10", "11", "12", "17", "18", "19", "20", "21"]

# corridor x positions, as offsets from the nano's pin columns (left pins at -, right pins at +)
CORRIDOR_STEP = 0.65


class Router:
    def __init__(self, board):
        self.board = board

    def net(self, name):
        n = self.board.FindNet(name)
        assert n is not None, name
        return n

    def pad(self, ref, num):
        fp = self.board.FindFootprintByReference(ref)
        for p in fp.Pads():
            if p.GetNumber() == num:
                v = p.GetPosition()
                return pcbnew.ToMM(v.x) - ORIGIN[0], pcbnew.ToMM(v.y) - ORIGIN[1]
        raise KeyError((ref, num))

    @staticmethod
    def v(xy):
        return pcbnew.VECTOR2I(pcbnew.FromMM(xy[0] + ORIGIN[0]), pcbnew.FromMM(xy[1] + ORIGIN[1]))

    def path(self, net, layer, pts, width=SIGNAL_W):
        for a, b in zip(pts, pts[1:]):
            if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6:
                continue
            t = pcbnew.PCB_TRACK(self.board)
            t.SetStart(self.v(a)); t.SetEnd(self.v(b))
            t.SetWidth(pcbnew.FromMM(width)); t.SetLayer(layer)
            t.SetNet(self.net(net))
            self.board.Add(t)

    def via(self, net, xy):
        v = pcbnew.PCB_VIA(self.board)
        v.SetPosition(self.v(xy))
        v.SetWidth(pcbnew.FromMM(VIA_D)); v.SetDrill(pcbnew.FromMM(VIA_DRILL))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(self.net(net))
        self.board.Add(v)


def sw(r, c):
    return f"SW{r * COLS + c + 1}"


def dio(r, c):
    return f"D{r * COLS + c + 1}"


def route(board):
    for t in list(board.GetTracks()):
        board.Delete(t)
    R = Router(board)
    F, B = pcbnew.F_Cu, pcbnew.B_Cu
    # key centre y: pin 1 sits 2.54 above it
    key_y = [R.pad(sw(r, 0), "1")[1] + 2.54 for r in range(ROWS)]
    nn_left_x = R.pad("U1", "1")[0]
    nn_right_x = R.pad("U1", "26")[0]
    pin = {p: R.pad("U1", p) for p in [str(i) for i in range(1, 27)]}

    # --- matrix: columns (B.Cu), rows (F.Cu), switch -> diode links (F.Cu)
    for c in range(COLS):
        pts = [R.pad(sw(r, c), "1") for r in range(ROWS)]
        R.path(f"/COL{c}", B, pts)
    for r in range(ROWS):
        for half in (range(0, 5), range(5, 10)):
            R.path(f"/ROW{r}", F, [R.pad(dio(r, c), "1") for c in half])
        for c in range(COLS):
            p2 = R.pad(sw(r, c), "2")
            an = R.pad(dio(r, c), "2")
            net = f"Net-(D{r * COLS + c + 1}-A)"
            if c < 5:   # diode to the right: along y of pin 2, then 45 deg down onto the anode
                dy = an[1] - p2[1]
                R.path(net, F, [p2, (an[0] - dy, p2[1]), an])
            else:       # diode to the left: up over pin 1, across, down onto the anode
                top = p2[1] - 1.52
                R.path(net, F, [p2, (p2[0], top), (an[0], top), an])

    # --- column exits on F.Cu lanes
    lane0 = [key_y[0] + GAP_LANE0 + i * LANE_PITCH for i in range(3)]   # gap below row 0
    lane1 = [key_y[1] + GAP_LANE0 + i * LANE_PITCH for i in range(3)]   # gap below row 1
    inner_diode_x = R.pad(dio(0, 4), "1")[0]
    lx = [inner_diode_x + 1.3 + i * CORRIDOR_STEP for i in range(3)]    # left corridor F.Cu, beside the inner diodes
    rx = [nn_right_x + 1.28 + i * CORRIDOR_STEP for i in range(3)]      # right corridor F.Cu: 119.6 ...

    def column(c, lane, turn_x, layer_pin):
        top = R.pad(sw(0, c), "1")
        R.via(f"/COL{c}", (top[0], lane))
        target = pin[COL_PAD[c]]
        R.path(f"/COL{c}", F, [(top[0], lane), (turn_x, lane), (turn_x, target[1]), target])

    # left half: cols 0-2 turn down from the gap below row 0 (col 0, highest pin, turns last),
    # cols 3-4 turn up from the gap below row 1
    column(0, lane0[0], lx[2], F)
    column(1, lane0[1], lx[1], F)
    column(2, lane0[2], lx[0], F)
    column(3, lane1[0], lx[0], F)
    column(4, lane1[1], lx[1], F)
    # right half: col 9 runs straight in at its pin's height, col 8 turns down, cols 5-7 turn up
    c9pin = pin[COL_PAD[9]]
    R.via("/COL9", (R.pad(sw(0, 9), "1")[0], c9pin[1]))
    R.path("/COL9", F, [(R.pad(sw(0, 9), "1")[0], c9pin[1]), c9pin])
    column(8, c9pin[1] + LANE_PITCH, rx[0], F)
    column(7, lane1[0], rx[2], F)
    column(6, lane1[1], rx[1], F)
    column(5, lane1[2], rx[0], F)

    # --- the middle cover pillars (Hole_M2 just in front of the nano): rows 2 and 3 pass them on
    # their outside, between the pillar and the inner diodes, then step in above them
    cx = (nn_left_x + nn_right_x) / 2
    holes = [R.pad(fp.GetReference(), "1") for fp in board.GetFootprints()
             if fp.GetFPID().GetLibItemName() == "Hole_M2"]
    mid_y = min(y for x, y in holes if abs(x - cx) < 12)
    ring_top = mid_y - 1.7
    step_y = {3: ring_top - 0.4, 2: ring_top - 0.4 - LANE_PITCH}
    pad_r = 0.8                                     # diode pads are 1.6 mm
    band = pad_r + 0.2 + SIGNAL_W / 2 + 0.05        # track centre to the inner diode's pad centre

    # --- left-half rows: B.Cu from the inner diode's cathode up to the nano's left pins.
    # Final ascenders, outer to inner: row 0, 1, 2, 3 (row 3 turns into the lowest pin).
    asc = {0: nn_left_x - 3.53, 1: nn_left_x - 2.88, 2: nn_left_x - 1.88, 3: nn_left_x - 1.23}
    for r in range(ROWS):
        k = R.pad(dio(r, 4), "1")
        target = pin[ROW_PAD[r]]
        if r < 2:
            pts = [k, (asc[r], k[1]), (asc[r], target[1]), target]
        else:
            bx = k[0] + band + (LANE_PITCH if r == 3 else 0)
            pts = [k, (bx, k[1]), (bx, step_y[r]), (asc[r], step_y[r]), (asc[r], target[1]), target]
        R.path(f"/ROW{r}", B, pts)

    # --- right-half rows: B.Cu up the right corridor, left under the nano between its pins
    rasc = [rx[0] + (3 - r) * CORRIDOR_STEP for r in range(ROWS)]   # ROW3 nearest the nano
    jog_x = nn_left_x + 1.32
    for r in range(ROWS):
        k = R.pad(dio(r, 5), "1")
        target = pin[ROW_PAD[r]]
        gap = target[1] + 1.27          # between this pin and the next one down
        tail = [(rasc[r], gap), (jog_x, gap), (jog_x, target[1]), target]
        if r < 2:
            pts = [k, (rasc[r], k[1])] + tail
        else:
            bx = k[0] - band - (LANE_PITCH if r == 3 else 0)
            pts = [k, (bx, k[1]), (bx, step_y[r]), (rasc[r], step_y[r])] + tail
        R.path(f"/ROW{r}", B, pts)

    # --- power. J1 sits on the centre line between the middle pillars: pin 2 (-) left, pin 1 (+)
    # right. GND comes down from B- on F.Cu; B+ runs from the nano's B+ down the right of the
    # column to the power switch on F.Cu; VBAT runs from J1 to the switch's COM on B.Cu.
    bplus = pin["26"]
    sw1 = R.pad("SW41", "1")
    bx = bplus[0] - 3.1
    by = sw1[1] - 3.0
    R.path("/B+", F, [bplus, (bx, bplus[1]), (bx, by), (sw1[0], by), sw1], POWER_W)
    gnd = pin["1"]
    j2 = R.pad("J1", "2")
    gx = nn_left_x + 1.92
    R.path("/GND", F, [gnd, (gx, gnd[1]), (gx, j2[1]), j2], POWER_W)
    j1 = R.pad("J1", "1")
    com = R.pad("SW41", "COM")
    R.path("/VBAT", B, [j1, (j1[0], com[1] - 1.5), com], POWER_W)


def main():
    board = pcbnew.LoadBoard(str(PCB))
    route(board)
    stabilize(board)
    pcbnew.SaveBoard(str(PCB), board)
    n = len(board.GetTracks())
    print(f"routed: {n} tracks and vias")


if __name__ == "__main__":
    main()
