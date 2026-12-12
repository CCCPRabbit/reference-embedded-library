# FreeCAD (freecadcmd) script: QFN-24-1EP_4x4mm_P0.5mm_EP2.5x2.5mm 3D model
# Usage: freecadcmd gen_QFN-24-1EP_4x4mm.py
# Model origin = footprint origin (package centre), Z=0 = PCB surface.
# KiCad model Y axis is footprint -Y, so pin 1 (footprint -1.95,-1.25) is at model (-x, +y).
import os, re
import FreeCAD as App
import Part

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "QFN-24-1EP_4x4mm_P0.5mm_EP2.5x2.5mm.step")

D = E = 4.0      # body size
A = 0.90         # total height
A1 = 0.02        # standoff (body bottom)
c = 0.20         # lead / EP frame thickness
b = 0.25         # lead width
L = 0.40         # lead length
e = 0.50         # pitch
EP = 2.5         # exposed pad
EP_CH = 0.30     # pin-1 chamfer on exposed pad
NPS = 6          # pins per side
DOT_D, DOT_DEPTH = 0.50, 0.05
V = App.Vector


def box(x0, y0, z0, dx, dy, dz):
    return Part.makeBox(dx, dy, dz, V(x0, y0, z0))


# ---- leads (pin 1 top-left, counter-clockwise looking from top) ----
leads = []
off = [(i - (NPS - 1) / 2) * e for i in range(NPS)]
for p in off:                                   # left side, pins 1..6 (model +y -> -y)
    leads.append(box(-D / 2, -p - b / 2, 0, L, b, c))
for p in off:                                   # bottom side, pins 7..12
    leads.append(box(p - b / 2, -E / 2, 0, b, L, c))
for p in off:                                   # right side, pins 13..18
    leads.append(box(D / 2 - L, p - b / 2, 0, L, b, c))
for p in off:                                   # top side, pins 19..24
    leads.append(box(-p - b / 2, E / 2 - L, 0, b, L, c))

# ---- exposed pad with pin-1 corner chamfer (top-left in model coords) ----
h = EP / 2
pts = [V(-h, -h, 0), V(h, -h, 0), V(h, h, 0), V(-h + EP_CH, h, 0),
       V(-h, h - EP_CH, 0), V(-h, -h, 0)]
ep = Part.Face(Part.makePolygon(pts)).extrude(V(0, 0, c))

# ---- body: epoxy block minus leads / EP / pin-1 dimple ----
body = box(-D / 2, -E / 2, A1, D, E, A - A1)
dot_xy = V(-D / 2 + 0.6, E / 2 - 0.6, 0)
dimple = Part.makeCylinder(DOT_D / 2, DOT_DEPTH + 0.1, dot_xy + V(0, 0, A - DOT_DEPTH))
body = body.cut(Part.makeCompound(leads + [ep, dimple])).removeSplitter()
body = Part.Solid(body.Shells[0]) if body.ShapeType != "Solid" else body

# pin-1 marker: light disc sitting in the dimple (separately coloured)
dot = Part.makeCylinder(DOT_D / 2, DOT_DEPTH - 0.01, dot_xy + V(0, 0, A - DOT_DEPTH))

solids = [body] + leads + [ep, dot]
for s in solids:
    assert s.isValid(), "invalid solid"

Part.makeCompound(solids).exportStep(OUT)

# ---- post-process: add colours (STYLED_ITEM per MANIFOLD_SOLID_BREP, in compound order) ----
BODY = (0.148, 0.145, 0.145)
PIN = (0.824, 0.820, 0.781)
MARK = (0.850, 0.850, 0.850)
colors = [BODY] + [PIN] * (len(leads) + 1) + [MARK]

txt = open(OUT, encoding="utf-8").read()
breps = re.findall(r"#(\d+)\s*=\s*MANIFOLD_SOLID_BREP", txt)
assert len(breps) == len(solids), (len(breps), len(solids))
ctx = re.search(r"SHAPE_REPRESENTATION\('.*?',\(.*?\),#(\d+)\)", txt, re.S).group(1)
nid = max(int(n) for n in re.findall(r"#(\d+)\s*=", txt)) + 1
lines, styled = [], []
for bid, rgb in zip(breps, colors):
    col, fill, fsty, sty, use, ssu, psa, si = range(nid, nid + 8)
    nid += 8
    lines += [
        f"#{col} = COLOUR_RGB('',{rgb[0]},{rgb[1]},{rgb[2]});",
        f"#{fill} = FILL_AREA_STYLE_COLOUR('',#{col});",
        f"#{fsty} = FILL_AREA_STYLE('',(#{fill}));",
        f"#{sty} = SURFACE_STYLE_FILL_AREA(#{fsty});",
        f"#{use} = SURFACE_SIDE_STYLE('',(#{sty}));",
        f"#{ssu} = SURFACE_STYLE_USAGE(.BOTH.,#{use});",
        f"#{psa} = PRESENTATION_STYLE_ASSIGNMENT((#{ssu}));",
        f"#{si} = STYLED_ITEM('color',(#{psa}),#{bid});",
    ]
    styled.append(f"#{si}")
lines.append(f"#{nid} = MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION("
             f"'',({','.join(styled)}),#{ctx});")
txt = txt.replace("ENDSEC;\nEND-ISO-10303-21;", "\n".join(lines) + "\nENDSEC;\nEND-ISO-10303-21;")
name = "QFN-24-1EP_4x4mm_P0.5mm_EP2.5x2.5mm"
txt = re.sub(r"PRODUCT\('[^']*',\s*'[^']*'", f"PRODUCT('{name}','{name}'", txt, count=1)
open(OUT, "w", encoding="utf-8").write(txt)
print("written", OUT, "solids:", len(solids))
