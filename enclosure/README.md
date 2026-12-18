# Enclosure for SmartMeter v2.1

Two printed parts, no screws: a base tray (the board sits on three standoffs and is located by pins through its M3 holes)
and a lid that snaps over a rebate on the base. Outside size about 72 x 53 x 41 mm.

![Enclosure](enclosure.png)

## Files

| File | Contents |
|---|---|
| `base.stl`, `lid.stl` | Ready to print. |
| `base.step`, `lid.step` | Same parts for CAD. |
| `enclosure.py` | Parametric source ([build123d](https://github.com/gumyr/build123d)). |
| `fit_check.py` | Interference check against the part envelopes in `board.json`. |
| `board.json` | Board outline, holes and part envelopes from the v2.1 KiCad file (`tools/extract_board.py`). |
| `tools/render_preview.py` | Renders `enclosure.png` from the STL files. |

## Printing

PETG (PLA is brittle for the snap fit), 0.2 mm layers, no supports. Print the base floor-down and the lid upside down
(top on the bed). Stick the board down with double-sided tape on the flat back of the base if needed.

## Rebuild

```
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python enclosure.py && .venv/bin/python fit_check.py   # writes out/*.stl and out/*.step
.venv/bin/python tools/render_preview.py                          # writes enclosure.png
```

## Assumptions (not measured)

- RGB LED D3 stands 9 mm above the board; the lid has a round 5.6 mm hole with a light baffle above it.
- The WeMos module sits 11 mm above the board; the micro-USB opening is 14 x 8 mm.
- The reset button and SW1 are not reachable.
