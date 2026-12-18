"""Parametric enclosure for the SmartMeter v2.1 kit (WeMos D1 mini, build123d); derived from the v3.1.1 enclosure. Run: python enclosure.py  -> out/*.stl, *.step.

Two parts: base tray (PCB on 3 standoffs, located by pins; the lid presses it down, no screws)
and a lid that snaps over a rebate on the base. Board geometry comes from board.json (tools/extract_board.py).
Local frame: x right from the left board edge, y up from the bottom edge, z up from the underside of the base.
"""
import json, os
from shapely.geometry import Polygon as SPoly
from shapely.geometry.polygon import orient
from shapely.affinity import translate
from shapely.ops import unary_union
from build123d import *

B = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "board.json")))
W, H = B["width"], B["height"]

# ---- parameters (mm) ----
CL = 0.4          # clearance board <-> wall
USB_EXTRA = 0.0   # extra room at the USB-C end (measured: connector does not overhang the module)
T = 2.4           # wall (6 perimeters at 0.4)
FLOOR = 2.4
STAND_H, STAND_D = 4.0, 6.4
PCB_T = B["thickness"]
Z_PCB0 = FLOOR + STAND_H            # underside of the board
Z_PCB1 = Z_PCB0 + PCB_T             # top of the board
TALL = 20.0                          # tallest part (C1, measured) above the board
Z_IN = Z_PCB1 + TALL + 1.5           # inner ceiling
LID_T = 2.0
Z_SPLIT = 13.0                       # rebate shoulder
Z_BASE = 18.0                        # top of the inner part of the base wall
REB = 1.2                            # outer half of the wall that the lid skirt covers
GAP = 0.075
# Openings
JACK_H = 12.0
USB_Z = Z_PCB1 + 14.0                # centre of the USB-C receptacle (measured)
USB_W, USB_Hh = 14.0, 8.0          # micro-USB plug overmould (ASSUMPTION: up to ~13 x 8) incl. clearance
MODULE_UNDER = 11.0                  # LOLIN underside above the board (measured)
# RGB LED D3 (5 mm, upright on the board, centre from board.json); ASSUMPTION: top 9 mm above the board
LED_TOP, LED_SIZE = 9.0, 5.0
LED_PLAY, TUBE_WALL, TUBE_GAP = 0.6, 1.2, -2.0  # hole = LED + play; tube wall; tube end relative to LED top (negative: tube surrounds the LED)
PIN_D, PIN_UP = 3.0, 3.0           # locating pin in the 3.2 mm hole, height above the board
PILLAR_D = 5.6
PRELOAD = 0.3                        # pillars end this far INTO the board top: no play (lid floats on the snap window slack)
ENGR = 0.6                           # engraving depth of logo and texts
LOGO_Y, LOGO_SCALE, LOGO_BOLD = 28.0, 2.4, 0.25    # logo bottom edge (local y), centred in x;   # logo scale; LOGO_BOLD thickens every stroke by this much per side

x_min, x_max = -CL - USB_EXTRA, W + CL
y_min, y_max = -CL, H + CL
cw, cd = x_max - x_min, y_max - y_min
cx, cy = (x_min + x_max) / 2, (y_min + y_max) / 2
ow, od = cw + 2 * T, cd + 2 * T


def rbox(w, d, h, z0, x=cx, y=cy):
    return Pos(x, y, z0 + h / 2) * Box(w, d, h)


def led_xy():
    d = next(q for q in B["parts"] if q["ref"] == "D3")
    return ((d["x0"] + d["x1"]) / 2, (d["y0"] + d["y1"]) / 2)


def under_module(x, y):
    u = next(q for q in B["parts"] if q["ref"] == "U1")
    return u["x0"] - 0.5 <= x <= u["x1"] + 0.5 and u["y0"] - 0.5 <= y <= u["y1"] + 0.5


def base():
    p = rbox(ow, od, Z_BASE, 0) - rbox(cw, cd, Z_BASE, FLOOR)
    # rebate: remove the outer REB+GAP for z > Z_SPLIT
    ring = rbox(ow + 1, od + 1, Z_BASE - Z_SPLIT, Z_SPLIT) - rbox(ow - 2 * (REB + GAP), od - 2 * (REB + GAP),
                                                                    Z_BASE - Z_SPLIT, Z_SPLIT)
    p -= ring
    for hx, hy in B["holes"]:
        p += Pos(hx, hy, FLOOR + STAND_H / 2) * Cylinder(STAND_D / 2, STAND_H)
    for hx, hy in B["holes"]:   # locating pins through the board's M3 holes
        p += \
            Pos(hx, hy, (Z_PCB0 + Z_PCB1 + PIN_UP) / 2) * Cylinder(PIN_D / 2, PCB_T + PIN_UP)
    # snap bumps on the rebate face (long walls), 2 per side
    for sx in (W * 0.25, W * 0.75):
        for side in (-1, 1):
            yo = cy + side * (od / 2 - REB - GAP)
            p += Pos(sx, yo + side * 0.25, Z_SPLIT + 2.4) * Box(6, 0.5, 1.2)
    return p


def lid():
    z0, z1 = Z_SPLIT, Z_IN + LID_T
    p = rbox(ow, od, z1 - z0, z0) - rbox(cw, cd, Z_IN - z0, z0)
    # inside of skirt zone: remove inner part between skirt and cavity for z in [Z_SPLIT, Z_BASE]
    p -= rbox(ow - 2 * REB, od - 2 * REB, Z_BASE - z0, z0)
    # snap windows in the skirt
    for sx in (W * 0.25, W * 0.75):
        for side in (-1, 1):
            p -= Pos(sx, cy + side * (od / 2 - REB / 2), Z_SPLIT + 2.4) * Box(7, REB + 0.2, 2.0)
    # hold-down: pillars with a socket over the pins (H1, H2); H3 sits under the LOLIN: pin only
    for hx, hy in B["holes"]:
        if not under_module(hx, hy):
            p += Pos(hx, hy, (Z_PCB1 - PRELOAD + Z_IN) / 2) * Cylinder(PILLAR_D / 2, Z_IN - Z_PCB1 + PRELOAD)
            p -= Pos(hx, hy, Z_PCB1 - PRELOAD + (PIN_UP + PRELOAD + 0.4) / 2) * Cylinder(PIN_D / 2 + 0.2, PIN_UP + PRELOAD + 0.4)
    # LED light baffle: square tube from the ceiling down to LED_TOP + TUBE_GAP, hole through the lid top
    lx, ly = led_xy()
    hole = LED_SIZE + LED_PLAY
    zt = Z_PCB1 + LED_TOP + TUBE_GAP
    p += Pos(lx, ly, (zt + Z_IN) / 2 + 0.005) * Cylinder(hole / 2 + TUBE_WALL, Z_IN - zt + 0.01)
    p -= Pos(lx, ly, (zt + Z_IN + LID_T) / 2) * Cylinder(hole / 2, Z_IN + LID_T - zt + 0.01)
    # engraved branding (readable from above): MNEXT logo (from the PCB), project and group name
    lg = B["logo"]
    lx0 = min(x for poly in lg for x, _ in poly); ly0 = min(y for poly in lg for _, y in poly)
    shapes = unary_union([SPoly([((x - lx0) * LOGO_SCALE, (y - ly0) * LOGO_SCALE) for x, y in poly])
                          .buffer(LOGO_BOLD, join_style=2, mitre_limit=2.0) for poly in lg])
    sx0, sy0, sx1, sy1 = shapes.bounds
    shapes = translate(shapes, cx - (sx0 + sx1) / 2, LOGO_Y - sy0)   # centred on the lid
    for g in getattr(shapes, "geoms", [shapes]):
        g = orient(g, 1.0)   # counter-clockwise outline so the face normal points up and the extrusion goes up
        face = Polygon(*list(g.exterior.coords)[:-1], align=None)
        for hole in g.interiors:
            face -= Polygon(*list(hole.coords)[:-1], align=None)
        p -= Pos(0, 0, z1 - ENGR) * extrude(face, ENGR + 0.01)
    for txt, size, ty in (("P1-Smartmeter", 5.0, 11.0), ("Lectoraat Smart Energy", 4.2, 4.5)):   # centred, below the logo
        sk = Text(txt, size, font="DejaVu Sans", font_style=FontStyle.BOLD, align=(Align.MIN, Align.MIN))
        tx = cx - sk.bounding_box().size.X / 2 - sk.bounding_box().min.X
        p -= Pos(tx, ty, z1 - ENGR) * extrude(sk, ENGR + 0.01)
    return p


def openings():
    jx0, jx1 = -0.3, 29.3
    jack = Pos((jx0 + jx1) / 2, y_max + T / 2, (Z_PCB1 - 1.2 + Z_PCB1 + JACK_H - 0.5) / 2) * Box(
        jx1 - jx0, T + 2, JACK_H + 0.7)
    usb = Pos(x_min - T / 2, 13.67, USB_Z) * (Rot(0, 90, 0) * extrude(SlotOverall(USB_W, USB_Hh, rotation=90), T + 2, both=True))
    return jack, usb


def build():
    jack, usb = openings()
    b, l = base() - jack - usb, lid() - jack - usb
    return b, l


def keepouts():
    """Part envelopes in assembled position (for the interference check)."""
    out = []
    for q in B["parts"]:
        if q["ref"] == "D3":
            lx, ly = led_xy()
            out.append(("D3 led", Pos(lx, ly, Z_PCB1 + LED_TOP / 2) * Cylinder(LED_SIZE / 2, LED_TOP)))
            continue
        if q["ref"] == "U1":   # module: PCB slab and micro-USB shell only (other parts on top unknown, assumed low)
            mz1 = Z_PCB1 + MODULE_UNDER + 1.2
            for nm, (bx, by, bw, bd, bz0, bz1) in (
                    ("U1 pcb", ((q["x0"] + q["x1"]) / 2, (q["y0"] + q["y1"]) / 2, q["x1"] - q["x0"], q["y1"] - q["y0"],
                                Z_PCB1 + MODULE_UNDER, mz1)),
                    ("U1 usb", (q["x0"] + 4.5, 13.67, 9.0, 9.0, mz1, USB_Z + 1.7)),
                    ):
                out.append((nm, Pos(bx, by, (bz0 + bz1) / 2) * Box(bw, bd, bz1 - bz0)))
            continue
        z0 = 0.0
        out.append((q["ref"], Pos((q["x0"] + q["x1"]) / 2, (q["y0"] + q["y1"]) / 2, Z_PCB1 + (z0 + q["h"]) / 2) *
                    Box(q["x1"] - q["x0"], q["y1"] - q["y0"], q["h"] - z0)))
    return out


if __name__ == "__main__":
    os.makedirs("out", exist_ok=True)
    b, l = build()
    for name, s in (("base", b), ("lid", l)):
        export_stl(s, f"out/{name}.stl"); export_step(s, f"out/{name}.step")
        print(name, "bbox", [round(v, 1) for v in (s.bounding_box().size.X, s.bounding_box().size.Y, s.bounding_box().size.Z)],
              "volume cm3", round(s.volume / 1000, 1))
