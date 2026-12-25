"""CLI for offline drafting. Creates new output directories only."""
import argparse,csv,json,sys,shutil,tempfile
from pathlib import Path
from dataclasses import asdict
import ezdxf
from inputs import load_job
from core.model import build,fillet
from core.quantities import quantities,bends
from drawing.render import render
from drawing.cad import render3d,render_bar_details

def audit(path):
    d=ezdxf.readfile(path);a=d.audit()
    if a.errors or a.fixes:raise RuntimeError(f"DXF audit failed {path.name}: {len(a.errors)} errors, {len(a.fixes)} repairs: {[(x.code,x.message) for x in (a.errors+a.fixes)][:3]}")
    counts={}
    for e in d.modelspace():counts[e.dxftype()]=counts.get(e.dxftype(),0)+1
    if d.units!=4:raise RuntimeError("DXF units not mm")
    return counts

def summary(job,m):
    return {"status":"DRAFT — NOT FOR CONSTRUCTION","drawing_units":"mm","project":job.get("project"),"foundation_type":job["geometry"]["type"],"base_length_mm":m["L"],"base_width_mm":m["B"],"base_thickness_mm":m["T"],"geta_count":len(m["concrete"])-1,"physical_bar_count":len(m["bars"]),"base_concrete_m3":m["concrete"][0].vol,"geta_concrete_m3":sum(b.vol for b in m["concrete"][1:]),"total_concrete_m3":sum(b.vol for b in m["concrete"]),"blinding_m3":sum(b.vol for b in m["sub"] if b.kind=="blinding"),"stone_m3":sum(b.vol for b in m["sub"] if b.kind=="stone"),"total_rebar_kg":round(sum(a["weight_kg"] for a in m["schedule"]),5),"warnings":m["warnings"]+job.get("reference_notes",[]),"schedule":m["schedule"]}

def run(args):
    p=Path(args.input).resolve();job=load_job(p,args.extension);m=build(job);report=summary(m['job'],m)
    report['quantities']=quantities(m)
    report['configuration']=m['job']['foundation_configuration']
    report['rule_profile']=m['rule_profile']
    report['checks']=m['checks']
    report['screen_failures']=sum(c['status']=='FAIL' for c in m['checks'])
    report['unverified_checks']=sum(c['status']=='NOT_CHECKED' for c in m['checks'])
    report['bends']={a["mark"]:bends(next(b for b in m["bars"] if b.mark==a["mark"])) for a in m["schedule"]}
    report['warnings']+=['Check all cut planes, projected overlaps, cover and letter sizes. Model is not structurally verified.']
    if not m['bars']:report['total_rebar_kg']=None
    if args.no_3d_bars:job['include_rebar']=False
    if m['bars']:
        report['centreline_kg']=sum(b.mass*b.length/1000 for b in m['bars'])
        report['schedule_minus_centreline_kg']=report['total_rebar_kg']-report['centreline_kg']
    if job.get('drawing_id')=='FD-HDK':
        report['reference_only_C04_kg']=601.0994
        report['warnings'].append('C04 reference 601.0994 kg. This trial cage is illustrative and does not reproduce C04. Do not order steel.')
    if args.validate:return report
    if report['screen_failures'] and not args.allow_invalid_draft:
        raise ValueError('Detailing screen FAIL. Run --validate for evidence; only use --allow-invalid-draft for explicit review of failed trial geometry.')
    out=Path(args.output).resolve()
    if out.exists():raise FileExistsError(f"Output folder exists; choose a NEW path: {out}")
    out.parent.mkdir(parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix=".fnd-",dir=out.parent))
    try:
        files={}
        if args.mode!='3d':
            sets={'foundation':[('01_Foundation','F')],'rebar':[('02_Reinforcement','R')]}
            outputs=sets.get(args.mode,[('01_Foundation','F'),('02_Reinforcement','R')])
            if args.mode not in sets and args.sheets!='separate':
                outputs=(outputs if args.sheets=='both' else [])+[('00_Combined','FR')]
            for stem,k in outputs:
                name=stem+'.dxf'
                report['plot_scale']=render(m,temp/name,k,args.template)
                files[name]=audit(temp/name)
            if args.details and args.mode!='foundation' and render_bar_details(job,m,temp/"02b_Bar_Details.dxf",args.template):files["02b_Bar_Details.dxf"]=audit(temp/"02b_Bar_Details.dxf")
        if args.mode in ("all","3d"):
            name="03_Model_3D.dxf";render3d(job,m,temp/name,args.template);files[name]=audit(temp/name)
        report["dxf_entity_counts"]=files
        report["paper_layouts"]={}
        for name in files:
            d=ezdxf.readfile(temp/name)
            report["paper_layouts"][name]=[{"name":l.name,"entities":len(l),"viewports":len(l.query("VIEWPORT"))} for l in d.layouts if l.name!='Model']
        fields=["mark","role","shape","diameter_mm","grade","centerline_radius_mm","centerline_mm","cut_length_mm","length_source","count","unit_mass_kg_m","weight_kg"]
        with (temp/"04_Bar_schedule.csv").open("w",encoding="utf-8-sig",newline="") as f:
            wr=csv.DictWriter(f,fieldnames=fields);wr.writeheader();wr.writerows(m["schedule"])
        with (temp/"05_Bar_shapes.csv").open("w",encoding="utf-8-sig",newline="") as f:
            wr=csv.writer(f);wr.writerow(["mark","role","straight_tangent_mm","arc_angle_length_mm","bend_centerline_radius_mm","inside_diameter_mm","centreline_mm","cut_length_mm","length_source"])
            for a in m["schedule"]:
                b=next(b for b in m["bars"] if b.mark==a["mark"])
                lines,arcs=bends(b)
                wr.writerow([b.mark,b.role,json.dumps(lines),json.dumps(arcs),b.radius,2*b.radius-b.dia if arcs else None,b.length,a['cut_length_mm'],a['length_source']])
        with (temp/"06_Bar_inventory.csv").open("w",encoding="utf-8-sig",newline="") as f:
            wr=csv.writer(f);wr.writerow(["mark","instance","role","diameter_mm","centreline_mm","theoretical_xyz_vertices_mm","exact_segments_json"])
            for b in m["bars"]:wr.writerow([b.mark,b.id,b.role,b.dia,b.length,json.dumps(b.vertices),json.dumps(b.segments)])
        (temp/"07_Job_snapshot.json").write_text(json.dumps(job,ensure_ascii=False,indent=2),encoding="utf-8")
        physical={k:[asdict(b) for b in m[k]] for k in ('concrete','sub','equipment','bars')}
        physical.update(configuration=report['configuration'],rule_profile=m['rule_profile'],units='mm',status=report['status'],schedule=m['schedule'])
        (temp/"09_Physical_model.json").write_text(json.dumps(physical,ensure_ascii=False,indent=2),encoding="utf-8")
        (temp/"08_Verification_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        temp.rename(out)
    except BaseException:
        shutil.rmtree(temp,ignore_errors=True);raise
    return report

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input",required=True,help="JSON or legacy XLSX")
    ap.add_argument("--extension",help="JSON for new inputs when using legacy Excel")
    ap.add_argument("--output",default="outputs/trial",help="New output directory")
    ap.add_argument("--template",help="Optional approved empty modelspace DXF, mm (copy, never modified)")
    ap.add_argument("--mode",choices=["all","2d","3d","foundation","rebar"],default="all")
    ap.add_argument("--validate",action="store_true",help="Check geometry and print summary only")
    ap.add_argument('--sheets',choices=['combined','separate','both'],default='combined')
    ap.add_argument('--no-3d-bars',action='store_true')
    ap.add_argument('--allow-invalid-draft',action='store_true',help='Export failed geometry for review only; never construction')
    ap.add_argument('--details',action='store_true')
    args=ap.parse_args()
    try:
        r=run(args);print(json.dumps(r,ensure_ascii=False,indent=2))
        if args.validate and r["screen_failures"]:return 2
    except Exception as e:print(f"FAILED — {e}",file=sys.stderr);return 1
    return 0
if __name__=="__main__":raise SystemExit(main())
