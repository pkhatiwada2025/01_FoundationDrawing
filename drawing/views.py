"""Orthographic views. X cuts are taken in model coordinates."""
from .tables import foundation_tables

def cuts(m):
    xs=m['job'].get('sections',[m['L']/2])
    if not 1<=len(xs)<=2 or len(set(xs))!=len(xs) or not all(0<x<m['L'] for x in xs):raise ValueError('Specify one or two distinct interior X cuts')
    return xs

def outline(width,t,beams):
    edges=sorted({0,width,*[v for a,b,h in beams for v in (a,b)]})
    pts=[(0,0),(width,0)]
    for a,b in reversed(list(zip(edges,edges[1:]))):
        z=t+max([0]+[h for x,u,h in beams if x<=a and u>=b])
        if len(pts)>2 and pts[-1][1]==z:pts.pop()
        else:pts.append((b,z))
        pts.append((a,z))
    return pts

def bars(p,m,view,x,y,cut):
    s=p.s;seen=set();labels={}
    def project(a):
        return x+a[1 if cut else 0]/s,y+a[1 if view=='plan' else 2]/s
    band=float(p.cfg.get('section_projection_mm',150)) if cut is not None else 0
    nearest={}
    if cut is not None and band>0:
        for b in m['bars']:
            xs=[a[0] for a in b.vertices]
            if max(xs)-min(xs)<1e-6 and abs(xs[0]-cut)<=band:
                yz=tuple((round(a[1],4),round(a[2],4)) for a in b.vertices)
                key=(b.mark,yz)
                if key not in nearest or abs(xs[0]-cut)<abs(nearest[key].vertices[0][0]-cut):nearest[key]=b
        for b in nearest.values():
            if abs(b.vertices[0][0]-cut)>1e-6:
                p.poly([project(a) for a in b.points],'FND-REBAR-PROJ',linetype='FND-DASH')
    for b in m['bars']:
        l={'assembly':'FND-REBAR-ASSEMBLY','support':'FND-REBAR-SUPPORT'}.get(b.role,f'鉄筋D{b.dia:g}')
        if l not in p.d.doc.layers:p.d.doc.layers.new(l,dxfattribs={'color':1,'lineweight':18})
        if cut is None:
            path=[project(a) for a in b.points]
            if (b.mark,tuple(path)) in seen:continue
            seen.add((b.mark,tuple(path)))
            if view=='plan' and all(z==path[0] for z in path):
                p.d.circle(p.pt(*path[0]),b.dia/2,l)
            else:p.poly(path,l)
            a,c=max(zip(path,path[1:]),key=lambda v:abs(v[0][0]-v[1][0])+abs(v[0][1]-v[1][1]))
            labels.setdefault(b.mark,[]).append((a,c,b.dia))
        else:
            for a,c in zip(b.points,b.points[1:]):
                dx=c[0]-a[0]
                if abs(dx)<1e-7 and abs(a[0]-cut)<1e-6:p.line(*project(a),*project(c),l)
                elif abs(dx)>1e-7 and min(a[0],c[0])<=cut<=max(a[0],c[0]) and p.cfg.get('dots',True):
                    q=project([u+(v-u)*(cut-a[0])/dx for u,v in zip(a,c)])
                    key=(*map(lambda v:round(v,6),q),b.dia)
                    if key not in seen:p.d.circle(p.pt(*q),b.dia/2,l);seen.add(key)
    if view=='front':
        for i,(mark,lines) in enumerate(labels.items()):
            a,c,d=lines[0]
            target=((a[0]+c[0])/2,(a[1]+c[1])/2)
            if i<2:
                p.leader(target,x-24,y+5+6*i,f'{mark} D{d:g}',13)
    if view=='plan':
        occupied=[]
        for i,(mark,lines) in enumerate(labels.items()):
            a,c,d=lines[0];horizontal=abs(a[0]-c[0])>abs(a[1]-c[1])
            t=(i+1)/(len(labels)+1)
            points=sorted(set((round(a[0]+(c[0]-a[0])*t,5),round(a[1]+(c[1]-a[1])*t,5)) for a,c,_ in lines))
            # Draw only one parallel distribution per mark.
            pts=[q for q in points if abs(q[0 if horizontal else 1]-points[0][0 if horizontal else 1])<.001]
            end=pts[-1]
            start=(end[0],y+m['B']/s+5+4*(i%2)) if horizontal else (x-6-3*(i%2),end[1])
            if not horizontal:
                yy=start[1]
                while any(abs(yy-z)<4 for z in occupied):yy+=4.2
                occupied.append(yy)
                p.line(*start,*pts[-1],'FND-TEXT')
                p.line(*start,start[0]-3,yy,'FND-TEXT')
                start=(start[0]-3,yy)
            else:p.line(*start,*pts[0],'FND-TEXT')
            for q in pts:p.arrow(q,(q[0],q[1]+2) if horizontal else (q[0]-2,q[1]))
            p.text(start[0]-(0 if horizontal else 7),start[1]+(2 if horizontal else 0),f'{mark} D{d:g}',1.7)

def envelope(p,m,x,y,view,cut=None):
    s=p.s
    for b,e in zip(m['equipment'],p.j['equipment']):
        if cut and not b.x<=cut<=b.x+b.L:continue
        if cut and any(k.y==b.y and k.B==b.B and k.x<=cut<=k.x+k.L and k.z<b.z for k in m['equipment']):continue
        if view=='front' and cut is None and any(k.x==b.x and k.L==b.L and k.y<b.y for k in m['equipment']):continue
        xx=x+(b.y if cut else b.x)/s
        yy=y+(b.y if view=='plan' else b.z)/s
        w=(b.B if cut else b.L)/s;h=(b.B if view=='plan' else b.H)/s
        r=p.d.rect(*p.pt(xx,yy),w*s,h*s,'FND-EQUIP',linetype='FND-DASH' if e.get('reserved') else 'Continuous')
        p.text(xx+w/2,yy+h/2,b.name,2,'FND-EQUIP',w-1)
        if view=='plan':
            for a in e.get('anchors',[]):p.d.circle(p.pt(xx+a['x_mm']/s,yy+a['y_mm']/s),a['diameter_mm']/2,'FND-ANCHOR')
        else:
            p.dim(xx,yy+h,xx+w,yy+h,yy+h+4,equip=True)
            if cut:p.dim(xx,yy,xx,yy+h,xx-5,True,equip=True)

def plan(p,m,cx,cy,rebar):
    s=p.s;w=m['L']/s;h=m['B']/s;x=cx-w/2;y=cy-h/2
    for b in m['concrete']:p.d.rect(*p.pt(x+b.x/s,y+b.y/s),b.L,b.B,'FND-CONC')
    off=p.cfg.get('offset',6)
    p.text(cx,min(259,cy+h/2+23),'平面図',3.3)
    p.dim(x,y+h,x+w,y+h,y+h+2*off+2)
    p.dim(x+w,y,x+w,y+h,x+w+2*off,True)
    if rebar:
        bars(p,m,'plan',x,y,None)
        for axis in ('X','Y'):
            vals=sorted({b.vertices[0][1 if axis=='X' else 0] for b in m['bars'] if b.mark==next((a['mark'] for a in p.j['reinforcement'] if a.get('axis')==axis and a['shape'].startswith('slab')),None)})
            if vals:
                # Nonuniform detailed distributions belong in the inventory. Avoid crowding
                # many unequal small pitch segments into the overview chain.
                gaps=[b-a for a,b in zip(vals,vals[1:])]
                label=f'{len(vals)}本 / 最大@{max(gaps):g}' if gaps else '1本'
                if axis=='Y' and len(vals)>1:p.dim(x+vals[0]/s,y,x+vals[-1]/s,y,y-off,label=label)
                elif len(vals)>1:p.dim(x+w,y+vals[0]/s,x+w,y+vals[-1]/s,x+w+off,True,label=label)
        for i,c in enumerate(cuts(m)):
            xx=x+c/s;sign=-1 if i==0 else 1
            for yy in (y-13,y+h+2):
                p.line(xx,yy,xx+sign*6,yy,'FND-SECTION');p.arrow((xx+sign*6,yy),(xx,yy),'FND-SECTION')
                p.text(xx-sign*2,yy,chr(65+i),2.1)
    else:
        envelope(p,m,x,y,'plan')
        for axis,items in [('x',m['equipment']),('beam',m['concrete'][1:])]:
            if items and any(b.x>0 or b.x+b.L<m['L'] for b in items):p.chain([x,x+w]+[x+v/s for b in items for v in (b.x,b.x+b.L)],y+h if axis=='x' else y,y+h+off if axis=='x' else y-off,equip=axis=='x')
        for i,c in enumerate(cuts(m)):
            mm=[b for b in m['concrete'][1:] if b.x<=c<=b.x+b.L]
            if mm:p.chain([y,y+h]+[y+v/s for b in mm for v in (b.y,b.y+b.B)],x+w if i==0 else x,x+w+off if i==0 else x-off,True)
            xx=x+c/s;sign=-1 if i==0 else 1
            for yy in (y-11,y+h+2):
                p.line(xx,yy,xx+sign*6,yy,'FND-SECTION');p.arrow((xx+sign*6,yy),(xx,yy),'FND-SECTION')
                p.text(xx-sign*2,yy,chr(65+i),2.1)

def elevation(p,m,cx,y,cut=None,rebar=False,label='正面図'):
    s=p.s;t=m['T']/s;w=(m['B'] if cut else m['L'])/s;x=cx-w/2
    members=[b for b in m['concrete'][1:] if not cut or b.x<=cut<=b.x+b.L]
    spans=[(b.y/s,(b.y+b.B)/s,b.H/s) if cut else (b.x/s,(b.x+b.L)/s,b.H/s) for b in members]
    p.poly([(x+u,y+v) for u,v in outline(w,t,spans)],close=True)
    if cut is None and spans:
        merged=[]
        for a,b,h in sorted(spans):
            if merged and a<=merged[-1][1]+1e-7:merged[-1][1]=max(merged[-1][1],b)
            else:merged.append([a,b])
        for a,b in merged:p.line(x+a,y+t,x+b,y+t,'FND-CONC')

    height=max([0]+[c for a,b,c in spans])
    p.text(cx,154 if not rebar else (111 if cut else 126),label,3.1)
    off=p.cfg.get('offset',6)
    depth=0
    if rebar:
        bars(p,m,'cut' if cut else 'front',x,y,cut)
    else:
        envelope(p,m,x,y,'front',cut)
        for b in m['sub']:
            l='FND-BLIND' if b.kind=='blinding' else 'FND-STONE'
            r=p.d.rect(*p.pt(x,y+b.z/s),w*s,b.H,l)
            opt=p.cfg.get('hatches',{})
            pat=opt.get(b.kind,'DOTS' if b.kind=='blinding' else 'GRAVEL')
            if pat:p.d.hatch(r,pat,opt.get(b.kind+'_scale',s/8))
            depth-=b.H/s
        gl=y+m['GL']/s
        for tag,level,layer in [('GL',gl,'FND-GL'),('凍結深度',gl-m['frost']/s,'FND-FROST'),('FH',gl+p.j['geometry'].get('fh_above_gl_mm',0)/s,'FND-FH')]:
            if tag=='FH' and 'fh_above_gl_mm' not in p.j['geometry']:continue
            if tag=='凍結深度' and not m['frost']:continue
            p.line(x-29,level,x+w+3,level,layer);p.text(x-(31.5 if tag=='凍結深度' else 28),level+1.7,tag,1.6,layer)
        for i,(z,txt) in enumerate([(t+height/2,'ゲタ部') if height else (None,''),(t/2,'底版部'),(-.3,'均しコンクリート'),(depth/2-.4,'基礎砕石')]):
            if z is None or (i>=2 and len(m['sub'])!=2):continue
            u=max(spans,key=lambda r:r[1])[1] if i==0 else w
            if i==0:
                name=next(b.name.split(':')[0] for b in members if abs(((b.y+b.B) if cut else (b.x+b.L))/s-u)<.001)
                txt+=dict(G1='①',G2='②',G3='③').get(name,name) if cut else ''
            if i<2:txt+=' '+p.j.get('mix','要確認')
            p.leader((x+u,y+z),x+w+16,y+[t+height*.6+1,max(5,t*.55),0,-5][i],txt,26)
    if spans and any(a>0 or b<w for a,b,_ in spans):p.chain([x,x+w]+[x+v for a,b,_ in spans for v in (a,b)],y+depth,y+depth-off)
    p.dim(x,y+depth,x+w,y+depth,y+depth-2*off)
    levels=[y,y+t,y+t+height]
    if not rebar:levels+=[y+b.z/s for b in m['sub']]+[gl]
    p.chain(sorted(set(z for z in levels if z>=y)),x,x-off,True)
    if not rebar:
        for i,b in enumerate(m['sub']):
            xx=x-16-5*i
            p.dim(x,y+b.z/s,x,y+(b.z+b.H)/s,xx,True)
    elif cut:
        for b in members:
            u=x+b.y/s
            xs=sorted({x+round(a[1],6)/s for bar in m['bars'] for a in bar.vertices if a[2]>m['T'] and b.y<=a[1]<=b.y+b.B and abs(a[0]-cut)<.001})
            if len(xs)==2:
                p.dim(xs[0],y+t+b.H/s,xs[1],y+t+b.H/s,y+t+b.H/s+5)
    
    if rebar and cut:
        p.text(cx,46,f'切断位置 X={cut:g} mm',1.8)
        if p.cfg.get('section_projection_mm',150)>0:p.text(cx,41,f'青破線：近傍投影 ±{p.cfg.get("section_projection_mm",150):g} mm',1.45,'FND-REBAR-PROJ',maxw=80)
    if height:p.dim(x,y,x,y+t+height,x-2*off,True)

def foundation(p,m):
    p.frame(p.j.get('foundation_title','蓄電池システム コンクリート基礎図'),1)
    foundation_tables(p,m)
    plan(p,m,199,204,False)
    elevation(p,m,199 if len(cuts(m))==2 else 156,63)
    for i,c in enumerate(cuts(m)):elevation(p,m,([342,65] if len(cuts(m))==2 else [326])[i],63,c,False,['A-A 側面図','B-B 側面図'][i])
