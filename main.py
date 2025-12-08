#main.py

# ==========================================
#  FOUNDATION AUTOMATION TOOL
#  Copyright (c) 2025 [Pramod Khatiwada]
#  Developed for [Smart Solar Corporation Japan]
#  All Rights Reserved.
# ==========================================
 
import sys
import time
import pythoncom
import traceback

# Import the Modular Framework
from config_schema import load_config_from_excel
from drawing_backend import AutocadBackend
from assemblers_concrete import ConcreteAssembler
from assemblers_rebar import RebarAssembler
def main():
    # 1. COM Initialization (Required for pyautocad to talk to AutoCAD)
    pythoncom.CoInitialize()
    print("🚀 Starting Modular AutoCAD Automation...")

    try:
        # ---------------------------------------------------------
        # STEP 1: LOAD CONFIGURATION (The Blueprint)
        # ---------------------------------------------------------
        # This reads the Excel file and creates the safe Python objects.
        # If columns change in Excel, only fix 'config_schema.py'.
        config = load_config_from_excel("Foundation_Input_new.xlsx")
        
        # ---------------------------------------------------------
        # STEP 2: INITIALIZE ENGINE (The Worker)
        # ---------------------------------------------------------
        # The backend knows how to draw Lines, Polylines, Text, and Dims.
        # It creates layers based on the Excel 'LAYERS' sheet.
        backend = AutocadBackend(config)
        backend.setup_layers()

        # ---------------------------------------------------------
        # STEP 3: EXECUTE CONCRETE PHASE (Civil Drawings)
        # ---------------------------------------------------------
        # The Assembler calculates geometry using 'structural_components'
        # and tells the backend what to draw.
        concrete_manager = ConcreteAssembler(config, backend)
        concrete_manager.run_all()

        # ---------------------------------------------------------
        # STEP 4: EXECUTE REBAR PHASE (Detailing)
        # ---------------------------------------------------------
        # This uses 'layout_logic' to calculate spacing and gaps (Geta).
        # It is completely independent of the concrete drawing code.
        rebar_manager = RebarAssembler(config, backend)
        rebar_manager.run_all()

        # ---------------------------------------------------------
        # STEP 5: FINALIZE
        # ---------------------------------------------------------
        print("✨ Finalizing Drawing...")
        time.sleep(0.5)
        
        # Zoom Extents to show the result
        try: 
            backend.acad.doc.SendCommand("._ZOOM _E \n")
        except: 
            pass

        print("✅ Automation Job Complete.")

    except Exception as e:
        print("\n❌ FATAL ERROR DURING EXECUTION:")
        print(f"   {e}")
        print("\n--- Technical Traceback ---")
        traceback.print_exc()
        
    finally:
        # Clean up memory
        pythoncom.CoUninitialize()

if __name__ == "__main__":
    main()
    
    


