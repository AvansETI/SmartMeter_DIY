#!/usr/bin/env python3
"""Export board geometry of the SmartMeter v2.1 KiCad file to board.json (plain text parser, no pcbnew needed).

Local frame: x right from the left board edge, y UP from the bottom edge (KiCad y points down), so the RJ12 edge is
at the top (y = board height). Part heights are assumptions (HEIGHT), logo polygons are kept from the existing board.json.
"""
import json, math, re, sys

PCB = sys.argv[1] if len(sys.argv) > 1 else "../Hardware/Version 2.1/SmartMeter.kicad_pcb"   # path of the v2.1 KiCad file
t = open(PCB).read()
X0, X1, Y0, Y1 = 97.536, 163.83, 29.464, 76.708   # Edge.Cuts outline (KiCad coordinates)
HEIGHT = {"J1": 12.0, "J2": 12.0, "Q1": 5.5, "Q2": 5.5, "D3": 9.0, "U1": 16.0, "J3": 9.0, "JP1": 9.0, "SW1": 6.0}
NUM = r"(-?[\d.]+)"
data = {"width": round(X1 - X0, 2), "height": round(Y1 - Y0, 2), "thickness": 1.6, "holes": [], "parts": [], "pads": []}
for blk in t.split("\n  (module ")[1:]:
    ref = re.search(r"fp_text reference (\S+)", blk)[1]
    ax, ay, rot = re.search(rf"\(at {NUM} {NUM}(?: {NUM})?\)", blk).groups()
    ax, ay, rot = float(ax), float(ay), math.radians(float(rot or 0))
    def tf(x, y):
        return (ax + x * math.cos(rot) + y * math.sin(rot), ay - x * math.sin(rot) + y * math.cos(rot))
    def loc(p):
        return round(p[0] - X0, 2), round(Y1 - p[1], 2)
    if ref.startswith("H"):
        data["holes"].append(list(loc((ax, ay)))); continue
    pts = []
    for m in re.finditer(rf"\(pad \S+ \S+ \S+ \(at {NUM} {NUM}(?: {NUM})?\)[^\n]*?\(size {NUM} {NUM}\)", blk):
        x, y, _, w, h = m.groups(); x, y, w, h = float(x), float(y), float(w), float(h)
        r = max(w, h) / 2
        pts += [tf(x - r, y - r), tf(x + r, y + r), tf(x - r, y + r), tf(x + r, y - r)]
        data["pads"].append(list(loc(tf(x, y))))
    for m in re.finditer(rf"\(fp_line \(start {NUM} {NUM}\) \(end {NUM} {NUM}\) \(layer F\.(?:SilkS|CrtYd|Fab)\)", blk):
        a, b, c, d = map(float, m.groups()); pts += [tf(a, b), tf(c, d)]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    data["parts"].append({"ref": ref, "x0": round(min(xs) - X0, 2), "x1": round(max(xs) - X0, 2),
                          "y0": round(Y1 - max(ys), 2), "y1": round(Y1 - min(ys), 2), "h": HEIGHT.get(ref, 3.5)})
data["logo"] = json.load(open("board.json"))["logo"]   # logo polygons: keep those of the current board.json
json.dump(data, open("board.json", "w"), indent=1)
print(data["width"], data["height"], "holes", data["holes"])
for p in data["parts"]: print(p["ref"], p["x0"], p["x1"], p["y0"], p["y1"], p["h"])
