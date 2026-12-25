# Foundation Drawer V4.0 Beta-01

Engineering review build • Windows 64-bit Python 3.12 • millimetres • 25 December 2026

**検討用・施工不可**. Use the demonstration drawings to evaluate CAD output. No foundation capacity, detailing compliance, embedment, anchorage, frost protection or fabrication approval is performed. Read docs/Benchmarks.md before using any schedule. The generated geometry is independent of any active AutoCAD drawing.

## First review without installation

1. Open samples/Hidaka/01_Foundation.png and 02_Reinforcement.png. These are offline DXF renders using Noto Sans CJK JP as a substitute. Inspect 00_Combined.dxf in AutoCAD via the 01_基礎図 and 02_配筋図 layouts.
2. Open 03_Model_3D.dxf separately in an isometric view. Freeze FND-CONC and FND-EQUIP to see the mesh bars. The dashed expansion envelope is a display solid in 3D.
3. Check the 08_Verification_report.json warnings next to the schedule and the coverage matrix in docs/Coverage.md. The Hidaka trial cage differs from C04. Otaru's reference cuts differ from the computed centreline lengths.

## Install alongside legacy

Extract the ZIP so that the new directory is directly under your V4 worktree. Keep the existing root scripts, .git file and legacy main worktree intact. Check that the target subdirectory does not already exist. These commands assume PowerShell in the worktree.

    Set-Location C:\Work_Pramod\00_MyCodes\01_FoundationDrawing_V4
    git branch --show-current
    git status --short
    Set-Location .\FoundationDrawer_V4
    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m unittest discover -s tests -v
    .\.venv\Scripts\python.exe main.py --input examples\Foundation_Input_V4.xlsx --validate
    .\.venv\Scripts\python.exe main.py --input examples\Foundation_Input_V4.xlsx --output outputs\Hidaka01 --sheets both --details

RunTrial.ps1 runs the tests and makes a timestamped trial after installation if local script policy permits. Use the explicit commands otherwise. Each run requires a new output directory. No need to start AutoCAD for generation. Use the V4 subfolder as current directory for all commands. Verify feature/v4-foundation-drawer before staging. No commits, tags or pushes are included. This package contains company data, including logo geometry, a legacy workbook and reference inputs. Use approved storage. Review files individually before staging and keep samples and local files out of Git.

## Other runs

    .\.venv\Scripts\python.exe main.py --input examples\Otaru.json --mode 2d --sheets combined --output outputs\Otaru01
    .\.venv\Scripts\python.exe main.py --input examples\Grid.json --mode 3d --no-3d-bars --output outputs\Grid01
    .\.venv\Scripts\python.exe main.py --input examples\Legacy.xlsx --extension examples\legacy_extension_DRAFT.json --template templates\SS_A3_mm.dxf --output outputs\Legacy01
    .\.venv\Scripts\python.exe main.py --input examples\flat_slab_DRAFT.json --mode foundation --output outputs\Flat01

Modes are all, 2d, foundation, rebar, 3d. Sheets are separate (default), combined or both. --details adds a supplemental actual-size centreline review DXF to runs that include rebar. --validate checks model data only. Run generation for sheet capacity checks. Use a blank mm DXF for --template. It must have empty model space. Keep the supplied template's reserved block names and use the supplied seed first. Native DWG and annotative steps are in docs/WindowsCAD.md.

## Editing a job

Copy examples/Foundation_Input_V4.xlsx to local/ or start from a JSON example. Edit column C on Project, Groups, Equipment, Bars and CAD. Keep keys in B, order adjacent indexes from zero and enter direct values only. Do not add formulas. Excel and Hidaka.json are equivalent inputs. A different shape or more families is easiest to define in JSON. The workbook is a typed input form, and the Python engine computes all outputs. Numeric fields require real numbers. Enter booleans as TRUE/FALSE. After editing, close Excel, validate and generate a fresh revision. Never infer an approved detail from a sample.

- Origin is the lower left underside of the slab. X and Y increase in plan. Z is positive upward. GL = slab thickness minus base_top_above_gl_mm. Optional geometry.fh_above_gl_mm is a signed separate FH relative to GL. Omit it if unknown. Snow and frost inputs must be confirmed for each site.
- geometry.type = flat or geta. mode = foundation or custom for explicit dimensions, equipment for bounding plan from equipment coordinates plus positive-end margin_x_mm and margin_y_mm. Lower margins follow the origin offsets. Thickness, levels and supports remain explicit. A reserved space contributes to the envelope. This is preliminary geometric sizing only.
- Each geometry.groups entry has id, axis X or Y, x_mm, y_mm, length_mm along axis, width_mm across it, height_mm, count and clear_mm. Members repeat in the positive transverse direction. Contact/overlap between members is rejected. Use nonoverlapping rectangular members only. Legacy geta offsets are near edges.
- equipment uses x_mm, y_mm after orthogonal rotation about the local footprint and normalization to its bounding corner. Local anchors use pre-rotation x_mm, y_mm and diameter_mm. Set group for support association, rows/cols and gap_x_mm/gap_y_mm for repeats. z_mm overrides top elevation. Check actual bearing rails, load paths, vendor tolerances, all anchor edges and penetrations independently. No anchor solids. Expansion spaces must be marked reserved. Only envelopes in this beta.
- sections contains one or two distinct X distances inside the slab. Select actual critical stations and inspect whether transverse bars lie on those planes. The sample A-A/B-B locations are drafting choices. Orthographic views collapse depth. Intersections are symbolized by circles even on oblique portions. Inspect group alignment and hidden lines manually.
- Bars use explicit sizes, mass per metre and centrelines. See docs/PrototypeFields.md for the retained bar fields. For geta_cross and geta_longitudinal, set group to restrict a family. Distributions measure from the group start. Assign different marks to distinct shapes or lengths. Marks default to S1... if omitted. A changed reference fixture requires clearing reference locks and all reference cuts/counts before independent review. Do not regenerate the hash merely to suppress an error.
- cad.scale is a fixed denominator. Remove it to enable automatic selection with minimum_scale. cad.offset, dim_text and arrow are in paper mm. cad.dots controls section circles. cad.text maps exact Japanese strings to display overrides. cad.layers maps FND layer names to [ACI, lineweight in hundredths of mm]. cad.hatches uses blinding, stone and optional blinding_scale, stone_scale. include_rebar controls 3D meshes only. Legacy extension legacy_scale converts selected old dimension settings from model mm. Legacy REBAR values and reversed concrete note keys are deliberately excluded.
- Sheets support six bar marks, two X sections and four specification tables. Larger cases require manual splitting. Outputs are regenerated from inputs. Manual CAD edits are not imported back. The table manifest links to one unmodified DXF only.

## Source map

main.py handles generation, audit and atomic publication. inputs.py reads workbooks and JSON. core/layout.py resolves arrangements. core/model.py constructs the physical inventory and applies geometry checks. core/quantities.py calculates quantities and bend reconciliation. drawing/{sheet,views,rebar,tables,render,cad}.py handle sheet placement, views, details, tables, output and DXF primitives respectively. backends/autocad.py and native/ are optional Windows-only tools. standards/frame.json holds extracted frame and logo primitives. make_template.py builds a fresh seed and refuses to overwrite one. style_audit.py inventories a DXF. tests/test_v4.py covers the offline cases.
