"""Independent geometric screening, not engineering certification.
Exact straight segment distance; curved chords bounded by the recorded sagitta.
"""
import math
import numpy as np
from itertools import combinations

def segdist(a,b,c,d):
    # Robust minimum over finite segments including parallel/degenerate cases.
    u=b-a;v=d-c;w=a-c
    aa=float(u@u);bb=float(u@v);cc=float(v@v);dd=float(u@w);ee=float(v@w)
    def clamp(x):return max(0,min(1,x))
    candidates=[]
    if aa>0 and cc>0:
        den=aa*cc-bb*bb
        if den>1e-12*aa*cc:
            s=(bb*ee-cc*dd)/den;t=(aa*ee-bb*dd)/den
            if 0<=s<=1 and 0<=t<=1:candidates.append((s,t))
    candidates.extend([(0,clamp(ee/cc) if cc else 0),(1,clamp((ee+bb)/cc) if cc else 0),(clamp(-dd/aa) if aa else 0,0),(clamp((bb-dd)/aa) if aa else 0,1)])
    return min(float(np.linalg.norm(w+s*u-t*v)) for s,t in candidates)

def screen(m):
    cfg=m['job'].get('detailing',{});bars=m['bars']
    tol=.01
    paths=[np.array(b.points) for b in bars]
    # Conservative chord error: fillet samples are 12 per arc, max 180 deg.
    sag=[max(b.chord_errors,default=0.) for b in bars]
    # Actual angle-specific error smaller than this bound.
    lows=[p.min(0) for p in paths];highs=[p.max(0) for p in paths]
    rs=[b.envelope_diameter/2 for b in bars]
    result=[];clashes=[];uncertain=[];space=[]
    threshold=cfg.get('parallel_clear_spacing_mm')
    if threshold is not None:
        from .model import num
        threshold=num(threshold,'parallel clear spacing')
    # Sweep broad phase along X then Y/Z; segment AABB broad phase inside.
    idx=sorted(range(len(bars)),key=lambda i:lows[i][0]-rs[i]-sag[i])
    for ii,i in enumerate(idx):
        bb=bars[i];P=paths[i]
        for j in idx[ii+1:]:
            rr=rs[i]+rs[j];infl=rr+sag[i]+sag[j]+(threshold or 0)
            if lows[j][0]-rs[j]-sag[j]>highs[i][0]+rs[i]+sag[i]+(threshold or 0):break
            if np.any(lows[j]-highs[i]>infl) or np.any(lows[i]-highs[j]>infl):continue
            Q=paths[j]
            p0,p1=P[:-1],P[1:];q0,q1=Q[:-1],Q[1:]
            pl,ph=np.minimum(p0,p1),np.maximum(p0,p1);ql,qh=np.minimum(q0,q1),np.maximum(q0,q1)
            near=np.all((pl[:,None,:]-qh[None,:,:]<=infl)&(ql[None,:,:]-ph[:,None,:]<=infl),axis=2)
            best=math.inf;lo_best=math.inf;hi_best=math.inf;minparallel=math.inf
            for a,c in np.argwhere(near):
                dist=segdist(p0[a],p1[a],q0[c],q1[c]);best=min(best,dist)
                e=bb.chord_errors[a]+bars[j].chord_errors[c];lo_best=min(lo_best,dist-e);hi_best=min(hi_best,dist+e)
                u=p1[a]-p0[a];v=q1[c]-q0[c]
                if np.linalg.norm(np.cross(u,v))<=1e-7*np.linalg.norm(u)*np.linalg.norm(v):
                    # Parallel overlapping longitudinal intervals (not end-to-end).
                    unit=u/np.linalg.norm(u);t=sorted([(q0[c]-p0[a])@unit,(q1[c]-p0[a])@unit])
                    if min(np.linalg.norm(u),t[1])-max(0,t[0])>tol:minparallel=min(minparallel,dist)
            err=sag[i]+sag[j]
            rec=dict(bar_a=bb.id,bar_b=bars[j].id,clearance_mm=round(best-rr,4)) if math.isfinite(best) else None
            if hi_best<rr-tol:clashes.append(rec)
            elif lo_best<rr-tol:uncertain.append(rec)
            if threshold is not None and minparallel<rr+threshold-tol:
                space.append(dict(bar_a=bb.id,bar_b=bars[j].id,clearance_mm=round(minparallel-rr,4),required_mm=threshold))
    result.append(dict(check='bar_interference',status='FAIL' if clashes else 'NOT_CHECKED' if uncertain or not bars else 'PASS_SCREEN',count=len(clashes),uncertain_count=len(uncertain),examples=clashes[:50],uncertain_examples=uncertain[:30],method='Segment distance, conservative arc chord uncertainty; tangent contacts permitted; no full sweep solid certification'))
    result.append(dict(check='parallel_clear_spacing',status='NOT_CHECKED' if threshold is None or not bars else 'FAIL' if space else 'PASS_SCREEN',count=len(space),examples=space[:30],required_mm=threshold,method='Explicit input rule, parallel overlap only; other placement clearance is not certified'))
    # Face clearance with exact straight extrema and conservatively bounded arc samples.
    cover=cfg.get('minimum_cover_mm')
    if cover is not None:
        from .model import num
        cover=num(cover,'minimum_cover_mm')
    outside=[];nearcover=[];min_est=math.inf
    for i,b in enumerate(bars):
        rad=rs[i];p=paths[i];err=sag[i]
        # Dense straight/chord sampling at all box boundaries and <25 mm spacing.
        samples=[]
        for a,c in zip(p,p[1:]):
            samples.extend(np.linspace(a,c,max(2,int(np.linalg.norm(c-a)/25)+2)))
        for x,y,z in samples:
            # conservative inner offset of constituent boxes; internal base top only
            # excluded where a continuous rail encloses tube along the junction.
            candidates=[min(x,m['L']-x,y,m['B']-y,z,m['T']-z)]
            for g in m['concrete'][1:]:
                # combined slab + local vertical rail column; valid inside union.
                candidates.append(min(x-g.x,g.x+g.L-x,y-g.y,g.y+g.B-y,z,g.z+g.H-z))
            c=max(candidates)-rad
            min_est=min(min_est,c)
            if c+err < -tol:outside.append(dict(bar=b.id,xyz=[round(float(v),2) for v in (x,y,z)]));break
            if cover is not None and c-err<cover-tol:
                if not nearcover or nearcover[-1]['bar']!=b.id:nearcover.append(dict(bar=b.id,clearance_mm=round(c,3)))
    result.append(dict(check='steel_envelope_containment',status='FAIL' if outside else 'NOT_CHECKED' if not bars else 'PASS_SCREEN',count=len(outside),examples=outside[:30],method='Conservative union of base and extended rail columns; sampled envelope. Boundary approximation, not solid certification.'))
    result.append(dict(check='minimum_cover',status='NOT_CHECKED' if cover is None or not bars else 'FAIL' if nearcover else 'PASS_SCREEN',required_mm=cover,examples=nearcover[:30],minimum_sampled_mm=None if not bars else round(min_est,3),method='Single project input conservative face screen; face-specific approved rules not yet automated.'))
    # Anchor cylinders bounded as line segment plus radius; only explicit embedment.
    hits=[];unknown=0;provided=0
    for e,box in zip(m['job']['equipment'],m['equipment']):
        if e.get('reserved'):continue
        if not e.get('anchors'):unknown+=1
        for a in e.get('anchors',[]):
            if a.get('embedment_mm') is None:unknown+=1;continue
            from .model import num
            emb=num(a['embedment_mm'],'anchor embedment',strict=True)
            provided+=1
            x=box.x+a['x_mm'];y=box.y+a['y_mm'];z=box.z
            start=np.array([x,y,z]);end=np.array([x,y,z-emb]);rad=a['diameter_mm']/2
            for i,b in enumerate(bars):
                gap=rs[i]+rad+sag[i]
                if np.any(lows[i]-np.maximum(start,end)>gap) or np.any(np.minimum(start,end)-highs[i]>gap):continue
                if min(segdist(p,q,start,end) for p,q in zip(paths[i],paths[i][1:]))<gap-tol:hits.append(dict(bar=b.id,equipment=box.name,anchor_xy=[x,y]))
    result.append(dict(check='anchor_interference',status='FAIL' if hits else 'NOT_CHECKED' if unknown or not provided else 'PASS_SCREEN',count=len(hits),unknown_anchor_inputs=unknown,provided=provided,examples=hits[:30],method='Anchor embedment cylinder proxy; no heads, sleeves or manufacturer details'))
    return result
