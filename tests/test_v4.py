import unittest, tempfile, math, json
from pathlib import Path
from copy import deepcopy
import ezdxf
from core.model import build, fillet, pitch_positions
from core.quantities import quantities, bends
from inputs import load_job
from main import audit
from drawing.render import render
from drawing.views import outline
from drawing.cad import render3d
ROOT=Path(__file__).resolve().parents[1]
EX=ROOT/'examples'
def job(n='Hidaka'):return load_job(EX/(n+'.json'))

class TestV4(unittest.TestCase):
    def test_hidaka(self):
        m=build(job());q=quantities(m)
        self.assertEqual(len(m['concrete']),5)
        for key,value in zip(('base_m3','geta_m3','blinding_m3','stone_m3','base_form_m2','geta_form_m2'),(15.372,2.24,.732,2.196,17.85,12.8)):
            self.assertAlmostEqual(q[key],value)
        self.assertEqual([a['count'] for a in m['schedule']],[26,42,32,8,8,8])
        self.assertAlmostEqual(sum(b.length*.995/1000 for b in m['bars']),q['steel_kg'])
        self.assertNotAlmostEqual(q['steel_kg'],601.099,3)
    def test_c04_reference_only(self):
        rows=[(6925,18),(3225,42),(3469,40),(4685,8),(1285,8),(1235,20),(6925,8),(3225,24)]
        self.assertAlmostEqual(sum(n*l for l,n in rows)*.995/1000,601.0994)
    def test_otaru(self):
        j=job('Otaru');m=build(j)
        self.assertEqual([a['count'] for a in m['schedule']],[32,48,48,16])
        self.assertAlmostEqual(quantities(m)['steel_kg'],828.11064)
        self.assertAlmostEqual(sum(b.vol for b in m['concrete']),29.4)
        self.assertTrue(any('differs' in x for x in m['warnings']))
        j['geometry']['width_mm']=4100
        with self.assertRaisesRegex(ValueError,'locked'):build(j)
    def test_grid(self):
        m=build(job('Grid'))
        self.assertEqual((m['L'],m['B'],len(m['equipment'])),(9000,3800,8))
        self.assertEqual(quantities(m)['geta_m3'],0)
    def test_excel(self):
        j=load_job(EX/'Foundation_Input_V4.xlsx')
        self.assertEqual(j,job())
        j['geometry']['base_thickness_mm']=1100
        self.assertAlmostEqual(quantities(build(j))['base_m3'],16.104)
        j['geometry']['width_mm']=None
        with self.assertRaises(ValueError):build(j)
    def test_legacy(self):
        m=build(load_job(EX/'Legacy.xlsx',EX/'legacy_extension_DRAFT.json'))
        self.assertEqual((m['L'],m['B'],m['T']),(6600,3600,300))
    def test_invalid(self):
        for k,v in [('x_mm',8500),('height_mm',0),('clear_mm',-1),('axis','Z'),('count',0)]:
            j=job();j['geometry']['groups'][0][k]=v
            with self.assertRaises(ValueError):build(j)
        j=job();j['equipment'][2]['x_mm']=1750
        with self.assertRaises(ValueError):build(j)
    def test_y_geta(self):
        j=job();g=j['geometry'];g['groups']=g['groups'][:1]
        g['groups'][0].update(x_mm=500,y_mm=0,length_mm=2400,axis='Y')
        j['equipment']=[];j['reinforcement']=j['reinforcement'][:4]
        m=build(j)
        self.assertEqual(m['concrete'][1].L,400)
        self.assertEqual(m['concrete'][1].B,2400)
        self.assertAlmostEqual(quantities(m)['geta_m3'],.96)
    def test_anchor_rotation(self):
        j=job();j['equipment'][0]['anchors']=[dict(x_mm=100,y_mm=200,diameter_mm=18)]
        m=build(j);a=m['job']['equipment'][0]['anchors'][0]
        self.assertEqual((a['x_mm'],a['y_mm']),(600,100))
    def test_spacing(self):
        for span in (200,6500,1898,2100,6900,315.2):
            xs=pitch_positions(0,span,300)
            self.assertEqual((xs[0],xs[-1]),(0,span))
            self.assertAlmostEqual(xs[1],span-xs[-2])
            self.assertLessEqual(max(b-a for a,b in zip(xs,xs[1:])),300.0001)
    def test_bends(self):
        _,length=fillet([(0,0,0),(100,0,0),(100,100,0)],20)
        self.assertAlmostEqual(length,160+10*math.pi)
        for b in build(job())['bars']:bends(b)
    def test_outline(self):
        pts=outline(2400,1050,[(300,700,500),(1700,2100,500)])
        self.assertEqual(len(pts),12)
        self.assertAlmostEqual(abs(sum(a*d-b*c for (a,b),(c,d) in zip(pts,pts[1:]+pts[:1])))/2,2920000)
    def test_sheets(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ('Hidaka','Grid','Otaru','flat_slab_DRAFT'):
                m=build(job(name))
                for sheet in ('F','R','FR'):
                    p=Path(folder)/(sheet+'.dxf')
                    render(m,p,sheet,ROOT/'templates/SS_A3_mm.dxf')
                    c=audit(p);d=ezdxf.readfile(p)
                    self.assertGreater(c['DIMENSION'],0)
                    self.assertEqual(len(d.layouts),len(sheet)+1)
                    for e in d.modelspace().query('DIMENSION'):self.assertGreater(e.get_measurement(),0)
                    if sheet=='R':
                        self.assertFalse(d.modelspace().query('HATCH'))
                        self.assertFalse({'FND-GL','FND-FROST','FND-STONE','FND-BLIND','FND-EQUIP'} & {e.dxf.layer for e in d.modelspace()})
                    else:
                        self.assertEqual({e.dxf.pattern_name for e in d.modelspace().query('HATCH')},{'DOTS','GRAVEL'})
                    if sheet=='FR':self.assertEqual(c['INSERT'],2)
    def test_solids(self):
        with tempfile.TemporaryDirectory() as folder:
            j=job();m=build(j);p=Path(folder)/'model.dxf'
            for enabled in (True,False):
                j['include_rebar']=enabled
                render3d(j,m,p);c=audit(p)
                self.assertEqual(c.get('MESH',0),len(m['bars']) if enabled else 0)
                self.assertEqual(c['3DSOLID'],10)
