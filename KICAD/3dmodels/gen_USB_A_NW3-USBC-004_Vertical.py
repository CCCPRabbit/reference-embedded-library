# FreeCAD (freecadcmd) script: NW3-USBC-004 (= HLW U223-022X) USB 2.0 Type-A receptacle,
# vertical 13.7 mm, kinked shell tabs.
# Usage: freecadcmd gen_USB_A_NW3-USBC-004_Vertical.py
# Matches footprint Connector_MODDSG:USB_A_NW3-USBC-004_Vertical
#   - model origin = footprint origin, Z=0 = PCB top, model Y = footprint -Y
#   - footprint: pins 1..4 at x -3.5/-1/1/3.5, y -1.2; shell tabs x +-6.65, y +1.2
# Dimensions from datasheet USBC-004.pdf (devicemart goods 1322113):
#   shell 14.6 x 7.2 (top lip), height 13.70, opening 12.5 x 5.12, tabs 0.64 thick,
#   kinked tab span 15.46, tab tips 2.6 below PCB (16.3 - 13.7), pin tips 4.1 below (17.8 - 13.7).
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import FreeCAD as App
import Part
from step_colors import export_colored, METAL, GOLD, BODY_BLACK

NAME = "USB_A_NW3-USBC-004_Vertical"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), NAME + ".step")
V = App.Vector

YC = -0.1725                 # shell centre, model Y (footprint Fab rects centred at +0.1725)
H = 13.70                    # shell height above PCB
LIP_W, LIP_T, LIP_H = 14.6, 7.2, 0.6   # rolled top lip
BODY_W, BODY_T = 14.2, 6.9   # shell body below the lip
OPEN_W, OPEN_T = 12.5, 5.12  # receptacle opening
FLOOR = 2.0                  # top of plastic floor inside the shell
# tongue sits on the signal-pin side of the opening (model +Y, datasheet top view),
# contacts on its face toward the shell-tab side, where the plug goes in
TONGUE_W, TONGUE_Y0, TONGUE_Y1, TONGUE_TOP = 11.0, 0.20, 1.77, 12.6
CONTACT_W, CONTACT_Y0 = 1.0, -0.54
PIN_XS = [-3.5, -1.0, 1.0, 3.5]
PIN_Y = 1.2                  # model Y of signal pins
PIN_W, PIN_T, PIN_BOT = 0.6, 0.3, -4.1
TAB_X, TAB_Y, TAB_W, TAB_TH, TAB_BOT = 6.65, -1.2, 1.6, 0.64, -2.6


def cbox(cx, cy, z0, w, t, h):
    return Part.makeBox(w, t, h, V(cx - w / 2, cy - t / 2, z0))


# ---- shell (metal): body + top lip, opening through, kinked tabs ----
shell = cbox(0, YC, 0, BODY_W, BODY_T, H - LIP_H).fuse(cbox(0, YC, H - LIP_H, LIP_W, LIP_T, LIP_H))
shell = shell.cut(cbox(0, YC, -1, OPEN_W, OPEN_T, H + 2))


def tab(sign):
    # centreline in XZ: from shell side, flare out to 15.46/2, back in to the PCB hole, down
    xs = BODY_W / 2 - TAB_TH / 2
    pts = [(xs, 2.2), (15.46 / 2 - TAB_TH / 2, 1.0), (TAB_X, -0.2), (TAB_X, TAB_BOT)]
    y0, r = TAB_Y - TAB_W / 2, TAB_TH / 2
    parts = []
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):        # one thick strip per segment
        dx, dz = x1 - x0, z1 - z0
        n = (dx * dx + dz * dz) ** 0.5
        ox, oz = -dz / n * r, dx / n * r
        quad = [(x0 + ox, z0 + oz), (x1 + ox, z1 + oz), (x1 - ox, z1 - oz), (x0 - ox, z0 - oz)]
        poly = Part.makePolygon([V(sign * x, y0, z) for x, z in quad + quad[:1]])
        parts.append(Part.Face(poly).extrude(V(0, TAB_W, 0)))
    for x, z in pts[1:-1]:                              # round the kinks
        parts.append(Part.makeCylinder(r, TAB_W, V(sign * x, y0, z), V(0, 1, 0)))
    return parts[0].fuse(parts[1:])


shell = shell.fuse(tab(1).Solids + tab(-1).Solids).removeSplitter()
shell = Part.Solid(shell.Shells[0]) if shell.ShapeType != "Solid" else shell

# ---- plastic insert: floor + tongue ----
plastic = cbox(0, YC, 0, OPEN_W, OPEN_T, FLOOR).fuse(
    cbox(0, (TONGUE_Y0 + TONGUE_Y1) / 2, FLOOR, TONGUE_W, TONGUE_Y1 - TONGUE_Y0, TONGUE_TOP - FLOOR))

# ---- contacts on the tongue face (gold) and pin tails (tin) ----
contacts, pins = [], []
for x in PIN_XS:
    contacts.append(cbox(x, (CONTACT_Y0 + TONGUE_Y0) / 2, FLOOR + 1.0, CONTACT_W,
                         TONGUE_Y0 - CONTACT_Y0, TONGUE_TOP - FLOOR - 2.0))
    pins.append(cbox(x, PIN_Y, PIN_BOT, PIN_W, PIN_T, FLOOR - 0.5 - PIN_BOT))
plastic = plastic.cut(Part.makeCompound(pins)).removeSplitter()
plastic = Part.Solid(plastic.Shells[0]) if plastic.ShapeType != "Solid" else plastic

solids = [shell, plastic] + contacts + pins
colors = [METAL, BODY_BLACK] + [GOLD] * len(contacts) + [METAL] * len(pins)
export_colored(solids, colors, OUT, NAME)
