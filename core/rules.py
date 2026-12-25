"""Versioned trial rules. Checks never constitute approval or select design steel."""
import json, math, hashlib
from pathlib import Path
from .model import num
ROOT=Path(__file__).resolve().parents[1]
ROLES={'structural','assembly','support','side','shear','local','unclassified'}

def load_profile(job):
    cfg=job.get('detailing',{})
    name=cfg.get('profile_file','rebar_rules_v0.1.json')
    if Path(name).name!=name:raise ValueError('Rule profile must be a filename in standards/')
    p=ROOT/'standards'/name
    data=p.read_bytes();r=json.loads(data)
    if not all(r.get(k) for k in ('id','revision','status','source')):raise ValueError('Missing rule profile identity/source')
    if cfg.get('profile_id') and cfg['profile_id']!=r['id']:raise ValueError('Rule profile ID mismatch')
    return r,hashlib.sha256(data).hexdigest()

def prepare_family(f,profile):
    if f.get('enabled',True) is not True:
        if f.get('enabled') is not False:raise ValueError('enabled must be Boolean')
        return None
    f=dict(f)
    role=f.get('role','unclassified')
    if role not in ROLES:raise ValueError('Unknown bar role '+str(role))
    f['role']=role
    d=num(f['diameter_mm'],'diameter',strict=True)
    material=profile.get('materials',{}).get(f'D{d:g}',{})
    if 'unit_mass_kg_m' not in f:
        if not material:raise ValueError('No reference mass; enter unit_mass_kg_m')
        f['unit_mass_kg_m']=material['unit_mass_kg_m']
    f['envelope_diameter_mm']=num(f.get('envelope_diameter_mm',d),'steel envelope',lo=d)
    if 'inside_bend_diameter_mm' in f:
        r=(num(f['inside_bend_diameter_mm'],'inside bend diameter',strict=True)+d)/2
        if 'bend_centerline_radius_mm' in f and abs(float(f['bend_centerline_radius_mm'])-r)>1e-7:raise ValueError('Conflicting inside diameter and centreline radius')
        f['bend_centerline_radius_mm']=r
    return f

def trial_checks(m,profile):
    """Record per-family rule comparisons. Missing required values never PASS."""
    out=[];cfg=m['job'].get('detailing',{})
    def add(item,status,mark=None,**kw):out.append(dict(check=item,status=status,mark=mark,**kw))
    for a in m['schedule']:
        f=next(f for f in m['job']['reinforcement'] if f['mark']==a['mark'])
        d=a['diameter_mm'];mark=a['mark'];r=a['centerline_radius_mm']
        b=next(b for b in m['bars'] if b.mark==mark)
        mat=profile.get('materials',{}).get(f'D{d:g}')
        add('material_mass','PASS_TRIAL' if mat and abs(mat['unit_mass_kg_m']-a['unit_mass_kg_m'])<1e-7 else 'NOT_CHECKED',mark,source=profile['source'],entered=a['unit_mass_kg_m'],reference=mat and mat['unit_mass_kg_m'])
        add('role','NOT_CHECKED' if f['role']=='unclassified' else 'PASS_INPUT',mark,role=f['role'])
        from core.quantities import bends
        lengths,arcs=bends(b)
        if arcs:
            row=next((z for z in profile['bends'] if a['grade'] in z['grades'] and z['min_d']<=d<=z['max_d']),None)
            inside=2*r-d
            add('inside_diameter','NOT_CHECKED' if row is None else ('PASS_TRIAL' if inside+1e-6>=d*row['inside_multiplier'] else 'FAIL'),mark,actual_mm=inside,minimum_mm=d*row['inside_multiplier'] if row else None,source=row and row['source'])
        else:add('inside_diameter','NOT_APPLICABLE',mark)
        # Only explicitly designated ordinary end hooks are assessed. No inferred hook class.
        for end,i in [('start',0),('end',-1)]:
            spec=f.get('ends',{}).get(end,{})
            if spec.get('hook_type')=='ordinary':
                segs=b.segments if end=='start' else list(reversed(b.segments))
                ang=segs[1].get('angle_deg') if len(segs)>=2 and segs[0]['kind']=='straight' and segs[1]['kind']=='arc' else None
                fac=next((v for k,v in profile['ordinary_hook_extension_multiplier'].items() if ang is not None and abs(float(k)-ang)<1e-5),None)
                actual=lengths[i]
                add('hook_extension','NOT_CHECKED' if fac is None else ('PASS_TRIAL' if actual+1e-7>=fac*d else 'FAIL'),mark,end=end,actual_mm=actual,required_mm=None if fac is None else fac*d)
            else:add('hook_extension','NOT_CHECKED' if arcs else 'NOT_APPLICABLE',mark,end=end)
            req=spec.get('required_development_mm')
            # The geometric convention here is straight tangent length measured from a
            # user-defined critical section offset along the terminal straight segment.
            offset=spec.get('critical_offset_from_tangent_mm')
            if req is None or offset is None or spec.get('measurement')!='terminal_straight' or not spec.get('source'):
                add('development_length','NOT_CHECKED',mark,end=end,reason='Need approved required length, source and measurement origin; no inferred hooked length')
            else:
                req=num(req,'required development',strict=True);offset=num(offset,'critical offset')
                actual=max(0,lengths[i]-offset)
                add('development_length','PASS_INPUT' if actual+1e-7>=req else 'FAIL',mark,end=end,required_mm=req,available_mm=actual,source=spec['source'])
        stock=f.get('stock_length_mm',cfg.get('stock_length_mm',profile.get('stock_length_mm')))
        if stock is not None:stock=num(stock,'stock length',strict=True)
        actual=max(a['cut_length_mm'],b.length)
        add('stock_length','NOT_CHECKED' if stock is None else ('PASS_INPUT' if stock+1e-6>=actual else 'FAIL'),mark,stock_mm=stock,actual_mm=actual,note='No automatic splice')
    add('structural_capacity','NOT_CHECKED',reason='External structural design and review required')
    add('construction_stability','NOT_CHECKED',reason='Cage assembly, support and placement review required')
    return out
