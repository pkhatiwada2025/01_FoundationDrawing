import numpy as np
from core.quantities import bends,quantities
from .tables import table
from .views import plan,elevation,cuts

def detail(p,b,a,x,y):
    lengths,arcs=bends(b)
    pts=np.array(b.points);ext=np.ptp(pts,axis=0)
    axes=[np.argmax(ext[:2]),2] if ext[2]>0 else [0,1]
    if min(ext)>.00001:raise ValueError('3D bar requires manual detail')
    raw=pts[:,axes];raw-=raw.min(axis=0)
    span=np.ptp(raw,axis=0)
    factor=min(78/max(span[0],1),13/max(span[1],1))
    xy=raw*factor+[x-span[0]*factor/2,y-span[1]*factor/2]
    p.poly(xy,'FND-REBAR')
    p.text(x,y+12,f"{b.mark}  D{b.dia:g}   L={a['cut_length_mm']:.1f}",2.1)
    p.text(x,y-9,'直線  '+' / '.join(f'{v:g}' for v in lengths),1.7,maxw=84)
    if arcs:
        label='  '.join(f'{ang:.0f}°  弧長{arc:.2f}' for ang,arc in dict.fromkeys(arcs))
        p.text(x,y-13,f'芯R{b.radius:g}   {label}   計{len(arcs)}箇所',1.7,maxw=85)
        k=7
        target=tuple(xy[k]);p.leader(target,x+(-26 if target[0]<x else 26),y+8,f'弧 {arcs[0][1]:.2f}',14)

def rebar(p,m):
    p.frame('蓄電池コンクリート配筋図',2)
    plan(p,m,107,201,True)
    elevation(p,m,107,62,None,True)
    for i,f in enumerate(p.j.get('reinforcement',[])):
        side=f.get('side_clear_cover_mm','—')
        end=f.get('end_clear_cover_mm','—')
        p.text(51+55*(i%3),145-5*(i//3),f"{f['mark']} 側面かぶり {side}  端部 {end}",1.7,maxw=52)
    xs=cuts(m)
    for i,c in enumerate(xs):elevation(p,m,([348,244] if len(xs)==2 else [304])[i],62,c,True,['A-A 断面図','B-B 断面図'][i])
    if not m['bars']:p.text(302,220,'鉄筋未入力・配筋未確定',3);return
    if len(m['schedule'])>6:raise ValueError('A3 beta limit: six families. Split detailing before issue.')
    p.text(302,255,'鉄筋加工図（参考・縮尺なし）',3.2)
    rows=[['種別','鉄筋径','長さ(m)','本数','単位重量(kg/m)','1本当り(kg)','重量(kg)','摘要']]
    for i,a in enumerate(m['schedule']):
        b=next(b for b in m['bars'] if b.mark==a['mark'])
        detail(p,b,a,252+99*(i%2),237-30*(i//2))
        rows.append([b.mark,f'D{b.dia:g}',f"{a['cut_length_mm']/1000:.4f}",a['count'],f'{b.mass:g}',f"{a['weight_kg']/a['count']:.3f}",f"{a['weight_kg']:.3f}",'図面値' if 'entered' in a['length_source'] else '芯長'])
    note='図面長と芯長に差あり・加工不可' if any('entered' in a['length_source'] for a in m['schedule']) else '検討用配筋・発注不可'
    p.text(107,135,note,2,'FND-ANCHOR')
    p.text(301,158,'鉄筋重量表（参考）',2.6)
    y=table(p,204,154,[15,18,23,14,34,30,27,31],rows,4.6)
    p.text(301,y-3.2,f"合計  {quantities(m)['steel_kg']:.3f} kg    加工寸法・定着は要確認",1.9)
