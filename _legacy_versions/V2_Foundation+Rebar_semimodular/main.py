#main.py


import time
import pythoncom
import traceback
from config_loader import load_excel_parameters
from drawing_engine import AcadTool
import foundation_drawer as fd
import rebar_drawer as rd

def main():
    pythoncom.CoInitialize()
    try:
        # 1. Load Data
        config = load_excel_parameters()
        geo = config['geo']
        
        # 2. Init Tool
        tool = AcadTool(config)
        tool.setup_layers()

        # 3. Calculate Origins
        plan_org = (config['gen']['Origin_X'], config['gen']['Origin_Y'])
        front_org = (plan_org[0], plan_org[1] + geo['dist_y'])
        side_org = (plan_org[0] + geo['dist_x'], plan_org[1] + geo['dist_y'])

        # ==========================================
        # PHASE 1: FOUNDATION DRAWING
        # ==========================================
        draw_foundation = True # Toggle flag if you want
        if draw_foundation:
            fd.draw_plan_view(tool, geo, plan_org)
            front_ents = fd.draw_front_view(tool, geo, front_org)
            side_ents = fd.draw_side_view(tool, geo, side_org)

            # Hatching
            if config['gen']['DO_HATCH']:
                time.sleep(0.5)
                for ent_dict in [front_ents, side_ents]:
                    tool.safe_hatch(ent_dict.get('STONE'), 'STONE')
                    tool.safe_hatch(ent_dict.get('LEVELLING'), 'LEVELLING')

        # ==========================================
        # PHASE 2: REBAR DRAWING
        # ==========================================
        draw_rebar = True # Toggle flag
        if draw_rebar:
            y_off = config['rebar']['REBAR_DRAWING_OFFSET']
            # Shift origins up/down for rebar sheet
            rd.draw_plan_view_rebar(tool, geo, (plan_org[0], plan_org[1] + y_off))
            rd.draw_front_view_rebar(tool, geo, (front_org[0], front_org[1] + y_off))
            rd.draw_side_view_rebar(tool, geo, (side_org[0], side_org[1] + y_off))

        # Finalize
        time.sleep(0.5)
        try: tool.acad.doc.SendCommand("._ZOOM _E \n")
        except: pass
        print("✅ Automation Complete.")

    except Exception as e:
        print(f"❌ Fatal Error: {e}")
        traceback.print_exc()
    finally:
        pythoncom.CoUninitialize()

if __name__ == "__main__":
    main()