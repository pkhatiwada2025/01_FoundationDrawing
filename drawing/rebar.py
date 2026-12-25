"""Reinforcement views with separate integrated fabrication layouts, all true scale."""
from .tables import table
from .views import plan,elevation,cuts

ROLES={'structural':'構造','assembly':'組立','support':'支持','side':'側面','shear':'せん断','local':'局部','unclassified':'未分類'}
def schedule_rows(m,items):
    rows=[['記号','役割','鉄筋径','長さ(m)','本数','kg/m','重量(kg)','摘要']]
    for a in items:
        rows.append([a['mark'],ROLES.get(a['role'],a['role']),f"D{a['diameter_mm']:g}",f"{a['cut_length_mm']/1000:.4f}",a['count'],f"{a['unit_mass_kg_m']:g}",f"{a['weight_kg']:.3f}",'図面値' if 'entered' in a['length_source'] else '芯長'])
    return rows

def rebar(p,m):
    p.frame(p.j.get('rebar_title','蓄電池コンクリート配筋図'),2)
    plan(p,m,107,201,True)
    elevation(p,m,107,62,None,True)
    for i,f in enumerate(p.j.get('reinforcement',[])[:9]):
        side=f.get('side_clear_cover_mm','—');end=f.get('end_clear_cover_mm','—')
        p.text(51+55*(i%3),145-5*(i//3),f"{f['mark']} 側面かぶり {side}  端部 {end}",1.65,maxw=52)
    xs=cuts(m)
    for i,c in enumerate(xs):elevation(p,m,([348,244] if len(xs)==2 else [304])[i],62,c,True,['A-A 断面図','B-B 断面図'][i])
    if not m['bars']:p.paper_text(302,220,'鉄筋未入力・配筋未確定',3);return
    p.paper_text(301,251,'鉄筋重量表（参考）',3.2)
    widths=[18,19,19,25,15,22,33,31]
    rows=schedule_rows(m,m['schedule'][:15])
    y=table(p,210,241,widths,rows,5.2)
    if len(m['schedule'])>15:p.paper_text(301,y-4,'残りの鉄筋は加工図・CSV参照',2)
    total=sum(a['weight_kg'] for a in m['schedule'])
    p.paper_text(301,y-7,f'全鉄筋合計 {total:.3f} kg',2.5)
    roles={}
    for a in m['schedule']:roles[a['role']]=roles.get(a['role'],0)+a['weight_kg']
    for i,(role,value) in enumerate(roles.items()):p.paper_text(301,y-13-5*i,f'{ROLES.get(role,role)}  {value:.3f} kg',2.1)
    p.paper_text(301,143,'加工図は同一DWG/DXF内の別レイアウト参照',2.2)
    p.paper_text(301,137,'赤：構造等　青：組立・投影　緑：支持',2)
    p.paper_text(107,130,'検討用配筋・発注不可',2,'FND-ANCHOR')
