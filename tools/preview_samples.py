"""Optional offline PNG review utility, not a substitute for actual AutoCAD plot.
pip install pymupdf matplotlib. Pass a local Japanese font folder if needed.
"""
import argparse,json
from pathlib import Path
import ezdxf
from ezdxf.addons.drawing import Frontend,RenderContext,config,pymupdf,layout
from ezdxf.fonts import fonts
def run(folder,font_dir=None,font=None):
    d=ezdxf.readfile(folder/'00_Combined.dxf')
    if font_dir:fonts.font_manager.scan_folder(font_dir)
    if font:
        for s in d.styles:s.dxf.font=font
    for l in d.layouts:
        if l.name=='Model':continue
        b=pymupdf.PyMuPdfBackend()
        Frontend(RenderContext(d),b,config=config.Configuration(background_policy=config.BackgroundPolicy.WHITE,color_policy=config.ColorPolicy.COLOR,lineweight_scaling=.8)).draw_layout(l)
        name={'01_基礎図':'01_Foundation','02_配筋図':'02_Reinforcement'}.get(l.name,'03_Bending_'+l.name[-2:])
        (folder/(name+'.png')).write_bytes(b.get_pixmap_bytes(layout.Page(420,297,layout.Units.mm),dpi=147))
    # Use physical model only for translucent 3D review. The actual DXF has native
    # ACIS boxes and faceted meshes; this preview is not a rendering of AutoCAD.
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    m=json.loads((folder/'09_Physical_model.json').read_text())
    fig=plt.figure(figsize=(12,7),dpi=150)
    ax=fig.add_subplot(projection='3d')
    for kind,color,alpha in [('concrete','#53687a',.07),('sub','#9ba1a4',.06),('equipment','#d7aa77',.05)]:
        for q in m[kind]:
            x,y,z=q['x'],q['y'],q['z'];X,Y,Z=x+q['L'],y+q['B'],z+q['H']
            vs=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
            fs=[[vs[i] for i in face] for face in [(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]]
            ax.add_collection3d(Poly3DCollection(fs,facecolor=color,edgecolor=color,alpha=alpha,linewidth=.65))
            for a,b in [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]:
                xs,ys,zs=zip(vs[a],vs[b]);ax.plot(xs,ys,zs,color=color,alpha=.65,lw=.7)
    for r in m['bars']:
        xs,ys,zs=zip(*r['points']);ax.plot(xs,ys,zs,color={'assembly':'#245a9a','support':'#38845a'}.get(r['role'],'#bd4141'),lw=.65,alpha=.85)
    base=m['concrete'][0]
    zlo=min(q['z'] for q in m['concrete']+m['sub']);zhi=max(q['z']+q['H'] for q in m['concrete']+m['equipment'])
    ax.set_xlim(0,base['L']);ax.set_ylim(0,base['B']);ax.set_zlim(zlo,zhi)
    ax.set_box_aspect((base['L'],base['B'],zhi-zlo));ax.view_init(elev=25,azim=-61)
    ax.set_xlabel('X (mm)');ax.set_ylabel('Y (mm)');ax.set_zlabel('Z (mm)')
    ax.set_title('Shared physical geometry — Type '+m['configuration']+'\nTRIAL — NOT FOR CONSTRUCTION OR PROCUREMENT',fontsize=12)
    fig.tight_layout();fig.savefig(folder/'03_Schematic_3D.png',bbox_inches='tight');plt.close(fig)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);p.add_argument('--font-dir',type=Path);p.add_argument('--font');a=p.parse_args();run(a.folder,a.font_dir,a.font)
