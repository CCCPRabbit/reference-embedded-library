# FreeCAD (freecadcmd) script: Yeonho YW396-02V wafer (2 pin, 3.96 mm, vertical) 3D model
# Usage: freecadcmd gen_Yeonho_YW396-02V.py
# Matches footprint Connector_MODDSG:Yeonho_YW396-02V_1x02_P3.96mm_Vertical
#   - model origin = footprint origin (midpoint between pins), Z=0 = PCB top
#   - KiCad model Y = footprint -Y, so the lock (footprint -Y side) is at model +Y
# Dimensions: catalog http://www.yeonho.com/app/product/ca/YH396-NNV.pdf
#   pitch 3.96, post 1.14 sq, base height 3.2 (given);
#   base depth, pin heights and lock profile scaled from the vertical wafer section view.
import os, re
import FreeCAD as App
import Part

NAME = "Yeonho_YW396-02V_1x02_P3.96mm_Vertical"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), NAME + ".step")
V = App.Vector

N, P = 2, 3.96
BODY_W = 7.86                 # X width (footprint Fab -3.93..3.93)
Y_FRONT, Y_REAR = -4.8, 2.0   # model Y of base front / rear (footprint +4.8 / -2.0)
BASE_H = 3.2
# lock wall profile at the rear, in (model Y, Z); width LOCK_W centred in X
LOCK_W = 5.26
LOCK = [(Y_REAR, 0.0), (3.3, 0.0), (3.3, 7.3), (3.8, 7.3), (3.65, 9.4),
        (2.25, 9.5), (Y_REAR, 8.4)]
PIN_S = 1.14                  # square post
PIN_TOP, PIN_BOT = 11.2, -3.6
TIP = 0.5                     # chamfered tip length
TIP_S = 0.6                   # tip end size

xs = [(i - (N - 1) / 2) * P for i in range(N)]

# ---- body: base block + rear lock wall ----
base = Part.makeBox(BODY_W, Y_REAR - Y_FRONT, BASE_H, V(-BODY_W / 2, Y_FRONT, 0))
prof = Part.Face(Part.makePolygon([V(-LOCK_W / 2, y, z) for y, z in LOCK + [LOCK[0]]]))
lock = prof.extrude(V(LOCK_W, 0, 0))
body = base.fuse(lock).removeSplitter()


def square_wire(cx, cy, z, s):
    h = s / 2
    return Part.makePolygon([V(cx - h, cy - h, z), V(cx + h, cy - h, z),
                             V(cx + h, cy + h, z), V(cx - h, cy + h, z), V(cx - h, cy - h, z)])


def pin(cx):
    shaft = Part.makeBox(PIN_S, PIN_S, (PIN_TOP - TIP) - (PIN_BOT + TIP),
                         V(cx - PIN_S / 2, -PIN_S / 2, PIN_BOT + TIP))
    top = Part.makeLoft([square_wire(cx, 0, PIN_TOP - TIP, PIN_S),
                         square_wire(cx, 0, PIN_TOP, TIP_S)], True, True)
    bot = Part.makeLoft([square_wire(cx, 0, PIN_BOT + TIP, PIN_S),
                         square_wire(cx, 0, PIN_BOT, TIP_S)], True, True)
    s = shaft.fuse([top, bot]).removeSplitter()
    return Part.Solid(s.Shells[0])


pins = [pin(x) for x in xs]
body = body.cut(Part.makeCompound(pins)).removeSplitter()
body = Part.Solid(body.Shells[0]) if body.ShapeType != "Solid" else body

solids = [body] + pins
for s in solids:
    assert s.isValid(), "invalid solid"
Part.makeCompound(solids).exportStep(OUT)

# ---- post-process: colours (STYLED_ITEM per MANIFOLD_SOLID_BREP, compound order) + product name ----
BODY = (0.95, 0.94, 0.88)   # natural nylon
PIN = (0.824, 0.820, 0.781) # tin plated
colors = [BODY] + [PIN] * len(pins)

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
txt = re.sub(r"PRODUCT\('[^']*',\s*'[^']*'", f"PRODUCT('{NAME}','{NAME}'", txt, count=1)
open(OUT, "w", encoding="utf-8").write(txt)
print("written", OUT, "solids:", len(solids))
