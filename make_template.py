"""Create a new blank DXF with the frame block definition but a paper-space placeholder frame."""
from drawing.cad import init
from drawing.sheet import Sheet
from pathlib import Path
def create(path):
    if path.exists():raise FileExistsError(path)
    d,ds=init({},60)
    sheet=Sheet(d,ds,60,{},0,'SS-A3')
    sheet.frame('基礎図',1)
    d.modelspace().delete_all_entities()
    d.layouts.delete('Layout1')
    d.saveas(path)
if __name__=='__main__':create(Path('templates/SS_A3_mm.dxf'))
