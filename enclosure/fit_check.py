"""Fit check: shell vs. part envelopes from board.json, base vs. lid. Exit 1 on interference."""
import sys
from build123d import *
import enclosure as e

b, l = e.build()
bad = 0
for ref, k in e.keepouts():
    for name, s in (("base", b), ("lid", l)):
        v = (s & k).volume
        if v > 0.5:
            print(f"INTERFERENCE {ref} x {name}: {v:.1f} mm3"); bad += 1
u1 = next(q for q in e.B["parts"] if q["ref"] == "U1")
plen = 10 + (u1["x0"] - e.x_min)      # plug overmould from outside the wall up to the connector face
plug = Pos(e.x_min - 10 + plen / 2, 13.67, e.USB_Z) * (Rot(0, 90, 0) * extrude(SlotOverall(13.0, 7.5, rotation=90), plen / 2, both=True))
if (b & plug).volume > 0.5 or (l & plug).volume > 0.5:
    print("USB plug does not fit the window"); bad += 1
board = Pos(e.W / 2, e.H / 2, (e.Z_PCB0 + e.Z_PCB1) / 2) * Box(e.W, e.H, e.PCB_T)
ov = (l & board).bounding_box().size.Z if (l & board).volume > 0.01 else 0.0
print("lid pillars press into the board by", round(ov, 2), "mm")
if ov > e.PRELOAD + 0.05: print("pillar preload too large"); bad += 1
if (b & board).volume > 0.5 and (b & board).bounding_box().size.Z > e.PCB_T + 0.01: print("base touches board outside the pins"); bad += 1
if (b & l).volume > 0.5: print("base and lid overlap", (b & l).volume); bad += 1
print("OK" if not bad else f"{bad} problem(s)"); sys.exit(1 if bad else 0)
