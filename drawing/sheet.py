"""A3 coordinates in paper mm. Map each sheet into a separate 1:1 region."""
import json,math
from pathlib import Path
from ezdxf.enums import TextEntityAlignment as Align
from .cad import Draw
from .tables import table

def scale_for(m):
    c=m['job'].get('cad',{})
    z=max(b.z+b.H for b in m['equipment']+m['concrete'])+sum(b.H for b in m['sub'])
    need=max(m['L']/146,m['B']/74,z/86,(m['B']+z)/186)
    if c.get('scale'):
        if c['scale']<need:raise ValueError(f'Increase scale denominator to at least {math.ceil(need)}')
        return c['scale']
    return next(s for s in [20,25,30,40,50,60,75,100,125,150,200,250,300,500,1000,2000] if s>=max(need,c.get('minimum_scale',50)))

class Sheet:
    def __init__(self,doc,ds,s,j,index,name,origin=None):
        self.d=Draw(doc,ds,s)
        self.s=s
        self.x=index*460*s if origin is None else origin
        self.j=j
        self.cfg=j.get('cad',{})
        self.ms=doc.modelspace()
        self.tables=[]
        self.name=name
        lay=doc.layouts.new(name)
        self.lay=lay
        lay.page_setup(size=(420,297),margins=(0,0,0,0),units='mm',scale=(1,1),name='ISO A3')
        vp=lay.add_viewport(center=(210,148.5),size=(420,297),view_center_point=self.pt(210,148.5),view_height=297*s,dxfattribs={'layer':'FND-VIEWPORT'})
        vp.dxf.flags=16384
        self.viewport=vp
    def pt(self,x,y):return self.x+x*self.s,y*self.s
    def line(self,x,y,u,v,l='FND-FRAME'):self.d.line(self.pt(x,y),self.pt(u,v),l)
    def text(self,x,y,t,h=2.2,l='FND-TEXT',maxw=0):
        t=str(t)
        t=self.cfg.get('text',{}).get(t,t)
        if maxw:h=min(h,maxw/max(1,sum(.75 if ord(k)<128 else 1.35 for k in t)))
        self.d.txt(self.pt(x,y),t,h,l,Align.MIDDLE_CENTER)
    def paper_line(self,x,y,u,v,l='FND-FRAME'):
        return self.lay.add_line((x,y),(u,v),dxfattribs={'layer':l})
    def paper_text(self,x,y,t,h=2.2,l='FND-TEXT',maxw=0):
        t=str(t)
        t=self.cfg.get('text',{}).get(t,t)
        if maxw:h=min(h,maxw/max(1,sum(.75 if ord(k)<128 else 1.35 for k in t)))
        return self.lay.add_text(t,height=h,dxfattribs={'layer':l,'style':'FND-JP'}).set_placement((x,y),align=Align.MIDDLE_CENTER)
    def poly(self,pts,l='FND-CONC',close=False,**kw):
        clean=[]
        for q in pts:
            if not clean or math.dist(q,clean[-1])>1e-7:clean.append(q)
        if len(clean)>1:return self.ms.add_lwpolyline([self.pt(*q) for q in clean],close=close,dxfattribs={'layer':l,**kw})
    def arrow(self,p,q,l='FND-TEXT'):
        a=math.atan2(q[1]-p[1],q[0]-p[0])
        pts=[self.pt(*p)]+[self.pt(p[0]+1.65*math.cos(a+b),p[1]+1.65*math.sin(a+b)) for b in [-.17,.17]]
        self.ms.add_solid(pts,dxfattribs={'layer':l})
    def leader(self,p,x,y,t,w=24):
        # Native MLEADER MTEXT with dogleg and landing gap, measured in model mm.
        if self.cfg.get('native_mleaders',True):
            from ezdxf.render.mleader import ConnectionSide, TextAlignment, HorizontalConnection
            from ezdxf.math import Vec2
            left=x>p[0]
            h=min(1.65,(w-3)/max(1,sum(.75 if ord(k)<128 else 1.35 for k in str(t))))
            ml=self.ms.add_multileader_mtext('Standard',dxfattribs={'layer':'FND-TEXT'})
            ml.set_content(str(t),char_height=h*self.s,style='FND-JP',alignment=TextAlignment.left if left else TextAlignment.right)
            ml.set_connection_properties(landing_gap=.6*self.s,dogleg_length=3*self.s)
            ml.set_connection_types(left=HorizontalConnection.middle_of_text,right=HorizontalConnection.middle_of_text)
            ml.set_arrow_properties(size=1.25*self.s)
            ml.set_leader_properties(color=256)
            insert=(x-w/2+1,y) if left else (x+w/2-1,y)
            elbow=(insert[0]-4 if left else insert[0]+4,y)
            ml.add_leader_line(ConnectionSide.left if left else ConnectionSide.right,[Vec2(self.pt(*p)),Vec2(self.pt(*elbow))])
            ml.build(Vec2(self.pt(*insert)))
        else:
            q=(x-w/2 if x>p[0] else x+w/2,y)
            r=(q[0]-(3 if x>p[0] else -3),y)
            self.ms.add_leader([self.pt(*p),self.pt(*r),self.pt(*q)],dimstyle=self.d.ds,dxfattribs={'layer':'FND-TEXT'})
            self.text(x,y,t,1.65,maxw=w-1)
    def dim(self,x,y,u,v,offset,vertical=False,label=None,equip=False,stagger=0):
        dist=abs(v-y if vertical else u-x)
        if dist<1e-6:return
        base=(offset,y) if vertical else (x,offset)
        style='Equipment-'+str(self.s) if equip else self.d.ds
        a=self.ms.add_linear_dim(base=self.pt(*base),p1=self.pt(x,y),p2=self.pt(u,v),angle=90 if vertical else 0,dimstyle=style,dxfattribs={'layer':'FND-DIM'})
        if dist<(4.5 if vertical else 6.5):
            target=(offset-3,(y+v)/2) if vertical else ((x+u)/2,offset+2.0+2.6*(stagger%2))
            if abs(dist*self.s)<110 and vertical:target=(offset+2.8,(y+v)/2)
            a.set_location(self.pt(*target),leader=False)
        if label:a.set_text(label)
        a.render()
    def chain(self,values,fixed,offset,vertical=False,group=False,equip=False):
        vals=sorted(set(round(x,8) for x in values))
        i=0
        while i<len(vals)-1:
            k=i+1;gap=vals[k]-vals[i]
            if group:
                while k+1<len(vals) and abs(vals[k+1]-vals[k]-gap)<1e-7:k+=1
            a,b=vals[i],vals[k]
            label=f'{k-i}@{gap*self.s:.6g}={(b-a)*self.s:.6g}' if k-i>1 and abs(round(gap*self.s,3)-gap*self.s)<1e-5 else None
            if not label:k=i+1;b=vals[k]
            coords=(fixed,a,fixed,b) if vertical else (a,fixed,b,fixed)
            self.dim(*coords,offset,vertical,label,equip,stagger=i)
            i=k
    def frame(self,title,index):
        doc=self.d.doc
        if 'SS-A3' not in doc.blocks:
            b=doc.blocks.new('SS-A3')
            for k,p,q in json.loads((Path(__file__).parents[1]/'standards/frame.json').read_text()):
                if k=='L':b.add_line(p,q)
                elif k=='P':b.add_lwpolyline(p,format='xyb',close=q)
                else:b.add_circle(p,q)
            for tag,x,y,w in [('REV',16,26,9),('DATE',30,26,18),('NOTE',76,26,63),('DESIGN',151,19,13),('DRAWN',166,19,13),('CHECK',182,19,13),('APPROVE',197,19,13),('SCALE',227,25,22),('NUMBER',363,28,81),('TITLE',363,15,85)]:
                b.add_attdef(tag,(x,y),height=1.9,dxfattribs={'style':'FND-JP'}).set_placement((x,y),align=Align.MIDDLE_CENTER)
        j=self.j
        attrs=dict(REV=j.get('revision','B02'),DATE=j.get('date','-'),NOTE='検討用・施工不可',SCALE=f'A3 1:{self.s}',NUMBER=j.get('drawing_id','FD')+f'-{index:02}',TITLE=title)
        attrs.update({k:str(j.get(k.lower(),'-')) for k in ('DESIGN','DRAWN','CHECK','APPROVE')})
        ref=self.lay.add_blockref('SS-A3',(0,0),dxfattribs={'layer':'FND-FRAME'})
        ref.add_auto_attribs(attrs)
        for x,t in zip([16,30,76,120,136,151,166,182,197,210,227],['版数','日付','記事','製図','承認','設計','製図','検図','承認','単位','尺度']):
            self.paper_text(x,32,t,1.8)
        self.paper_text(210,25,'mm',1.8)
        self.paper_text(261,16,'スマートソーラー株式会社',3)
        self.paper_text(330,34,'図面番号',1.5);self.paper_text(330,21,'図面名称',1.5)
        for i in range(8):
            for y in (6,291):self.paper_text(35+50*i,y,i+1,2)
        for i,k in enumerate('ABCDEF'):
            for x in (6,414):self.paper_text(x,263-i*46,k,2)
        self.paper_text(210,277,j.get('project',''),3.2,maxw=230)
        self.paper_text(210,267,title,4.5)
        self.paper_text(375,277,'検討用・施工不可',3,'FND-ANCHOR')
