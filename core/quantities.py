import math

def quantities(m):
    base,*beams=m['concrete']
    def faces(b):return 2*(b.L+b.B)*b.H/1e6
    return dict(base_m3=base.vol,geta_m3=sum(b.vol for b in beams),
                base_form_m2=faces(base),geta_form_m2=sum(map(faces,beams)),
                blinding_m3=sum(b.vol for b in m['sub'] if b.kind=='blinding'),
                stone_m3=sum(b.vol for b in m['sub'] if b.kind=='stone'),
                steel_kg=sum(a['weight_kg'] for a in m['schedule']) if m['bars'] else None)

def bends(b):
    v=b.vertices
    lengths=[math.dist(p,q) for p,q in zip(v,v[1:])]
    arcs=[]
    for i,(p,q,r) in enumerate(zip(v,v[1:],v[2:])):
        angle=math.acos(max(-1,min(1,sum((y-x)*(z-y) for x,y,z in zip(p,q,r))/(math.dist(p,q)*math.dist(q,r)))))
        trim=b.radius*math.tan(angle/2)
        lengths[i]-=trim
        lengths[i+1]-=trim
        arcs.append((math.degrees(angle),b.radius*angle))
    if abs(sum(lengths)+sum(a[1] for a in arcs)-b.length)>.001:raise ValueError('Bend reconciliation failed')
    return lengths,arcs
