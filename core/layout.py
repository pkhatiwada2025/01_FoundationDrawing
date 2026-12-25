"""Normalize group coordinates and orthogonal grids, never mutate source."""
from copy import deepcopy
from .model import num

def count(n):
    if type(n)!=int or not 1<=n<=200: raise ValueError('Invalid grid count')
    return n

def resolve(raw):
    j=deepcopy(raw)
    g=j['geometry']
    for key in ('include_rebar',):
        if key in j and not isinstance(j[key],bool):raise ValueError(key+' must be boolean')
    cad=j.get('cad',{})
    for k in ['dim_text','offset','arrow','scale','minimum_scale']:
        if k in cad:num(cad[k],k,strict=True)
    if type(cad.get('dots',True))!=bool:raise ValueError('dots must be boolean')
    eq=[]
    for e in j.get('equipment',[]):
        if e.get('method','envelope')!='envelope':raise ValueError('Beta supports equipment envelopes only')
        if not str(e['id']).strip():raise ValueError('Missing equipment id')
        if e.get('reserved'):j.setdefault('reference_notes',[]).append(str(e['id'])+' is a reserved envelope, included in display solids only.')
        a=e.get('rotation_deg',0)
        if a not in (0,90,180,270):raise ValueError('Orthogonal rotations only')
        w,h=[num(e[k],k,strict=True) for k in ('length_mm','width_mm')]
        e['spec']=[w,h]
        if a in (90,270):e['length_mm'],e['width_mm']=h,w
        for bolt in e.get('anchors',[]):
            x,y=bolt['x_mm'],bolt['y_mm']
            bolt['x_mm'],bolt['y_mm']={0:(x,y),90:(h-y,x),180:(w-x,h-y),270:(y,w-x)}[a]
        rows,cols=count(e.get('rows',1)),count(e.get('cols',1))
        if rows*cols+len(eq)>500:raise ValueError('Too many units')
        for r in range(rows):
            for c in range(cols):
                q=deepcopy(e)
                if rows*cols>1:q['id']+=f'-{r+1}-{c+1}'
                for k,i,dim in [('x',c,'length_mm'),('y',r,'width_mm')]:
                    q[k+'_mm']=num(e[k+'_mm'],k)+i*(e[dim]+num(e.get('gap_'+k+'_mm',0),'gap'))
                eq.append(q)
    j['equipment']=eq
    mode=g.get('mode','foundation')
    if mode not in ('foundation','custom','equipment'):raise ValueError('Invalid mode')
    if mode=='equipment':
        if not eq:raise ValueError('Equipment required')
        for k,dim in [('x','length_mm'),('y','width_mm')]:
            g[dim]=max(q[k+'_mm']+q[dim] for q in eq)+num(g['margin_'+k+'_mm'],'end margin')
        j.setdefault('reference_notes',[]).append('Envelope-based plan dimensions only. Engineer must check support footprint and capacity.')
    preset=g.get('configuration')
    if preset not in (None,'A','B','C','D'):raise ValueError('Configuration must be A, B, C or D')
    if preset=='A' and (g.get('groups') or g.get('geta') or g.get('rail_rows')):raise ValueError('Type A cannot contain geta')
    if preset in ('B','C') and g.get('rail_rows'):
        if g.get('groups') or g.get('geta'):raise ValueError('Provide rail_rows OR explicit groups/legacy geta')
        rr=g['rail_rows'];n=count(rr.get('row_count',1))
        if preset=='B' and n!=1 or preset=='C' and n<2:raise ValueError('Type B: one rail row; Type C: multiple rows')
        axis=rr.get('axis','X')
        if axis not in ('X','Y'):raise ValueError('Rail axis')
        along='length_mm' if axis=='X' else 'width_mm'
        start=num(rr.get('start_offset_mm',0),'rail start')
        stop=num(rr.get('end_offset_mm',0),'rail end')
        length=g[along]-start-stop
        groups=[]
        for i in range(n):
            trans=num(rr['transverse_start_mm'],'rail transverse start')+i*num(rr.get('row_pitch_mm',0),'rail row pitch',strict=n>1)
            groups.append(dict(id='G'+str(i+1),axis=axis,x_mm=start if axis=='X' else trans,y_mm=trans if axis=='X' else start,length_mm=length,width_mm=rr['width_mm'],height_mm=rr['height_mm'],count=rr.get('rails_per_row',2),clear_mm=rr['clear_mm']))
    else:groups=g.get('groups',[])
    if groups and g.get('geta'):raise ValueError('Use groups OR legacy geta')
    if not groups:
        groups=[dict(id=f'G{i+1}',axis='X',x_mm=0,y_mm=b['offset_y_mm'],length_mm=g['length_mm'],width_mm=b['width_mm'],height_mm=b['height_mm']) for i,b in enumerate(sorted(g.get('geta',[]),key=lambda b:b['offset_y_mm']))]
    parts=[];ids=set()
    for b in groups:
        name=b['id'];axis=b['axis']
        if not name or ':' in name or name in ids or axis not in ('X','Y'):raise ValueError('Invalid group or axis')
        ids.add(name)
        length,width,height=[num(b[k],k,strict=True) for k in ('length_mm','width_mm','height_mm')]
        for i in range(count(b.get('count',1))):
            step=i*(width+num(b.get('clear_mm',0),'clear'))
            along=axis=='X'
            parts.append(dict(id=f'{name}:{i+1}',group=name,axis=axis,x=num(b['x_mm'],'x')+(0 if along else step),y=num(b['y_mm'],'y')+(step if along else 0),dx=length if along else width,dy=width if along else length,height=height))
    if preset in ('B','C','D') and not parts:raise ValueError('Geta preset requires supports')
    j['members']=parts
    j['foundation_configuration']=preset or ('A' if not parts else 'D')
    for i,f in enumerate(j.get('reinforcement',[]),1):
        f.setdefault('mark',f'S{i}')
        for v in f.get('variants',[]):
            if f['shape'].startswith('slab') and sum(k in v for k in ['z_from_top_mm','z_from_bottom_mm'])!=1:
                raise ValueError('Specify precisely one slab bar elevation datum')
        if f.get('shape') in ('geta_cross','geta_longitudinal') and f.get('group'):
            axis=next((b['axis'] for b in parts if b['group']==f['group']),None)
            if axis is None:raise ValueError('Unknown group')
            f['axis']=axis if f['shape']=='geta_longitudinal' else ('X' if axis=='Y' else 'Y')
        if f.get('group') and f['group'] not in ids:raise ValueError('Unknown bar group')
    return j
