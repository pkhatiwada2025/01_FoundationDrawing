"""Windows only. Open an isolated copy of an audited export in running AutoCAD."""
from pathlib import Path
import argparse, shutil, tempfile, os
import ezdxf

def replace_tables(doc,source):
    """Optional native tables only on a fresh, hash-matched scratch drawing."""
    import json,hashlib,pythoncom
    from win32com.client import VARIANT
    data=json.loads(source.with_suffix('.tables.json').read_text(encoding='utf8'))
    if data['dxf_sha256']!=hashlib.sha256(source.read_bytes()).hexdigest():
        raise ValueError('Table manifest does not match the original DXF')
    d=ezdxf.readfile(source)
    for t in data['tables']:
        name=t.get('layout','Model')
        layout=d.modelspace() if name=='Model' else d.layouts.get(name)
        owns={e.dxf.handle for e in layout}
        if not set(t['handles'])<=owns:raise ValueError('Table entity ownership mismatch')
        target=doc.ModelSpace if name=='Model' else doc.Layouts.Item(name).Block
        originals=[doc.HandleToObject(h) for h in t['handles']]
        if any(e.ObjectName not in ('AcDbLine','AcDbText') or e.Layer not in ('FND-EQUIP','FND-FRAME') for e in originals):
            raise ValueError('Unexpected source entities. Abort native table replacement.')
        point=VARIANT(pythoncom.VT_ARRAY|pythoncom.VT_R8,(*t['at'],0.0))
        rows=t['rows']
        table=target.AddTable(point,len(rows),len(t['widths']),t['height'],max(t['widths']))
        table.Layer=originals[0].Layer
        table.TitleSuppressed=True
        table.HeaderSuppressed=True
        table.Rows=len(rows)
        table.HorzCellMargin=t['height']*.07
        table.VertCellMargin=t['height']*.07
        for i,w in enumerate(t['widths']):table.SetColumnWidth(i,w)
        for r,row in enumerate(rows):
            for c,v in enumerate(row):
                table.SetCellTextStyle(r,c,'FND-JP')
                table.SetCellTextHeight(r,c,t['height']*.32)
                table.SetCellAlignment(r,c,5)
                table.SetText(r,c,str(v))
            table.SetRowHeight(r,t['height'])
        table.Update()
        for e in originals:e.Delete()

def convert(source,dest,tables=False):
    source,dest=map(lambda x:Path(x).resolve(),(source,dest))
    if os.name!='nt':raise RuntimeError('Requires Windows and running desktop AutoCAD')
    if source.suffix.lower()!='.dxf' or dest.suffix.lower() not in ('.dwg','.dwt'):raise ValueError('DXF -> new DWG or DWT')
    if dest.exists():raise FileExistsError(dest)
    d=ezdxf.readfile(source)
    audit=d.audit()
    if d.units!=4 or audit.errors or audit.fixes:raise ValueError('Input must be clean mm DXF')
    if dest.suffix.lower()=='.dwt' and len(d.modelspace()):raise ValueError('Use blank seed for DWT')
    import win32com.client as com
    app=com.GetActiveObject('AutoCAD.Application')
    if not app.GetAcadState().IsQuiescent:raise RuntimeError('Finish current AutoCAD command first')
    dest.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as work:
        tmp=Path(work)/'source.dxf'
        shutil.copyfile(source,tmp)
        new=Path(work)/dest.name
        doc=app.Documents.Open(str(tmp))
        if Path(doc.FullName).resolve()!=tmp:raise RuntimeError('Unexpected document, stopped')
        try:
            if doc.GetVariable('INSUNITS')!=4:raise ValueError('AutoCAD units mismatch')
            if tables:replace_tables(doc,source)
            doc.Regen(1)
            doc.SaveAs(str(new),66 if dest.suffix.lower()=='.dwt' else 64)
            if not new.is_file() or new.stat().st_size<1024:raise RuntimeError('Missing CAD output')
        finally:doc.Close(False)
        new.rename(dest)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source');p.add_argument('dest')
    p.add_argument('--native-tables',action='store_true')
    a=p.parse_args();convert(a.source,a.dest,a.native_tables)
