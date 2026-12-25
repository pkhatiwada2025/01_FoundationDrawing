"""Read-only inventory from DXF exported from a working DWG. No modifications."""
import argparse,json
from collections import Counter
from pathlib import Path
import ezdxf

def audit_style(path):
    d=ezdxf.readfile(path)
    return {
      "file":str(path),"insunits":d.units, "modelspace_entities":dict(Counter(e.dxftype() for e in d.modelspace())),
      "layers":[{"name":x.dxf.name,"color":x.dxf.color,"lineweight":x.dxf.lineweight,"linetype":x.dxf.linetype} for x in d.layers],
      "text_styles":[{"name":x.dxf.name,"font":x.dxf.font,"height":x.dxf.height,"width":x.dxf.width} for x in d.styles],
      "dimension_styles":[{k:x.dxf.get(k,None) for k in ("name","dimscale","dimtxt","dimasz","dimlfac","dimdec","dimzin","dimexo","dimexe","dimgap","dimtxsty")} for x in d.dimstyles],
      "used_dimension_styles":dict(Counter(x.dxf.dimstyle for x in d.modelspace().query("DIMENSION"))),
      "used_text_styles":dict(Counter(x.dxf.style for x in d.modelspace().query("TEXT MTEXT"))),
      "hatch_patterns":dict(Counter(x.dxf.pattern_name for x in d.modelspace().query("HATCH"))),
      "layouts":[x.name for x in d.layouts],
      "blocks":[b.name for b in d.blocks if not b.name.startswith("*")]
    }
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("dxf");p.add_argument("--output");a=p.parse_args()
    s=json.dumps(audit_style(Path(a.dxf)),ensure_ascii=False,indent=2)
    if a.output:Path(a.output).write_text(s,encoding="utf-8")
    else:print(s)
