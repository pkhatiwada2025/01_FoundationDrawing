# Windows AutoCAD 2027 / Civil 3D 2027 acceptance checklist

**Not tested in desktop Windows AutoCAD in this release.** The offline engine has produced and re-read DXF, checked A3 model/paper scale, entity integrity and external preview renders. The following must be accepted on your machine before approving the CAD template.

## A. Open a copied DXF and verify drawing geometry

1. Open a copy of `samples\Hidaka\00_Combined.dxf`. INSUNITS=4 (millimetres). Model geometry is 1:1, with intentionally separated sheet regions. Measure 6100 × 2400 in both foundation and rebar regions. Select paper layout 01_基礎図, 02_配筋図, 03_加工図_01 etc. The frame, title and tabular text are in paper space, viewport locked; do not scale physical model geometry.
2. In STYLE inspect FND-JP. We pass the supplied font file name (default msgothic.ttc), no forced @ face. The original screenshot showed font warning; if needed, select the installed **horizontal** MS Pゴシック or approved Japanese face, confirm no missing glyphs, then REGENALL. Check selected dimension's actual text style with DIMSTYLE (not only current style). Verify standard/legacy Legend visually; it appeared @MS Pゴシック in screenshot but exported DXF stored calibri.ttf, so do not assume an exact font match.
3. On layout set Plot Area = Layout, A3 landscape, 1:1 paper units, company plot device/PC3/CTB and valid margins. A 6100 mm dimension at 1:60 = 101.6667 mm on paper. Confirm text heights, lineweights, GL/frost/FH colors, hatch density, title, revision, arrows/landing and table readable text. Separate detail viewport scales are locked and may be 1:10–1:75 or another selected denominator. Preview substitute Noto CJK is not a native AutoCAD plot.
4. Inspect 03_Model_3D.dxf in isometric view. Freeze equipment/concrete as needed to inspect meshes. Verify actual visual placement of bars, mesh count, levels and support geometry. User can toggle 3D bars via CLI; solid boundaries remain. Check all actual station cuts, near projection (blue dashed), true circular dots (nominal idealization), manufacturer anchor/footprint and approved structural material/detailing independently.
5. Repeat on Grid (two equipment rows visible in side section), Otaru and Flat. Compare reference: reference drawings and new trial reinforcement differ, so geometry/appearance review is distinct from bar quantity approval.

## B. Native table / DWG converter, optional

Start one idle full AutoCAD desktop session; use a new scratch copy only. In the package directory:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-autocad.txt
.\.venv\Scripts\python.exe -m backends.autocad samples\Hidaka\00_Combined.dxf outputs\HDK_B02.dwg --native-tables
```

The converter confirms clean mm DXF, compares the .tables.json hash and entity handles/layouts, opens a disposable copy, uses layout.Block.AddTable to replace each paper-space grid, then Regen and SaveAs a new DWG. It checks for unexpected source entities and never modifies the input or an unrelated active drawing. COM calls are unverified locally; failures abort conversion and leave original DXF intact. If COM is unsupported in Civil 3D or native tables fail, omit `--native-tables` or manually SAVEAS the DXF. Inspect table entity type (TABLE), selected layout ownership, header/title suppression, row/column heights, alignment, fonts and long labels. Native TABLE editing must be demonstrated before passing B02-03.

For a clean company seed, use the provided blank-mm template with placeholder paper-space frame:

```powershell
.\.venv\Scripts\python.exe -m backends.autocad templates\SS_A3_mm.dxf outputs\SS_A3_B02.dwt
```

Reopen DWG/DWT; AUDIT a disposable copy, review plot and compare with original. Calibrate sheet geometry, title fields, margins/CTB and table style once approved. Do not apply the original reference's invalid dictionary handles (Beta-01 already avoided copying them).

## C. Native annotative styles / context verification (experimental)

Offline DXF uses scale-specific non-annotative styles with fixed paper-height derived from actual denominator. It does not claim true AutoCAD annotation-scale behavior or resize/reflow across different scales. Until verified, regenerate for a changed viewport scale.

Preferred acceptance workflow on a copied drawing:
- In STYLE and DIMSTYLE, create approved **annotative** Japanese text and dimension styles with standard paper heights and arrows; set matching annotation scale. Create annotative MLEADERSTYLE matching landing/dogleg and office text. Confirm text is horizontal and intended dimension overrides are preserved.
- Select only entities in one model region/view scale; apply approved styles and annotation context. Do not bulk apply a 1:60 context to other details (e.g. 1:10). Set viewport annotation scale, add a second test scale via OBJECTSCALE, verify text height/arrow size/leader gap at both scales, ANNOALLVISIBLE off and correct plot. Frame, tables and paper-space text are not annotative because they are already paper mm.
- Compare with fresh offline output before committing any changes; if annotation conversion scales objects incorrectly, discard scratch copy.

Optional C# experiment: `native/FD.csproj` references AutoCAD 2027 assemblies and assumes a matching local Windows .NET SDK. Confirm your actual local paths/framework and trusted-loading procedure. Use only on an isolated copy. Do not lower security settings.

```powershell
dotnet build native\FD.csproj -c Release -p:AutoCADDir="C:\Program Files\Autodesk\AutoCAD 2027"
```

After building locally, NETLOAD approved FD.dll, run FDANNOTATE, enter the **selected region** denominator and select eligible model entities from one region only. It attempts context association and rejects mixed dimension styles; does not save, does not guarantee a complete style conversion or correct rescaling. We did not compile it or run it in AutoCAD. If the experiment fails, use the manual style workflow above and regenerate rather than accepting corrupt annotation. B02-15 remains partial until plot verification.

## D. Engineering acceptance before actual use

Check source conditions (maker footprint, bolt embedment, support bearing, levels, frost/snow, loads), structural design and reinforcement/anchorage requirements approved outside drawer (Chat 04), material assumptions, actual cage assembly and placing tolerances, stock/fabrication conventions, independent quantities and design approval. Check 08_Verification_report.json. NOT_CHECKED is an open item. A successful DXF audit or PASS_SCREEN is not structural approval; never use draft output to order steel or release for construction.
