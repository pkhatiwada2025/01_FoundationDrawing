from core.quantities import quantities

def table(p,x,y,widths,rows,h=5.6,l='FND-FRAME'):
    before=set(e.dxf.handle for e in p.lay)
    top=y
    for row in rows:
        a=x
        for w,v in zip(widths,row,strict=True):
            p.paper_line(a,y,a,y-h,l)
            p.paper_text(a+w/2,y-h/2,v,1.9,l,maxw=w-1.2)
            a+=w
        p.paper_line(a,y,a,y-h,l);p.paper_line(x,y,a,y,l)
        y-=h
    p.paper_line(x,y,a,y,l)
    p.tables.append(dict(layout=p.name,at=[x,top],widths=widths,height=h,rows=rows,handles=[e.dxf.handle for e in p.lay if e.dxf.handle not in before]))
    return y

def foundation_tables(p,m):
    j=p.j;g=j['geometry'];q=quantities(m)
    y=263;seen=set()
    for e in j['equipment']:
        key=(tuple(e['spec']),e['height_mm'],e.get('mass_kg'),e.get('reserved',False))
        if key in seen:continue
        seen.add(key)
        if len(seen)>4:raise ValueError('More than four spec tables: split sheet')
        x=23
        y=table(p,x,y,[65],[[e['id']]],5,'FND-EQUIP')
        mass=e.get('mass_kg','未確認')
        y=table(p,x,y,[27,38],[[a,str(b)+u] for a,b,u in zip(['幅','奥行き','高さ','重量'],[*e['spec'],e['height_mm'],mass],[' mm']*3+[' kg'])],4.7,'FND-EQUIP')-3
    y=table(p,310,261,[72],[[j.get('site','設計条件')]])
    table(p,310,y,[36,36],[['凍結深度',str(g.get('freezing_depth_mm','未設定'))+' mm'],['垂直積雪量',str(j.get('snow_mm','未設定'))+' mm']])
    steel=q['steel_kg']
    fc='Fc='+str(j['fc'])+' N/mm²' if 'fc' in j else '未確認'
    spec=', '.join(sorted({f"D{a['diameter_mm']:g} {a['grade']}" for a in m['schedule']}))
    hh='/'.join(f'{v:g}' for v in sorted({b.H for b in m['concrete'][1:]}))
    rows=[['項目','規格','単位','数量']]
    for name,k,sp,u in [('コンクリート（底版部）','base_m3',fc,'m³'),('コンクリート（ゲタ部）','geta_m3',fc,'m³'),('均しコンクリート','blinding_m3',f"t={g.get('blinding_mm',0)}",'m³'),('基礎砕石','stone_m3',f"t={g.get('stone_mm',0)}",'m³'),('鉄筋（参考）','steel_kg',spec,'kg'),('型枠（底版部）','base_form_m2',f"H={m['T']:g}",'m²'),('型枠（ゲタ部）','geta_form_m2','H='+hh,'m²')]:
        if q[k]==0:continue
        rows.append([name,sp,u,'未入力' if q[k] is None else f'{q[k]:.3f}'])
    y=table(p,292,235,[108],[['基礎数量']])
    table(p,292,y,[45,32,11,20],rows,6)
    p.paper_text(346,175,'機器は外形のみ。配筋・数量は要照査。',1.9)
