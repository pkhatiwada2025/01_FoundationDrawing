"""Native DXF renderer. No COM, no active-drawing edits. Model space mm."""
from pathlib import Path
import math
import numpy as np
import ezdxf
from ezdxf.render import MeshBuilder
from ezdxf.acis import api as acis
from ezdxf.enums import TextEntityAlignment

LAYERS={
 "FND-CONC":(8,35),"FND-BLIND":(8,18),"FND-STONE":(8,18),"FND-HATCH":(8,9),
 "FND-EQUIP":(23,18),"FND-ANCHOR":(1,25),"FND-REBAR":(1,25),"FND-DIM":(7,13),
 "FND-TEXT":(7,18),"FND-GL":(7,18),"FND-SECTION":(7,25),"FND-FRAME":(7,35),
 "FND-VIEWPORT":(7,9),"FND-3D-BAR":(1,18)}
def init(job,scale=50,template=None):
    doc=ezdxf.readfile(template) if template else ezdxf.new("R2018",setup=True,units=4)
    if template:
        if doc.units!=4:raise ValueError("Blank template DXF must use millimetres (INSUNITS=4)")
        if len(doc.modelspace()):raise ValueError("Template DXF must have empty modelspace; use a clean COPY")
    doc.units=4; doc.header["$MEASUREMENT"]=1;doc.header["$LUNITS"]=2;doc.header["$LUPREC"]=2
    for name,(color,lw) in {**LAYERS,**job.get("cad",{}).get("layers",{})}.items():
        if name not in doc.layers:doc.layers.new(name,dxfattribs={"color":color,"lineweight":lw})
        elif name in job.get("cad",{}).get("layers",{}):doc.layers.get(name).update_dxf_attribs({"color":color,"lineweight":lw})
    doc.layers.get("FND-VIEWPORT").dxf.plot=0
    if "FND-DASH" not in doc.linetypes:doc.linetypes.new("FND-DASH",dxfattribs={"description":"FND dashed","pattern":[8*scale,5*scale,-3*scale]})
    style=job.get("cad",{});font=style.get("font","MS PGothic.ttf")
    if font=="msgothic.ttc":font="MS PGothic.ttf"
    if "FND-JP" not in doc.styles:doc.styles.new("FND-JP",dxfattribs={"font":font,"height":0})
    else:doc.styles.get("FND-JP").dxf.font=font
    dimname=f"FND-MM-{scale}"
    values=dict(dimscale=1,dimtxt=style.get("dim_text",1.8)*scale,dimasz=style.get("arrow",1.25)*scale,dimexo=1.0*scale,dimexe=1.2*scale,dimgap=.75*scale,dimdec=4,dimzin=8,dimtad=1,dimlfac=1,dimtxsty="FND-JP",dimclrd=0,dimclre=0,dimclrt=0)
    # Dimension style text style is a DXF handle internally; ezdxf resolves name on export.
    if dimname not in doc.dimstyles:doc.dimstyles.new(dimname,dxfattribs=values)
    else:doc.dimstyles.get(dimname).update_dxf_attribs(values)
    return doc,dimname

class Draw:
    def __init__(self,doc,ds,scale):self.doc=doc;self.m=doc.modelspace();self.ds=ds;self.s=scale
    def line(self,a,b,l="FND-CONC",**kw):
        if math.dist(a,b)>1e-7:self.m.add_line(a,b,dxfattribs={"layer":l,**kw})
    def rect(self,x,y,w,h,l="FND-CONC",**kw):
        if w<=0 or h<=0:return
        return self.m.add_lwpolyline([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],close=True,dxfattribs={"layer":l,**kw})
    def poly(self,p,l): 
        pts=[p[0]]
        for a in p[1:]:
            if math.dist(a,pts[-1])>1e-6:pts.append(a)
        if len(pts)>1:self.m.add_lwpolyline(pts,dxfattribs={"layer":l})
    def txt(self,p,t,h=2.5,l="FND-TEXT",align=None):
        ent=self.m.add_text(str(t),height=h*self.s,dxfattribs={"layer":l,"style":"FND-JP"})
        ent.set_placement(p,align=align or TextEntityAlignment.LEFT)
    def dim(self,a,b,at,ang=0):
        if abs((b[0]-a[0]) if ang==0 else (b[1]-a[1]))<1e-6:return
        d=self.m.add_linear_dim(base=at,p1=a,p2=b,angle=ang,dimstyle=self.ds,dxfattribs={"layer":"FND-DIM"})
        d.render()
    def hatch(self,rect,pat,scale,angle=0):
        if rect is None:return
        hatch=self.m.add_hatch(dxfattribs={"layer":"FND-HATCH"})
        hatch.set_pattern_fill(pat,color=8,scale=scale,angle=angle)
        path=hatch.paths.add_polyline_path([(p[0],p[1]) for p in rect.get_points()],is_closed=True)
        hatch.associate(path,[rect])
    def circle(self,c,r,l):self.m.add_circle(c,r,dxfattribs={"layer":l})
    def textrow(self,x,y,values,widths,h=2.2):
        for v,w in zip(values,widths):
            self.txt((x+1.5*self.s,y-4.1*self.s),v,h);self.rect(x,y-6*self.s,w*self.s,6*self.s,"FND-FRAME");x+=w*self.s
def mesh_entity(msp,verts,faces,layer):
    ent=msp.add_mesh(dxfattribs={"layer":layer})
    with ent.edit_data() as mesh:mesh.vertices=verts;mesh.faces=faces
    return ent

def box3d(msp,b,layer):
    x,y,z=b.x,b.y,b.z;X,Y,Z=x+b.L,y+b.B,z+b.H
    vs=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
    fs=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mb=MeshBuilder();mb.add_mesh(vertices=vs,faces=fs)
    solid=msp.add_3dsolid(dxfattribs={"layer":layer});acis.export_dxf(solid,[acis.body_from_mesh(mb)])

def tube(msp,b):
    p=np.asarray(b.points);vs=[];sides=10;prev=None
    for i,c in enumerate(p):
        v=p[min(i+1,len(p)-1)]-p[max(i-1,0)];v=v/np.linalg.norm(v)
        ref=np.array([0.,0.,1.]) if abs(v[2])<.9 else np.array([0.,1.,0.])
        if prev is not None:
            n=prev-np.dot(prev,v)*v
            if np.linalg.norm(n)<1e-8:n=np.cross(v,ref)
        else:n=np.cross(v,ref)
        n/=np.linalg.norm(n);prev=n;w=np.cross(v,n)
        for j in range(sides):
            a=2*math.pi*j/sides;vs.append(tuple(c+b.dia/2*(math.cos(a)*n+math.sin(a)*w)))
    faces=[tuple(reversed(range(sides)))]
    for i in range(len(p)-1):
        for j in range(sides):
            k=(j+1)%sides;faces.append((i*sides+j,i*sides+k,(i+1)*sides+k,(i+1)*sides+j))
    faces.append(tuple((len(p)-1)*sides+j for j in range(sides)))
    mesh_entity(msp,vs,faces,"FND-3D-BAR")

def render3d(job,m,path,template=None):
    doc,_=init(job,50,template);ms=doc.modelspace()
    for b in m["concrete"]+m["sub"]+m["equipment"]:
        l={"base":"FND-CONC","geta":"FND-CONC","stone":"FND-STONE","blinding":"FND-BLIND","equipment":"FND-EQUIP"}[b.kind];box3d(ms,b,l)
    for b in (m["bars"] if job.get("include_rebar",True) else []):tube(ms,b)
    doc.set_modelspace_vport(height=max(m["L"],m["B"])*1.4,center=(m["L"]/2,m["B"]/2),dxfattribs={"direction":(1,-2,1.5)})
    doc.saveas(path)

def render_bar_details(job,m,path,template=None):
    """Supplemental native-dimensional fabrication review sheet, not a shop drawing."""
    n=len(m["schedule"])
    if not n:return False
    if n>6:raise ValueError("Use integrated details, max six marks per supplement")
    # Fit actual-size paths in two columns, three rows; choose standard scale.
    profiles=[]
    for a in m["schedule"]:
        b=next(b for b in m["bars"] if b.mark==a["mark"])
        p=np.asarray(b.points);v=np.asarray(b.vertices)
        # Planar profile: choose dominant coordinate axes, reject nonplanar shape from 2D dimensions.
        ext=np.ptp(v,axis=0);axes=np.array([int(np.argmax(ext[:2])),2]) if ext[2]>1e-6 else np.array([0,1])
        if ext[np.argsort(ext)[0]]>1e-6:raise ValueError(f"{b.mark}: non-axis-planar shape requires a custom detail drawing")
        raw=p[:,axes];corn=v[:,axes];lo=corn.min(axis=0);raw-=lo;corn-=lo
        profiles.append((a,b,raw,corn))
    rows=math.ceil(n/2)
    s=next((x for x in [25,30,40,50,60,75,100,125,150,200,250,300,500] if x>=float(job.get("cad",{}).get("minimum_scale",50)) and all(np.ptp(corn,axis=0)[0]/x<=148 and np.ptp(corn,axis=0)[1]/x<=(220/rows-31) for _,_,_,corn in profiles)),None)
    if s is None:raise ValueError("Cannot fit bar detail profiles in A3")
    doc,ds=init(job,s,template);d=Draw(doc,ds,s);W,H=400*s,277*s
    d.rect(0,0,W,H,"FND-FRAME")
    d.txt((10*s,H-12*s),"鉄筋加工図 / 検討用・仮想交点寸法",4)
    d.txt((10*s,H-20*s),f"DRAFT / 未承認  |  A3 1:{s}   |   NOT A FABRICATION RELEASE",2.5)
    row_h=222*s/rows
    for i,(a,b,raw,corn) in enumerate(profiles):
        x=(12+200*(i%2))*s;y=H-32*s-(i//2)*row_h
        d.rect(x,y-row_h,188*s,row_h,"FND-FRAME")
        d.txt((x+4*s,y-6*s),f"{b.mark}   D{b.dia:g}   本数 {a['count']}   |   CL R{b.radius:g}",3)
        d.txt((x+4*s,y-11*s),f"芯長 {a['centerline_mm']:.1f} mm   |   集計長 {a['cut_length_mm']:.1f} mm",2.3)
        ox=x+15*s;oy=y-row_h/2-0.5*np.ptp(corn,axis=0)[1]
        pts=[tuple(q+[ox,oy]) for q in raw];cv=[tuple(q+[ox,oy]) for q in corn]
        d.poly(pts,"FND-REBAR")
        from core.quantities import bends
        straight,arcs=bends(b)
        if arcs:d.txt((x+4*s,y-17*s),"曲げ部  "+"  ".join(f"{ang:.1f}° 弧長{length:.2f}" for ang,length in dict.fromkeys(arcs)),2)
        # Sharp-corner construction segments are explicitly distinguished from the rounded centreline.
        for j,(p,q) in enumerate(zip(cv,cv[1:])):
            if abs(p[1]-q[1])<1e-5:
                yy=p[1]+(-6*s if p[1]<(oy+np.ptp(corn,axis=0)[1]/2+1e-6) else 6*s)
                d.dim(p,q,(p[0],yy),0)
            elif abs(p[0]-q[0])<1e-5:
                xx=p[0]+(-6*s if p[0]<(ox+np.ptp(corn,axis=0)[0]/2) else 6*s)
                d.dim(p,q,(xx,p[1]),90)
            else:d.txt((x+4*s,y-18*s),"斜辺はCSV参照",2.2)
        d.txt((x+4*s,y-row_h+5*s),"曲げ半径・定着長・加工長は要照査。",2.2)
    d.txt((10*s,9*s),"表示寸法は仮想交点間。加工には使用不可。",2.3)
    lname="FND-A3"
    if lname in doc.layouts:doc.layouts.delete(lname)
    lay=doc.layouts.new(lname);lay.page_setup(size=(420,297),margins=(10,10,10,10),units="mm",scale=(1,1),name="ISO A3")
    vp=lay.add_viewport(center=(200,138.5),size=(400,277),view_center_point=(W/2,H/2),view_height=H,dxfattribs={"layer":"FND-VIEWPORT"});vp.dxf.flags=16384
    doc.set_modelspace_vport(height=H*1.08,center=(W/2,H/2));doc.saveas(path)
    return True
