"""Generate paper-space layouts and full-scale disjoint model-space view regions."""
from .sheet import Sheet,scale_for
from .views import foundation
from .rebar import rebar
from .cad import init
from .details import add_detail_layouts

def render(m,path,which,template=None):
    j=m['job'];s=scale_for(m)
    doc,ds=init(j,s,template)
    for name,col in [('FND-FROST',8),('FND-FH',8)]:
        if name not in doc.layers:doc.layers.new(name,dxfattribs={'color':col})
    eq=doc.dimstyles.duplicate_entry(ds,'Equipment-'+str(s))
    eq.dxf.dimtxt=1.55*s;eq.dxf.dimclrd=8;eq.dxf.dimclrt=8
    tables=[];pages=[];origin=0
    for i,k in enumerate(c for c in which if c in 'FR'):
        p=Sheet(doc,ds,s,j,i,'01_基礎図' if k=='F' else '02_配筋図',origin=origin)
        (foundation if k=='F' else rebar)(p,m)
        tables.extend(p.tables);pages.append(dict(name=p.name,scale=s,origin=origin));origin+=460*s
    if ('R' in which or 'D' in which) and m['bars']:
        pages.extend(add_detail_layouts(doc,m,origin,len(pages)))
    doc.layouts.set_active_layout(pages[0]['name'])
    if 'Layout1' in doc.layouts:doc.layouts.delete('Layout1')
    if 'SS-A3' in doc.layouts:doc.layouts.delete('SS-A3')
    # Active model view defaults to first region. Other regions via layouts/zoom extents.
    doc.set_modelspace_vport(height=320*pages[0]['scale'],center=(210*pages[0]['scale'],148.5*pages[0]['scale']))
    doc.saveas(path)
    from pathlib import Path
    import json,hashlib
    path=Path(path)
    path.with_suffix('.tables.json').write_text(json.dumps(dict(schema_version=2,dxf_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),tables=tables,layouts=pages),ensure_ascii=False,indent=2),encoding='utf8')
    return s
