"""Read legacy geometry Excel unchanged; JSON extension contains new detailed inputs."""
import json
from pathlib import Path
from openpyxl import load_workbook

def load_job(path,extension=None):
    path=Path(path)
    if path.suffix.lower()==".json":
        if extension:raise ValueError("Extension is only for Excel")
        return json.loads(path.read_text(encoding="utf-8-sig"))
    if path.suffix.lower()==".xlsx" and extension is None:
        w=load_workbook(path,read_only=True)
        try:new="01_PROJECT" in w.sheetnames
        finally:w.close()
        return read_beta02(path) if new else read_v4(path)
    if path.suffix.lower()!=".xlsx" or extension is None:raise ValueError("For Excel supply --extension JOB_EXTENSION_JSON")
    j=json.loads(Path(extension).read_text(encoding="utf-8-sig"))
    w=load_workbook(path,data_only=True,read_only=True)
    try:
        a={r[0]:r[1] for r in list(w["FOUNDATION_GEOMETRY"].values)[1:] if r[0] is not None}
        vals=a.get("Geta_Positions_CSV")
        offsets=[] if vals is None or str(vals).strip().lower() in ["","none","nan"] else [float(x.strip()) for x in str(vals).split(",")]
        j["geometry"]={"type":"geta" if offsets else "flat","length_mm":a["L_base"],"width_mm":a["B_base"],"base_thickness_mm":a["T_base"],"geta":[{"offset_y_mm":v,"width_mm":a["B_geta"],"height_mm":a["H_geta"]} for v in offsets],"stone_mm":a["Stone_Thickness"],"blinding_mm":a["Levelling_Thickness"],"base_top_above_gl_mm":a["Ground_Level"],"freezing_depth_mm":a["Freezing_Depth"]}
        legacy_style(w,j)
        # Legacy rebar is deliberately not converted into a cage: ambiguous cover/pitch/shape.
        j["legacy_input_notice"]="Geometry values read from legacy Excel. New extension is authoritative for reinforcement, equipment and CAD style; old REBAR is not imported. Optional legacy_scale imports selected presentation fields."
    finally:w.close()
    return j

def read_v4(path):
    """Read typed input rows. Keys are paths; numeric path components index lists."""
    wb=load_workbook(path,read_only=True,data_only=False)
    root={};seen=set()
    try:
        if "Project" not in wb.sheetnames:raise ValueError("Legacy XLSX requires --extension")
        for name in ("Project","Groups","Equipment","Bars","CAD"):
            for row in wb[name].iter_rows(min_row=6,min_col=2,max_col=3):
                key,val=[c.value for c in row]
                if key is None and val is None:continue
                if val is None and isinstance(key,str) and " " in key:continue
                if not key or key in seen or val is None or row[1].data_type in ('f','e'):raise ValueError(f'{name}: blank, formula, error or duplicate at {key}')
                seen.add(key)
                obj=root
                parts=key.split('.')
                for i,k in enumerate(parts):
                    if isinstance(obj,list):
                        k=int(k)
                        if k<0 or k>5000:raise ValueError('Invalid index')
                        while len(obj)<=k:obj.append(None)
                    if i==len(parts)-1:obj[k]=val
                    else:
                        if isinstance(obj,list) and obj[k] is None or isinstance(obj,dict) and k not in obj:
                            obj[k]=[] if parts[i+1].isdigit() else {}
                        obj=obj[k]
        return root
    finally:wb.close()

def legacy_style(wb,job):
    """Opt-in legacy settings. Old dimensions are model mm at a user-declared scale."""
    cad=job.setdefault('cad',{})
    nominal=cad.get('legacy_scale')
    if not nominal:return
    settings={k:v for k,v,*_ in list(wb['DIMENSIONS'].values)[1:]}
    for k,v in [('TextHeight','dim_text'),('ArrowSize','arrow'),('DimOffset','offset')]:
        cad.setdefault(v,settings[k]/nominal)
    roles={'BASE':'CONC','STONE':'STONE','LEVELLING':'BLIND','DIM':'DIM','TEXT':'TEXT',
           'HATCH':'HATCH','GROUND_LEVEL':'GL','FREEZING_DEPTH':'FROST'}
    for key,name,color,*_ in list(wb['LAYERS'].values)[1:]:
        if key in roles:cad.setdefault('layers',{}).setdefault('FND-'+roles[key],[int(color),18])
    text={k:v for k,v,*_ in list(wb['TEXT'].values)[1:]}
    for key,label in [('PLAN_VIEW_NOTE','平面図'),('GL_NOTE','GL'),('FRONT_VIEW_NOTE','正面図'),('SIDE_VIEW_NOTE','A-A 側面図'),('STONE_NOTE','基礎砕石'),('LEVELLING_NOTE','均しコンクリート')]:
        if text.get(key):cad.setdefault('text',{}).setdefault(label,text[key])
    for k,pat,size,*_ in list(wb['HATCHES'].values)[1:]:
        if k in ('STONE','LEVELLING'):
            name='stone' if k=='STONE' else 'blinding'
            cad.setdefault('hatches',{}).setdefault(name,pat)
            cad['hatches'].setdefault(name+'_scale',size)

def read_beta02(path):
    """B02 column-per-record workbook. Row 5 headers, keys B6+, data D6+.
    Formula cells deliberately rejected: Python is the single calculation engine.
    """
    w=load_workbook(path,read_only=True,data_only=False)
    def put(root,key,v):
        if isinstance(v,str) and v.startswith('json:'):v=json.loads(v[5:])
        obj=root
        keys=key.split('.')
        for i,k in enumerate(keys):
            if isinstance(obj,list):
                k=int(k)
                if not 0<=k<=5000:raise ValueError('Invalid Excel path index')
                while len(obj)<=k:obj.append(None)
            if i==len(keys)-1:
                if isinstance(obj,list) and obj[k] is not None or isinstance(obj,dict) and k in obj:raise ValueError('Duplicate path '+key)
                obj[k]=v
            else:
                child=[] if keys[i+1].isdigit() else {}
                if isinstance(obj,list):
                    if obj[k] is None:obj[k]=child
                else:obj.setdefault(k,child)
                obj=obj[k]
    def read(name,multi=False):
        sh=w[name];records={}
        keys=set()
        for row in sh.iter_rows(min_row=6,min_col=2):
            key=row[0].value
            cells=row[2:]
            if not key:
                if any(c.value is not None for c in cells):raise ValueError(name+': input without field key')
                continue
            if not isinstance(key,str) or key in keys:raise ValueError(name+': invalid/duplicate field key '+str(key))
            keys.add(key)
            for i,c in enumerate(cells):
                if c.value is None:continue
                if c.data_type in ('f','e'):raise ValueError(name+': formulas/errors not accepted')
                if not multi and i:raise ValueError(name+': multiple records not accepted')
                put(records.setdefault(i,{}),key,c.value)
        if multi:return [v for _,v in sorted(records.items())]
        return records.get(0,{})
    try:
        j=read('01_PROJECT');j['geometry']=read('02_FOUNDATION')
        j['equipment']=read('03_EQUIPMENT',True)
        groups=read('04_GETA',True)
        if groups:j['geometry']['groups']=groups
        j['reinforcement']=read('05_REBAR',True)
        j['detailing']=read('06_RULES');j['cad']=read('07_CAD')
        for k,v in read('08_OUTPUT').items():
            if k in j:raise ValueError('Duplicate output key '+k)
            j[k]=v
        return j
    finally:w.close()
