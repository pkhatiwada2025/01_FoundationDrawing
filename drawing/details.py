"""True-scale line and circular-arc fabrication review views, paginated.
Details remain in the combined DXF, on separate paper layouts with their own scale.
"""
import math
import numpy as np
from .sheet import Sheet
from .cad import dimension_style
from .rebar import ROLES

def profile(b):
    pts=np.array(b.points);ext=np.ptp(pts,axis=0)
    # Axis-aligned plane or straight bar. General 3D shapes are explicitly flagged.
    axes=[0,1] if ext[2]<=1e-6 else [int(np.argmax(ext[:2])),2]
    if sum(ext>1e-6)==1:axes=[int(np.argmax(ext)),int(np.argmin(ext))]
    if min(ext)>1e-5:return None
    return axes,pts[:,axes].min(axis=0),np.ptp(pts[:,axes],axis=0)

def draw_detail(p,b,a,cx,cy):
    row=profile(b)
    p.paper_text(cx,cy+82,f"{b.mark}  D{b.dia:g}  {a['count']}本   芯長 {b.length:.2f} mm",2.9)
    p.paper_text(cx,cy+75,f"集計長 {a['cut_length_mm']:.2f} mm  /  {ROLES.get(a['role'],a['role'])}",2.0)
    if row is None:
        p.paper_text(cx,cy,'非平面鉄筋：3D / CSV参照・手動照査',2.4,'FND-ANCHOR')
        return
    axes,lo,span=row;s=p.s
    def xy(q):return p.pt(*((np.asarray(q)[axes]-lo-span/2)/s+[cx,cy]))
    # Array of actual-size geometry; arc entities (not scaled approximations).
    layer={'assembly':'FND-REBAR-ASSEMBLY','support':'FND-REBAR-SUPPORT'}.get(b.role,'FND-REBAR')
    straights=[];arcs=[]
    for i,seg in enumerate(b.segments):
        u,v=xy(seg['start']),xy(seg['end'])
        if seg['kind']=='straight':
            p.d.line(u,v,layer);straights.append((u,v,seg))
        else:
            c=xy(seg['center']);mid=xy(seg['mid'])
            a1=math.degrees(math.atan2(u[1]-c[1],u[0]-c[0]))%360
            a2=math.degrees(math.atan2(v[1]-c[1],v[0]-c[0]))%360
            if abs((a2-a1)%360-seg['angle_deg'])>1e-5:u,v=v,u;a1,a2=a2,a1
            p.ms.add_arc(c,seg['radius_mm'],a1,a2,dxfattribs={'layer':layer})
            arcs.append((u,v,c,mid,seg))
    center=np.array(p.pt(cx,cy))
    for i,(u,v,seg) in enumerate(straights):
        A=np.array(u);B=np.array(v);vec=B-A;normal=np.array([-vec[1],vec[0]])/np.linalg.norm(vec)
        middle=(A+B)/2
        if np.dot(middle-center,normal)<0:normal=-normal
        # stagger adjacent dimensions, actual tangent-to-tangent measure.
        base=middle+normal*(5+(i%2)*2)*s
        dim=p.ms.add_linear_dim(base=tuple(base),p1=u,p2=v,angle=math.degrees(math.atan2(vec[1],vec[0])),dimstyle=p.d.ds,override={'dimdec':2},dxfattribs={'layer':'FND-DIM'})
        dim.render()
    for i,(u,v,c,mid,seg) in enumerate(arcs):
        c0=np.array(c);rvec=np.array(mid)-c0
        # Inward bends on short feet have limited central clearance.
        # Compact arc offset avoids crossing the two lower dimensions.
        gap=2.8 if len(arcs)==4 and i in (0,3) else 6+(i%2)*2
        base=c0+rvec/np.linalg.norm(rvec)*(seg['radius_mm']+gap*s)
        dim=p.ms.add_arc_dim_3p(base=tuple(base),center=c,p1=u,p2=v,dimstyle=p.d.ds,override={'dimdec':2,'dimtxt':1.65*s,'dimasz':.85*s},dxfattribs={'layer':'FND-DIM'})
        dim.render()
    L=[seg['length_mm'] for seg in b.segments if seg['kind']=='straight']
    p.paper_text(cx,cy-73,'直線 (mm): '+' / '.join(f'{z:.2f}' for z in L),1.9,maxw=175)
    if arcs:p.paper_text(cx,cy-79,'曲げ: '+f"内法D{2*b.radius-b.dia:g} / 芯R{b.radius:g}   "+' / '.join(f"{q[4]['angle_deg']:.0f}°={q[4]['length_mm']:.2f}" for q in arcs),1.85,maxw=175)

def add_detail_layouts(doc,m,origin,first_index):
    entries=[(a,next(b for b in m['bars'] if b.mark==a['mark'])) for a in m['schedule']]
    # Pair short cross shapes separately so they can use a larger paper scale.
    # Long straight profiles otherwise force tiny dimensions on the short feet.
    regular=[v for v in entries if v[0]['shape']!='geta_cross']
    cross=[v for v in entries if v[0]['shape']=='geta_cross']
    measure=lambda a: max(profile(a[1])[2]) if profile(a[1]) is not None else 0
    batches=[]
    for group in (regular,cross):
        group.sort(key=measure,reverse=True)
        batches.extend(group[i:i+2] for i in range(0,len(group),2))
    pages=[]
    for pg,batch in enumerate(batches,1):
        need=max([1]+[max(float(q[2][0])/145,float(q[2][1])/105) for a,b in batch if (q:=profile(b)) is not None])
        s=next((x for x in (10,15,20,25,30,40,50,60,75,100,125,150,200,250,300,500,1000,2000) if x>=need),None)
        if s is None:raise ValueError('Bar profile too large for review layout')
        name=f'03_加工図_{pg:02d}'
        p=Sheet(doc,dimension_style(doc,m['job'],s),s,m['job'],first_index+pg-1,name,origin=origin)
        p.frame(f'鉄筋加工図（参考） {pg}/{len(batches)}',2+pg)
        for i,(a,b) in enumerate(batch):
            cx=109+202*(i%2);cy=152
            draw_detail(p,b,a,cx,cy)
        p.paper_text(210,46,'寸法：芯線接点間・円弧長。加工・定着条件は未承認。発注不可。',2.1,'FND-ANCHOR')
        pages.append(dict(name=name,scale=s,origin=origin));origin+=460*s
    return pages
