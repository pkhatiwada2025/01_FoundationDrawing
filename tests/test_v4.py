"""Offline acceptance and B01 backward-compatibility regression."""
import argparse, csv, hashlib, json, math, tempfile, unittest
from pathlib import Path
from copy import deepcopy
import ezdxf
import numpy as np
from openpyxl import load_workbook
from core.model import build, fillet, pitch_positions, path_geometry
from core.quantities import quantities, bends
from core.validation import segdist
from inputs import load_job
from main import audit, run
from drawing.render import render
from drawing.views import outline
from drawing.cad import render3d
ROOT=Path(__file__).resolve().parents[1]
EX=ROOT/'examples';OLD=EX/'reference_beta01'
CASES={'Hidaka':'D_Hidaka','Otaru':'B_Otaru','Grid':'C_Grid','flat_slab_DRAFT':'A_Flat'}
def job(n='Hidaka'):return load_job(EX/(n+'.json'))
def check(m,k):return next(x for x in m['checks'] if x['check']==k)
def args(inp,out,**kwargs):
    return argparse.Namespace(input=str(inp),output=str(out),extension=None,template=None,mode='all',sheets='combined',validate=False,no_3d_bars=False,details=False,allow_invalid_draft=False,**kwargs)

class TestV4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models={k:build(job(k)) for k in CASES}
    def test_independent_quantities(self):
        # Written independently from family paths: sharp path minus tangent trims
        # plus circular arc; for a right angle, correction = R*(pi/2 - 2).
        c=26*(math.pi/2-2)
        expected={
            'Hidaka':(6100,2400,1050,[(4500,400,500,2),(1100,400,500,2)],
                [(22,5947+360+2*c),(52,2247),(40,2*120+2*948.5+247+4*c),(8,4347),(10,2*120+2*948.5+247+4*c),(8,947)]),
            'Otaru':(7000,4000,750,[(7000,600,1000,2)],
                [(38,6847+360+2*c),(60,3847),(60,2*120+2*1298.5+447+4*c),(8,6847)]),
            'Grid':(9000,3800,500,[(9000,350,400,4)],
                [(36,8847),(76,3647),(76,2*120+2*573.5+197+4*c),(8,8847),(76,2*120+2*573.5+197+4*c),(8,8847)]),
            'flat_slab_DRAFT':(5000,3000,400,[],[(28,4847),(42,2847),(1,200)])
        }
        # Derive elevations in cross shape independently. Otaru zfoot 375,
        # top 1673.5. Grid zfoot 250, top 823.5.
        for n,(L,B,T,rails,steel) in expected.items():
            m=self.models[n];q=quantities(m)
            with self.subTest(case=n):
                self.assertAlmostEqual(q['base_m3'],L*B*T/1e9)
                self.assertAlmostEqual(q['geta_m3'],sum(l*w*h*k/1e9 for l,w,h,k in rails))
                self.assertAlmostEqual(q['base_form_m2'],2*(L+B)*T/1e6)
                self.assertAlmostEqual(q['geta_form_m2'],sum(2*(l+w)*h*k/1e6 for l,w,h,k in rails))
                self.assertAlmostEqual(q['blinding_m3'],L*B*50/1e9)
                self.assertAlmostEqual(q['stone_m3'],L*B*150/1e9)
                self.assertEqual(len(m['schedule']),len(steel))
                for rec,(count,length) in zip(m['schedule'],steel):
                    self.assertEqual(rec['count'],count)
                    self.assertAlmostEqual(rec['cut_length_mm'],length,5)
                self.assertAlmostEqual(q['steel_kg'],sum(n*l*.995/1000 for n,l in steel),5)
    def test_parametric_resize_and_support(self):
        j=job('flat_slab_DRAFT')
        j['geometry'].update(length_mm=5600,width_mm=3200)
        m=build(j)
        self.assertEqual(len(m['bars']),79)
        self.assertAlmostEqual(quantities(m)['base_m3'],7.168)
        self.assertEqual(check(m,'bar_interference')['status'],'PASS_SCREEN')
        j['reinforcement'].append(dict(mark='SUP',role='support',shape='explicit',diameter_mm=13,grade='SD345',path_mm=[[210,210,120],[210,210,280]]))
        # Explicit additional support geometry may collide; it is still classified and
        # screened, never silently omitted. Use widely separated coordinates.
        j['reinforcement'][-1]['path_mm']=[[400,400,120],[400,400,280]]
        m=build(j);q=quantities(m)
        self.assertAlmostEqual(q['steel_by_role_kg']['support'],.1592)
        self.assertNotEqual(q['structural_role_kg'],q['steel_kg'])
    def test_reference_c04(self):
        rows=[(6925,18),(3225,42),(3469,40),(4685,8),(1285,8),(1235,20),(6925,8),(3225,24)]
        self.assertAlmostEqual(sum(n*l for l,n in rows)*.995/1000,601.0994)
    def test_b01_regression(self):
        a=build(load_job(OLD/'Hidaka.json'));b=build(load_job(OLD/'Otaru.json'))
        self.assertEqual(len(a['bars']),124);self.assertEqual(len(b['bars']),144)
        self.assertEqual(check(a,'bar_interference')['count'],214)
        self.assertEqual(check(b,'bar_interference')['count'],336)
        self.assertAlmostEqual(quantities(a)['steel_kg'],497.300118683)
        self.assertAlmostEqual(quantities(b)['steel_kg'],828.11064)
        j=load_job(OLD/'Otaru.json');j['geometry']['width_mm']=4100
        with self.assertRaisesRegex(ValueError,'locked'):build(j)
        self.assertEqual(load_job(OLD/'Foundation_Input_V4.xlsx'),load_job(OLD/'Hidaka.json'))
    def test_types_and_roles(self):
        for n,m in self.models.items():
            with self.subTest(case=n):
                self.assertEqual(m['job']['foundation_configuration'],CASES[n][0])
                self.assertTrue(m['bars'])
                for k in ('bar_interference','parallel_clear_spacing','minimum_cover','steel_envelope_containment'):
                    self.assertEqual(check(m,k)['status'],'PASS_SCREEN')
                self.assertEqual(check(m,'anchor_interference')['status'],'NOT_CHECKED')
                self.assertEqual(check(m,'structural_capacity')['status'],'NOT_CHECKED')
                self.assertFalse([c for c in m['checks'] if c['status']=='FAIL'])
        a=self.models['flat_slab_DRAFT'];q=quantities(a)
        self.assertAlmostEqual(q['steel_by_role_kg']['assembly'],.199)
        self.assertAlmostEqual(q['structural_role_kg'],q['steel_kg']-.199)
        self.assertEqual(len(self.models['Grid']['equipment']),8)
    def test_excel_roundtrip(self):
        for n,tag in CASES.items():
            j=load_job(EX/f'Foundation_Input_Beta02_{tag}.xlsx')
            self.assertEqual(j,job(n))
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'edit.xlsx'
            w=load_workbook(EX/'Foundation_Input_Beta02_A_Flat.xlsx')
            s=w['02_FOUNDATION']
            row=next(r[0].row for r in s.iter_rows(min_row=6,min_col=2,max_col=2) if r[0].value=='base_thickness_mm')
            s.cell(row,4,450);w.save(p)
            self.assertAlmostEqual(quantities(build(load_job(p)))['base_m3'],6.75)
            s.cell(row,4,'=400+50');w.save(p)
            with self.assertRaisesRegex(ValueError,'formulas'):load_job(p)
    def test_legacy(self):
        m=build(load_job(EX/'Legacy.xlsx',EX/'legacy_extension_DRAFT.json'))
        self.assertEqual((m['L'],m['B'],m['T']),(6600,3600,300))
    def test_invalid(self):
        for k,v in [('x_mm',8500),('height_mm',0),('clear_mm',-1),('axis','Z'),('count',0)]:
            j=job();j['geometry']['groups'][0][k]=v
            with self.assertRaises(ValueError):build(j)
        j=job();j['equipment'][2]['x_mm']=1750
        with self.assertRaises(ValueError):build(j)
        j=job('Grid');j['geometry']['rail_rows']['row_pitch_mm']=100
        with self.assertRaisesRegex(ValueError,'overlap'):build(j)
    def test_rotated_y_rails_and_anchor(self):
        j=job();g=j['geometry'];g['groups']=g['groups'][:1]
        g['groups'][0].update(x_mm=500,y_mm=0,length_mm=2400,axis='Y')
        j['equipment']=[];j['reinforcement']=[]
        m=build(j)
        self.assertEqual((m['concrete'][1].L,m['concrete'][1].B),(400,2400))
        self.assertAlmostEqual(quantities(m)['geta_m3'],.96)
        j=job();j['equipment'][0]['anchors']=[dict(x_mm=100,y_mm=200,diameter_mm=18)]
        a=build(j)['job']['equipment'][0]['anchors'][0]
        self.assertEqual((a['x_mm'],a['y_mm']),(600,100))
    def test_spacing_and_bends(self):
        for span in (200,6500,1898,2100,6900,315.2):
            xs=pitch_positions(0,span,300)
            self.assertEqual((xs[0],xs[-1]),(0,span));self.assertLessEqual(max(b-a for a,b in zip(xs,xs[1:])),300.0001)
        _,length=fillet([(0,0,0),(100,0,0),(100,100,0)],20)
        self.assertAlmostEqual(length,160+10*math.pi)
        for m in self.models.values():
            for b in m['bars']:
                bends(b);self.assertLessEqual(max(b.chord_errors),.0100001)
        with self.assertRaisesRegex(ValueError,'radius too large'):path_geometry([(0,0,0),(10,0,0),(10,10,0)],20)
    def test_clash_and_anchorage_stock(self):
        self.assertAlmostEqual(segdist(*map(np.array,[(0,0,0),(100,0,0),(50,-50,3),(50,50,3)])),3)
        j=job('flat_slab_DRAFT')
        j['reinforcement'].append(dict(mark='CLASH',shape='explicit',role='local',diameter_mm=13,grade='SD345',path_mm=[[100,100,76.5],[1000,100,76.5]]))
        self.assertEqual(check(build(j),'bar_interference')['status'],'FAIL')
        j=job('flat_slab_DRAFT');j['detailing']['stock_length_mm']=100
        self.assertEqual(check(build(j),'stock_length')['status'],'FAIL')
        j=job('flat_slab_DRAFT');j['reinforcement'][0]['ends']={'start':{'required_development_mm':10000,'critical_offset_from_tangent_mm':0,'measurement':'terminal_straight','source':'test'}}
        self.assertEqual(check(build(j),'development_length')['status'],'FAIL')
        j=job('flat_slab_DRAFT');j['equipment'][0]['anchors']=[dict(x_mm=80,y_mm=10,diameter_mm=18,embedment_mm=350)]
        # X bar y=510, anchor center y=510, through top/bottom mat.
        self.assertEqual(check(build(j),'anchor_interference')['status'],'FAIL')
    def test_outline(self):
        pts=outline(2400,1050,[(300,700,500),(1700,2100,500)])
        self.assertEqual(len(pts),12)
        self.assertAlmostEqual(abs(sum(a*d-b*c for (a,b),(c,d) in zip(pts,pts[1:]+pts[:1])))/2,2920000)
    def test_layouts_and_arc_dimensions(self):
        with tempfile.TemporaryDirectory() as folder:
            for n,m in self.models.items():
                p=Path(folder)/(n+'.dxf')
                render(m,p,'FR',ROOT/'templates/SS_A3_mm.dxf')
                c=audit(p);d=ezdxf.readfile(p)
                man=json.loads(p.with_suffix('.tables.json').read_text())
                self.assertEqual(man['dxf_sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
                n_cross=sum(a['shape']=='geta_cross' for a in m['schedule'])
                self.assertEqual(len(d.layouts),3+math.ceil(n_cross/2)+math.ceil((len(m['schedule'])-n_cross)/2))
                self.assertFalse(d.modelspace().query('INSERT'))
                for layout in man['layouts']:
                    l=d.layouts.get(layout['name']);vp=next(v for v in l.query('VIEWPORT') if v.dxf.id>1)
                    self.assertAlmostEqual(vp.dxf.view_height/vp.dxf.height,layout['scale'])
                    self.assertTrue(vp.dxf.flags & 16384)
                    ins=l.query('INSERT')[0];self.assertEqual(ins.dxf.xscale,1)
                for t in man['tables']:
                    self.assertTrue(set(t['handles'])<={e.dxf.handle for e in d.layouts.get(t['layout'])})
                for e in d.modelspace().query('DIMENSION'):self.assertGreater(e.get_measurement(),0)
                if n=='Grid':
                    self.assertEqual(sum(e.dxf.text=='BESS-2-2' for e in d.modelspace().query('TEXT')),2)
                arcs=sum(len([s for s in next(b for b in m['bars'] if b.mark==a['mark']).segments if s['kind']=='arc']) for a in m['schedule'])
                self.assertEqual(c.get('ARC',0),arcs);self.assertEqual(c.get('ARC_DIMENSION',0),arcs)
                for a in d.modelspace().query('ARC_DIMENSION'):
                    u=a.dxf.defpoint2-a.dxf.defpoint4;v=a.dxf.defpoint3-a.dxf.defpoint4
                    self.assertAlmostEqual(u.magnitude,v.magnitude,5)
                    self.assertAlmostEqual(u.magnitude,26,5)
                    self.assertAlmostEqual(u.angle_between(v),math.pi/2,5)
    def test_separate_and_solids(self):
        with tempfile.TemporaryDirectory() as folder:
            m=self.models['Hidaka'];p=Path(folder)/'model.dxf'
            for sheet in ('F','R'):
                render(m,p,sheet);d=ezdxf.readfile(p);audit(p)
                if sheet=='R':
                    self.assertFalse(d.modelspace().query('HATCH'))
                    self.assertFalse({'FND-GL','FND-FROST','FND-STONE','FND-BLIND','FND-EQUIP'} & {e.dxf.layer for e in d.modelspace()})
                else:self.assertEqual({e.dxf.pattern_name for e in d.modelspace().query('HATCH')},{'DOTS','GRAVEL'})
            for enabled in (True,False):
                j=job();j['include_rebar']=enabled;render3d(j,m,p);c=audit(p)
                self.assertEqual(c.get('MESH',0),len(m['bars']) if enabled else 0)
                self.assertEqual(c['3DSOLID'],10)
    def test_cli_atomic_and_physical_export(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'result';a=args(EX/'flat_slab_DRAFT.json',p);a.mode='2d'
            report=run(a)
            model=json.loads((p/'09_Physical_model.json').read_text())
            self.assertEqual(len(model['bars']),report['physical_bar_count'])
            with (p/'04_Bar_schedule.csv').open(encoding='utf-8-sig') as f:
                self.assertAlmostEqual(sum(float(r['weight_kg']) for r in csv.DictReader(f)),report['total_rebar_kg'],4)
            with self.assertRaises(FileExistsError):run(a)
            invalid=args(OLD/'Hidaka.json',Path(folder)/'failed')
            with self.assertRaisesRegex(ValueError,'screen FAIL'):run(invalid)
            self.assertFalse(Path(invalid.output).exists())
if __name__=='__main__':unittest.main()
