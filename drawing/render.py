from .sheet import Sheet,scale_for
from .views import foundation
from .rebar import rebar
from .cad import init

def render(m,path,which,template=None):
    j=m['job'];s=scale_for(m)
    doc,ds=init(j,s,template)
    for name,col in [('FND-FROST',8),('FND-FH',8)]:
        if name not in doc.layers:doc.layers.new(name,dxfattribs={'color':col})
    eq=doc.dimstyles.duplicate_entry(ds,'Equipment-'+str(s))
    eq.dxf.dimtxt=1.55*s;eq.dxf.dimclrd=8;eq.dxf.dimclrt=8
    tables=[]
    for i,k in enumerate(which):
        p=Sheet(doc,ds,s,j,i,'01_基礎図' if k=='F' else '02_配筋図')
        (foundation if k=='F' else rebar)(p,m)
        tables.extend(p.tables)
    doc.layouts.set_active_layout('01_基礎図' if which[0]=='F' else '02_配筋図')
    if 'Layout1' in doc.layouts:doc.layouts.delete('Layout1')
    if 'SS-A3' in doc.layouts:doc.layouts.delete('SS-A3')
    doc.set_modelspace_vport(height=320*s,center=(210*s,148.5*s))
    doc.saveas(path)
    from pathlib import Path
    import json,hashlib
    path=Path(path)
    path.with_suffix('.tables.json').write_text(json.dumps(dict(dxf_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),tables=tables),ensure_ascii=False,indent=2),encoding='utf8')
    return s
