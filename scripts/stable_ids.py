"""Give every item on a board a UUID derived from what it is, so regenerating the board writes the
same file when nothing changed, and a change only touches the items that changed.

pcbnew gives new items random UUIDs, and KiCad orders a footprint's children by UUID when saving,
so without this every rebuild rewrites the whole board file. Used by scripts/pcb.py and
scripts/route.py (KiCad's Python) right before saving.
"""
import uuid

import pcbnew

NS = uuid.UUID("6f1d5c2e-1d2a-4c4e-9a59-6465636b6572")   # same namespace as scripts/schematic.py


def _xy(v):
    return f"{v.x},{v.y}"


def _shape(g):
    """What a graphic item is: its kind, layer and geometry (or text)."""
    key = f"{g.GetClass()}/{g.GetLayerName()}"
    if hasattr(g, "GetText"):
        return f"{key}/{g.GetText()}/{_xy(g.GetPosition())}"
    return f"{key}/{g.GetShape()}/{_xy(g.GetStart())}/{_xy(g.GetEnd())}"


def stabilize(board):
    seen = set()

    def assign(item, key):
        n, k = 0, key
        while k in seen:            # identical items (e.g. two equal segments) get a counter
            n += 1
            k = f"{key}#{n}"
        seen.add(k)
        u = str(uuid.uuid5(NS, "pcb/" + k))
        if item.m_Uuid.AsString() != u:     # a loaded board already has its stable ids
            item.SetUuid(pcbnew.KIID(u))

    for fp in board.GetFootprints():
        ref = fp.GetReference()
        assign(fp, f"fp/{ref}")
        for field in fp.GetFields():
            assign(field, f"fp/{ref}/field/{field.GetName()}")
        for pad in fp.Pads():
            assign(pad, f"fp/{ref}/pad/{pad.GetNumber()}/{_xy(pad.GetPosition())}")
        for g in fp.GraphicalItems():
            assign(g, f"fp/{ref}/gfx/{_shape(g)}")
    for d in board.GetDrawings():
        assign(d, f"drawing/{_shape(d)}")
    for t in board.GetTracks():
        net = t.GetNetname()
        if isinstance(t, pcbnew.PCB_VIA):
            assign(t, f"via/{net}/{_xy(t.GetPosition())}")
        else:
            assign(t, f"track/{net}/{t.GetLayerName()}/{_xy(t.GetStart())}/{_xy(t.GetEnd())}")
