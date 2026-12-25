import math

def quantities(m):
    base,*beams=m['concrete']
    def faces(b):return 2*(b.L+b.B)*b.H/1e6
    return dict(base_m3=base.vol,geta_m3=sum(b.vol for b in beams),
                base_form_m2=faces(base),geta_form_m2=sum(map(faces,beams)),
                blinding_m3=sum(b.vol for b in m['sub'] if b.kind=='blinding'),
                stone_m3=sum(b.vol for b in m['sub'] if b.kind=='stone'),
                steel_kg=sum(a['weight_kg'] for a in m['schedule']) if m['bars'] else None, structural_role_kg=sum(a['weight_kg'] for a in m['schedule'] if a['role']=='structural') if m['bars'] else None, steel_by_role_kg={role:sum(a['weight_kg'] for a in m['schedule'] if a['role']==role) for role in sorted({a['role'] for a in m['schedule']})})

def bends(b):
    lengths=[q['length_mm'] for q in b.segments if q['kind']=='straight']
    arcs=[(q['angle_deg'],q['length_mm']) for q in b.segments if q['kind']=='arc']
    if abs(sum(lengths)+sum(a[1] for a in arcs)-b.length)>.001:raise ValueError('Bend reconciliation failed')
    return lengths,arcs
