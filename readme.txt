20251201
Trying to check whether this is working or not.
================================================================================
          MODULAR AUTOCAD AUTOMATION - MAT FOUNDATION & REBAR
================================================================================

1. OVERVIEW
--------------------------------------------------------------------------------
This project automates the drafting of Concrete Mat Foundations (Raft) and 
Rebar Detailing using Python and AutoCAD (ActiveX/COM).

It uses a "Data-Driven" approach where all geometry, layers, and text are 
defined in an Excel input file. The Python code reads this data, calculates 
engineering logic (independent of AutoCAD), and then instructs AutoCAD to draw.

2. ARCHITECTURE (THE 7-MODULE SYSTEM)
--------------------------------------------------------------------------------
The code is split into layers to separate "Engineering Math" from "Drawing Lines".

[1] Input Layer:
    - config_schema.py:  
      Reads 'Foundation_Input_new.xlsx'. Maps Excel columns to strict Python 
      Data Classes. Ensures type safety (e.g., converts CSV strings to lists).

[2] Logic Layer (The Brain):
    - structural_components.py: 
      Defines physical objects (e.g., ConcreteRect, RebarUBar). 
      These classes know their own geometry (width, height, bend radius).
      *Future Expansion:* Add .get_weight() here for Estimation.

    - layout_logic.py: 
      Pure math. Calculates spacing, "safe zones" between Geta beams, and 
      coordinate arrays. No AutoCAD dependencies here.

[3] Control Layer (The Managers):
    - assemblers_concrete.py: 
      Orchestrates the Civil Drawings (Plan, Front, Side). 
      Decides WHERE to draw titles, dimensions, and leaders.

    - assemblers_rebar.py: 
      Orchestrates Rebar Drawings. Loops through Geta positions to generate 
      complex rebar cages and gap-filling logic.

[4] Output Layer (The Hands):
    - drawing_backend.py: 
      The only file that talks to AutoCAD. Contains generic functions:
      draw_line, draw_text, draw_grouped_dimensions. 
      It handles Layer mapping automatically.

[5] Execution:
    - main.py: 
      The entry point. Initializes COM, loads config, and runs the assemblers.

3. HOW TO RUN
--------------------------------------------------------------------------------
1. Close any active commands in AutoCAD.
2. Ensure 'Foundation_Input_new.xlsx' is in this folder.
3. Run the script:
   > python main.py

4. INPUT FILE GUIDE (Excel)
--------------------------------------------------------------------------------
- FOUNDATION_GEOMETRY: Define physical sizes (L, B, T) and Geta positions.
- LAYERS: Map English Keys (e.g., 'BASE') to Japanese AutoCAD Layer Names.
- REBAR: Set Cover, Diameter, and Max Spacing.
- GENERAL: Toggle Hatches/Dims on or off.

5. COMMON TASKS & MODIFICATIONS
--------------------------------------------------------------------------------
[Task: Change a Layer Name]
  - Do NOT edit Python code. 
  - Open Excel > 'LAYERS' sheet > Edit 'LayerNameJP'.

[Task: Adjust Rebar Spacing Logic]
  - Open 'layout_logic.py'.
  - Modify 'calculate_rebar_spacing' function.

[Task: Add a New View (e.g., Section B-B)]
  - Create a new function in 'assemblers_concrete.py'.
  - Call self.draw.draw_entity(...) using components.

[Task: Estimation / Bill of Materials]
  - In 'main.py', after assemblers run, you can access the list of 
    created components and sum their lengths.

6. TROUBLESHOOTING
--------------------------------------------------------------------------------
- "Call Rejected by Callee": AutoCAD is busy (e.g., editing text). Press Esc 
  in AutoCAD and retry.
- "NameError": Check imports. Ensure new classes are imported in assemblers.
- "Excel Permission Denied": Close the Excel file before running the script.