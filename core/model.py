"""Canonical geometry, all dimensions in mm. Draft detailing, never structural design."""
from __future__ import annotations
import json, math, hashlib
from pathlib import Path
from dataclasses import dataclass
import numpy as np

def num(v, name, lo=0, strict=False):
    if isinstance(v,bool): raise ValueError(f"{name}: numeric value required")
    try: n=float(v)
    except (TypeError,ValueError): raise ValueError(f"{name}: numeric value required") from None
    if not math.isfinite(n) or n<lo or (strict and n==lo): raise ValueError(f"{name}: invalid value {v}")
    return n

def pitch_positions(start,end,pitch):
    """Prefer full pitch and symmetric residuals; exact endpoints."""
    start,end,pitch=map(float,(start,end,pitch))
    if not all(map(math.isfinite,(start,end,pitch))) or end<start or pitch<=0:
        raise ValueError("Invalid distribution range/pitch")
    span=end-start
    if span==0:return [start]
    if span<=pitch:return [start,end]
    if span/pitch>10000: raise ValueError("Too many bars")
    n=round(span/pitch)
    if abs(span-n*pitch)<1e-7:return [start+i*pitch for i in range(n)]+[end]
    interior=math.floor(span/pitch)-1
    edge=(span-interior*pitch)/2
    return [start]+[start+edge+i*pitch for i in range(interior+1)]+[end]

def positions(spec, limit, default_edge):
    if not isinstance(spec,dict):raise ValueError("distribution must be an object")
    if "positions_mm" in spec:
        vals=[num(x,"position") for x in spec["positions_mm"]]
        if not vals or any(b<=a for a,b in zip(vals,vals[1:])):raise ValueError("Explicit positions must be strictly increasing")
    else:
        a=num(spec.get("start_offset_mm",default_edge),"start_offset_mm")
        b=limit-num(spec.get("end_offset_mm",default_edge),"end_offset_mm")
        vals=pitch_positions(a,b,num(spec["pitch_mm"],"pitch_mm",strict=True))
    if vals[0]<0 or vals[-1]>limit:raise ValueError("Distribution outside member")
    if "pitch_mm" in spec and any(b-a>float(spec["pitch_mm"])+1e-6 for a,b in zip(vals,vals[1:])):raise ValueError("Explicit spacing exceeds pitch")
    if "minimum_center_spacing_mm" in spec and any(b-a<float(spec["minimum_center_spacing_mm"])-1e-6 for a,b in zip(vals,vals[1:])):raise ValueError("Distribution below stated minimum centre spacing")
    return vals

@dataclass(frozen=True)
class Box:
    name:str; x:float; y:float; z:float; L:float; B:float; H:float; kind:str
    @property
    def vol(self):return self.L*self.B*self.H/1e9

@dataclass
class Bar:
    mark:str; dia:float; grade:str; mass:float; radius:float; vertices:list; points:list; length:float

def fillet(vertices,r):
    """Circular centreline fillets, using theoretical sharp intersection vertices.
    Returns sampled path plus exact straight+arc length, independent of sampling."""
    p=np.asarray(vertices,dtype=float)
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<2 or not np.all(np.isfinite(p)):raise ValueError("Bad bar path")
    d=np.diff(p,axis=0); l=np.linalg.norm(d,axis=1)
    if min(l)<1e-7:raise ValueError("Zero bar segment")
    u=d/l[:,None]; trims=np.zeros(len(p)); bends={}
    if r<0:raise ValueError("Negative radius")
    for i in range(1,len(p)-1):
        theta=math.acos(float(np.clip(np.dot(u[i-1],u[i]),-1,1)))
        if theta<1e-7:continue
        if theta>math.pi-1e-6:raise ValueError("180 degree reversal unsupported")
        if r<=0:raise ValueError("Bent paths require positive centreline radius")
        t=r*math.tan(theta/2);trims[i]=t
        a=p[i]-t*u[i-1]; b=p[i]+t*u[i]
        n=(u[i]-math.cos(theta)*u[i-1])/math.sin(theta)
        center=a+r*n
        radial=(a-center)/r
        points=[center+r*(math.cos(theta*k/12)*radial+math.sin(theta*k/12)*u[i-1]) for k in range(13)]
        points[-1]=b
        bends[i]=(theta,points)
    if any(trims[i]+trims[i+1]>=l[i]-1e-7 for i in range(len(l))):raise ValueError("Bend radius too large for segment")
    out=[p[0]]
    for i in range(1,len(p)-1):out.extend(bends[i][1] if i in bends else [p[i]])
    out.append(p[-1])
    length=float(sum(l)-2*sum(trims)+sum(r*theta for theta,_ in bends.values()))
    return [tuple(map(float,x)) for x in out],length

def build(job):
    if job.get("schema_version")!=4:raise ValueError("schema_version must be 4")
    from .layout import resolve
    job=resolve(job)
    g=job["geometry"]; L=num(g["length_mm"],"length",strict=True);B=num(g["width_mm"],"width",strict=True);T=num(g["base_thickness_mm"],"thickness",strict=True)
    topgl=num(g["base_top_above_gl_mm"],"base_top_above_gl_mm",lo=-1e9)
    GL=T-topgl; frost=num(g.get("freezing_depth_mm",0),"freezing_depth")
    lev=num(g.get("blinding_mm",0),"blinding");stone=num(g.get("stone_mm",0),"stone")
    if max(L,B,T)>100000:raise ValueError("Prototype: dimension >100m unsupported")
    beams=[]
    for b in job['members']:
        part=Box(b['id'],b['x'],b['y'],T,b['dx'],b['dy'],b['height'],'geta')
        if part.x+part.L>L+1e-7 or part.y+part.B>B+1e-7:raise ValueError("Geta outside slab")
        if any(min(c.x+c.L,part.x+part.L)>=max(c.x,part.x) and min(c.y+c.B,part.y+part.B)>=max(c.y,part.y) for c in beams):
            raise ValueError("Geta overlap/touch: combine touching members explicitly")
        beams.append(part)
    mode=g["type"]
    if mode not in ["geta","flat"] or bool(beams)!=(mode=="geta"):raise ValueError("geometry.type and geta list inconsistent")
    concrete=[Box("BASE",0,0,0,L,B,T,"base")]+beams
    sub=[]
    if lev:sub.append(Box("BLINDING",0,0,-lev,L,B,lev,"blinding"))
    if stone:sub.append(Box("STONE",0,0,-lev-stone,L,B,stone,"stone"))
    warnings=["DRAFT: engineering approval and CAD plot verification required. No structural checks performed."]
    if frost and -lev-stone>GL-frost:warnings.append("Bottom of stone is above input freezing depth; verify approved foundation/frost treatment.")
    equipment=[]; equipment_ids=set()
    for e in job.get("equipment",[]):
        if e["id"] in equipment_ids:raise ValueError("Duplicate equipment ID")
        equipment_ids.add(e["id"])
        if e.get("method","envelope") not in ["envelope","block"]:raise ValueError("Equipment method: envelope or block")
        x=num(e["x_mm"],"equipment x",lo=-1e9);y=num(e["y_mm"],"equipment y",lo=-1e9)
        supports=[b for b in beams if min(x+e["length_mm"],b.x+b.L)>max(x,b.x) and min(y+e["width_mm"],b.y+b.B)>max(y,b.y)]
        group=e.get("group")
        if group:
            supports=[b for b in supports if b.name.split(":")[0]==group]
            if not supports:raise ValueError(e["id"]+": no overlap with assigned supports")
        if beams and not supports:warnings.append(e["id"]+": no geta below envelope")
        if len(set(b.H for b in supports))>1:warnings.append(e["id"]+": unequal support levels")
        z=num(e["z_mm"],"equipment z",lo=-1e9) if "z_mm" in e else max([T]+[b.z+b.H for b in supports])
        q=Box(str(e["id"]),x,y,z,num(e["length_mm"],"equipment length",strict=True),num(e["width_mm"],"equipment width",strict=True),num(e["height_mm"],"equipment height",strict=True),"equipment")
        if x<0 or y<0 or x+q.L>L or y+q.B>B:warnings.append(f"{q.name}: equipment envelope extends beyond slab; review.")
        if z<0:warnings.append(f"{q.name}: equipment below slab underside; review.")
        if e.get("method","envelope")=="envelope":warnings.append(f"{q.name}: schematic equipment envelope, not manufacturer drawing.")
        for a in e.get("anchors",[]):
            ax=num(a["x_mm"],"anchor x");ay=num(a["y_mm"],"anchor y");num(a["diameter_mm"],"anchor diameter",strict=True)
            if ax>q.L or ay>q.B:raise ValueError(f"{q.name}: anchor outside equipment local footprint")
            if not (0<=x+ax<=L and 0<=y+ay<=B):warnings.append(f"{q.name}: anchor XY outside structural slab; review.")
            if beams and not any(bb.x<=x+ax<=bb.x+bb.L and bb.y<=y+ay<=bb.y+bb.B for bb in supports):warnings.append(f"{q.name}: anchor XY not over a geta footprint; review support details.")
        if any(min(x+q.L,b.x+b.L)>max(x,b.x) and min(y+q.B,b.y+b.B)>max(y,b.y) and min(z+q.H,b.z+b.H)>max(z,b.z) for b in equipment):raise ValueError(q.name+": overlapping equipment envelopes")
        if abs(z-max([T]+[c.z+c.H for c in supports]))>1e-6:warnings.append(q.name+": elevation differs from support")
        equipment.append(q)
    inventory=[];schedule=[];marks=set();seen=set()
    if any("reference_cut_length_mm" in f for f in job.get("reinforcement",[])):
        actual=hashlib.sha256(json.dumps({"geometry":g,"reinforcement":job.get("reinforcement",[])},sort_keys=True,separators=(",",":")).encode()).hexdigest()
        if job.get("reference_detail_sha256")!=actual:
            raise ValueError("Reference cutting lengths are locked to original geometry AND reinforcement; remove them and reference_count or enter independently checked values and update reference_detail_sha256. Actual hash: "+actual)
    for f in job.get("reinforcement",[]):
        mark=str(f["mark"]).strip()
        if not mark or mark in marks:raise ValueError("Missing/duplicate bar mark")
        marks.add(mark);dia=num(f["diameter_mm"],mark+" diameter",strict=True);mass=num(f["unit_mass_kg_m"],mark+" unit mass",strict=True);grade=str(f["grade"])
        r=num(f.get("bend_centerline_radius_mm",0),mark+" centreline bend radius")
        if r and r<=dia/2:raise ValueError(f"{mark}: radius must exceed bar radius")
        paths=[]; kind=f["shape"]; axis=f.get("axis","X")
        if axis not in ["X","Y"]:raise ValueError("Bar axis must be X or Y")
        if kind in ["slab_u","slab_straight"]:
            along,across=(L,B) if axis=="X" else (B,L)
            cover=num(f["end_clear_cover_mm"],mark+" end clear cover")
            edge=cover+dia/2; cross=f.get("distribution",{}); default=num(f["side_clear_cover_mm"],"side clear cover")+dia/2
            if along<=2*edge:raise ValueError(f"{mark}: insufficient span")
            vals=positions(cross,across,default)
            if vals[0]<default-1e-7 or vals[-1]>across-default+1e-7:raise ValueError(f"{mark}: side clear cover conflict")
            def xyz(a,b,z):return (a,b,z) if axis=="X" else (b,a,z)
            for v in f["variants"]:
                z=num(v["z_from_bottom_mm"],"z from bottom") if "z_from_bottom_mm" in v else T-num(v["z_from_top_mm"],"z from top")
                leg=num(v["leg_mm"],"leg length",strict=True) if kind=="slab_u" else 0
                sign=1 if v.get("leg_direction","up")=="up" else -1
                if v.get("leg_direction","up") not in ["up","down"]:raise ValueError("Bad leg direction")
                for a in vals:
                    path=[xyz(edge,a,z),xyz(along-edge,a,z)]
                    if leg:path=[xyz(edge,a,z+sign*leg)]+path+[xyz(along-edge,a,z+sign*leg)]
                    paths.append(path)
        elif kind=="geta_cross":
            if not beams:raise ValueError(f"{mark}: geta family in flat foundation")
            endedge=num(f["end_clear_cover_mm"],"end cover")+dia/2
            for orig,member in zip(beams,job['members']):
                if f.get('group') and f['group']!=member['group']:continue
                swap=member['axis']=='Y'
                span,width=(orig.B,orig.L) if swap else (orig.L,orig.B)
                b=Box(orig.name,0,0,T,span,width,orig.H,"geta")
                def local(points):
                    return [(orig.x+(v if swap else u),orig.y+(u if swap else v),h) for u,v,h in points]
                if kind=="geta_cross":
                    vals=positions(f["distribution"],span,endedge)
                    if vals[0]<endedge-1e-7 or vals[-1]>span-endedge+1e-7:raise ValueError("Geta end clear cover conflict")
                elif span<=2*edge:raise ValueError("Geta too short")
                cy=num(f["side_clear_cover_mm"],"side cover")+dia/2
                ztop=T+b.H-num(f["top_clear_cover_mm"],"top cover")-dia/2
                zb=num(f["foot_z_from_base_bottom_mm"],"foot elevation")
                foot=num(f["foot_mm"],"foot",strict=True)
                y1=b.y+cy;y2=b.y+b.B-cy
                if y2<=y1 or ztop<=zb:raise ValueError(f"{mark}: invalid geta cage")
                for x in vals:paths.append(local([(x,y1-foot,zb),(x,y1,zb),(x,y1,ztop),(x,y2,ztop),(x,y2,zb),(x,y2+foot,zb)]))
        elif kind=="geta_longitudinal":
            if not beams:raise ValueError(f"{mark}: geta family in flat foundation")
            edge=num(f["end_clear_cover_mm"],"end cover")+dia/2
            if L<=2*edge:raise ValueError("Geta too short")
            for orig,member in zip(beams,job['members']):
                if f.get('group') and f['group']!=member['group']:continue
                swap=member['axis']=='Y'
                span,width=(orig.B,orig.L) if swap else (orig.L,orig.B)
                b=Box(orig.name,0,0,T,span,width,orig.H,"geta")
                def local(points):
                    return [(orig.x+(v if swap else u),orig.y+(u if swap else v),h) for u,v,h in points]
                if kind=="geta_cross":
                    vals=positions(f["distribution"],span,endedge)
                    if vals[0]<endedge-1e-7 or vals[-1]>span-endedge+1e-7:raise ValueError("Geta end clear cover conflict")
                elif span<=2*edge:raise ValueError("Geta too short")
                cy=num(f["side_clear_cover_mm"],"side cover")+dia/2
                if b.B<=2*cy:raise ValueError("Geta too narrow")
                for q in f["variants"]:
                    z=T+num(q["z_above_base_top_mm"],"geta bar elevation")
                    leg=num(q.get("leg_mm",0),"leg");sgn=1 if q.get("leg_direction","up")=="up" else -1
                    if q.get("leg_direction","up") not in ["up","down"]:raise ValueError("Bad leg direction")
                    for y in [b.y+cy,b.y+b.B-cy]:
                        path=[(edge,y,z),(span-edge,y,z)]
                        if leg:path=[(edge,y,z+sgn*leg)]+path+[(span-edge,y,z+sgn*leg)]
                        paths.append(local(path))
        elif kind=="explicit":
            for shift in f.get("translations_mm",[[0,0,0]]):
                if len(shift)!=3:raise ValueError("Translation needs xyz")
                paths.append([tuple(float(a)+float(b) for a,b in zip(p,shift)) for p in f["path_mm"]])
        else:raise ValueError(f"{mark}: unsupported shape {kind}")
        if not paths:raise ValueError(f"{mark}: no physical bars")
        if len(paths)+len(inventory)>5000:raise ValueError("Draft model limited to 5000 physical bars")
        fl=[]
        for verts in paths:
            sample,length=fillet(verts,r)
            # dense segments + radius bounds; conservative union coverage check
            for a,b in zip(sample,sample[1:]):
                a=np.asarray(a);b=np.asarray(b)
                for t in np.linspace(0,1,max(2,int(np.linalg.norm(b-a)/50)+2)):
                    x,y,z=a+t*(b-a);rad=dia/2; tol=1e-5
                    if x<rad-tol or x>L-rad+tol or y<rad-tol or y>B-rad+tol or z<rad-tol:raise ValueError(f"{mark}: bar outside concrete [x,y,z]={x:.1f},{y:.1f},{z:.1f}")
                    if z+rad>T+tol and not any(bb.x+rad-tol<=x<=bb.x+bb.L-rad+tol and bb.y+rad-tol<=y<=bb.y+bb.B-rad+tol and z+rad<=T+bb.H+tol for bb in beams):raise ValueError(f"{mark}: bar outside geta near {x:.1f},{y:.1f},{z:.1f}")
            sig=tuple(tuple(round(a,5) for a in v) for v in verts)
            if sig in seen or sig[::-1] in seen:raise ValueError(f"{mark}: duplicate physical path")
            seen.add(sig)
            inventory.append(Bar(mark,dia,grade,mass,r,verts,sample,length));fl.append(length)
        def shape_key(path):
            return tuple(round(math.dist(a,b),4) for a,b in zip(path,path[1:]))
        if any(shape_key(path)!=shape_key(paths[0]) for path in paths):raise ValueError(mark+": different segments require separate marks")
        if max(fl)-min(fl)>0.01:raise ValueError(f"{mark}: non-identical centreline lengths; assign separate marks")
        cut=f.get("reference_cut_length_mm")
        if cut is not None:cut=num(cut,"reference_cut_length_mm",strict=True)
        used=cut if cut is not None else fl[0]
        source="entered reference (verify)" if cut is not None else "calculated centreline (verify)"
        if cut is not None and abs(cut-fl[0])>0.5:warnings.append(f"{mark}: reference cut length {cut:.1f} differs from centreline {fl[0]:.1f} mm; confirm fabrication convention.")
        expected=f.get("reference_count")
        if expected is not None and int(expected)!=len(fl):warnings.append(f"{mark}: generated count {len(fl)} differs from reference {expected}.")
        schedule.append(dict(mark=mark,shape=kind,diameter_mm=dia,grade=grade,centerline_radius_mm=r,centerline_mm=round(fl[0],3),cut_length_mm=round(used,3),length_source=source,count=len(fl),unit_mass_kg_m=mass,weight_kg=used*len(fl)*mass/1000))
    if not inventory:warnings.append("No reinforcement provided. Do not interpret as approved unreinforced design.")
    return dict(job=job,L=L,B=B,T=T,GL=GL,frost=frost,concrete=concrete,sub=sub,equipment=equipment,bars=inventory,schedule=schedule,warnings=warnings)
