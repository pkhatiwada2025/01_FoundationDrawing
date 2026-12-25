# Local acceptance procedure

The offline DXFs use scale-specific, non-annotative model text and native linear dimensions. Their fixed sizes are calculated from paper sizes. True AutoCAD annotation contexts are a separate experimental step. No Windows CAD binary, plot or .NET assembly has been verified in this environment.

1. Open a copy of 00_Combined.dxf. Check INSUNITS = 4. Set STYLE to inspect FND-JP and DIMSTYLE to inspect FND-MM-60. If the font is unrecognized, assign the installed horizontal MS P Gothic typeface, then REGENALL. Check Japanese, ×, ①, ², ³ and decimal labels. Confirm the current dimension style of the selected entity, not just the active drawing default.
2. Inspect both layouts. The scaled frame is in model space inside the locked viewport. Select A3 landscape, Layout 1:1, full bleed 420 × 297 mm where available and company PC3/CTB. Confirm device margins, visible grid marks, section headings, narrow dimension intervals, solid arrows, hatch density and company logo. A 6100 mm dimension at 1:60 measures 101.67 mm on paper. The supplemental details have a separate scale. Do not scale geometry to adjust text.
3. Verify the X stations, group association, opposite viewing directions, overlapping projections, near/far rails, expansion space, plan and elevation leader targets. Confirm datum and frost interpretation. FH is optional and has a provisional gray style. Inspect the physical cage in 3D, plus independent calculations. Review material specifications, cover, quantities, per-mark dimensions and all warnings.
4. Save a new DWG manually or use the optional converter below. Retain the original DXF. Reopen the new DWG, run AUDIT on a copy, plot, and compare to the original reference. Record differences before changing the template.

## Experimental COM conversion

Use a single idle full desktop AutoCAD session. Run in the package root after installing base dependencies. The adapter opens a disposable copy, checks the document path and units, runs Regen, saves to a new file and closes only its own copy. Existing destinations are rejected. The automation channel uses the default registered AutoCAD.Application. If unavailable in Civil 3D, use manual SAVEAS. Avoid commands or other open dialogs during conversion.

    .\.venv\Scripts\python.exe -m pip install -r requirements-autocad.txt
    .\.venv\Scripts\python.exe -m backends.autocad samples\Hidaka\00_Combined.dxf outputs\HDK01.dwg
    .\.venv\Scripts\python.exe -m backends.autocad templates\SS_A3_mm.dxf outputs\SS_A3.dwt

Optional --native-tables converts the generated line/text grids on a scratch copy using the paired .tables.json manifest. It requires the original DXF hash and entity handles. Check table heights, suppression of header rows and font before accepting. If unsupported, omit the flag and retain editable lines and text. No live active drawing is used as a target.

## Experimental native annotation

Only test on an isolated copy of a primary 2D drawing. The C# project assumes an AutoCAD 2027 installation and a matching Windows .NET SDK. Confirm the local framework, assembly paths and trusted loading policy before compiling. It is optional. Do not lower security settings. Do not use on a live project.

    dotnet build native\FD.csproj -c Release -p:AutoCADDir="C:\Program Files\Autodesk\AutoCAD 2027"

Use NETLOAD for the approved local build of FD.dll and run FDANNOTATE in the copied drawing. Enter the original scale denominator, e.g. 60. The command attempts to associate eligible model text, dimensions and leaders with the original scale. It excludes the static frame block, skips unsupported entities and does not save. It does not create a complete family of verified annotative styles. Test the new scale in a duplicate viewport with OBJECTSCALE, add a second context, match viewport and annotation scales, check ANNOALLVISIBLE off, then compare plotted text and arrows at both scales. Verify dimension text size and leader landing locations. A successful load alone is insufficient. Discard the copy if sizing changes or an entity disappears. Frame, schematic graphics and tables will not reflow interactively. Regenerate for a different scale until these checks pass.
