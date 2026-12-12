# Shared helper for the gen_*.py FreeCAD scripts:
# export a list of solids to STEP, then add per-solid colours (STYLED_ITEM per
# MANIFOLD_SOLID_BREP, in list order) and set the product name. KiCad reads these colours.
import re
import Part

BODY_BLACK = (0.148, 0.145, 0.145)
METAL = (0.824, 0.820, 0.781)
GOLD = (0.859, 0.738, 0.496)
NYLON = (0.95, 0.94, 0.88)


def export_colored(solids, colors, path, name):
    assert len(solids) == len(colors)
    for s in solids:
        assert s.isValid(), "invalid solid"
    Part.makeCompound(solids).exportStep(path)

    txt = open(path, encoding="utf-8").read()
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
    txt = re.sub(r"PRODUCT\('[^']*',\s*'[^']*'", f"PRODUCT('{name}','{name}'", txt, count=1)
    open(path, "w", encoding="utf-8").write(txt)
    print("written", path, "solids:", len(solids))
