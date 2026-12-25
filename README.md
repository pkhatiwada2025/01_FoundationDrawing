# Foundation Drawer V4.0 Beta-02

**基礎図自動作成（検討用・施工不可）** — engineering review release, 25 December 2026

Beta-02 extends Beta-01's modular Python system. It generates full-size 2D geometry, paper-space layouts, shared 3D concrete/equipment/rebar geometry, exact centreline schedules and bending diagrams. It is not a structural design program or a fabrication/ordering system. All outputs are marked draft; a geometric screen is not engineering approval.

## 1. Review before installing

Open `samples/Hidaka/01_Foundation.png`, `02_Reinforcement.png` and the three `03_Bending_*.png` previews. In AutoCAD, open `00_Combined.dxf` and switch between the foundation, reinforcement and bending layouts. Each region is drawn at 1:1 in model space; the A3 frame, title block, attributes and tables are in paper space. The 3D DXF is separate; its origin is the physical foundation datum.

Four fixtures are provided:

| Type | Sample directory | Editable input |
| --- | --- | --- |
| A — flat slab (ベタ基礎) | Flat | `Foundation_Input_Beta02_A_Flat.xlsx` |
| B — one full-length rail set (標準ゲタ) | Otaru | `Foundation_Input_Beta02_B_Otaru.xlsx` |
| C — multiple regular equipment/rail rows | Grid | `Foundation_Input_Beta02_C_Grid.xlsx` |
| D — mixed independent rail groups | Hidaka | `Foundation_Input_Beta02_D_Hidaka.xlsx` |

Each equivalent JSON is in `examples/`. The Hidaka and Otaru concrete geometry benchmarks are retained, but **their reinforcement is deliberately revised illustrative geometry**, not the approved existing drawing's cage. Do not order steel from the sample schedules.

## 2. Install next to Beta-01

This ZIP has a new root folder, `FoundationDrawer_V4_Beta02`. Extract directly under the V4 Git worktree; leave Beta-01, legacy files and the worktree's `.git` pointer alone. No commit, push, tag, deletion or change to your existing repository was performed. Inspect the ZIP and keep company reference inputs/outputs only in authorized storage. The included `.gitignore` excludes outputs, sample DWGs/DXFs and local environments by default; check your company's policy before tracking examples or company logo/template data.

Open PowerShell:

```powershell
Set-Location C:\Work_Pramod\00_MyCodes\01_FoundationDrawing_V4
git branch --show-current
git status --short
Set-Location .\FoundationDrawer_V4_Beta02
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py --input examples\Foundation_Input_Beta02_D_Hidaka.xlsx --validate
.\.venv\Scripts\python.exe main.py --input examples\Foundation_Input_Beta02_D_Hidaka.xlsx --output outputs\Hidaka01
```

Use a new output folder for every run. `RunTrial.ps1` executes tests and generates a new timestamped Hidaka case (subject to your local script execution policy). The CLI and DXF generation do not require AutoCAD.

## 3. Other commands

```powershell
.\.venv\Scripts\python.exe main.py --input examples\Foundation_Input_Beta02_B_Otaru.xlsx --output outputs\Otaru01
.\.venv\Scripts\python.exe main.py --input examples\Grid.json --output outputs\Grid01 --sheets both
.\.venv\Scripts\python.exe main.py --input examples\flat_slab_DRAFT.json --output outputs\Flat01
.\.venv\Scripts\python.exe main.py --input examples\Hidaka.json --output outputs\HDK3D --mode 3d --no-3d-bars
.\.venv\Scripts\python.exe main.py --input examples\Legacy.xlsx --extension examples\legacy_extension_DRAFT.json --validate
```

- Default `--mode all`: combined 2D + separate 3D. Modes: `all`, `2d`, `3d`, `foundation`, `rebar`. `--sheets separate` or `both` creates optional separate foundation/rebar outputs. Bending layouts are included in the rebar/combined DXF; `--details` additionally exports a standalone detail DXF.
- `--validate` runs model checks without drawing, prints evidence and exits 2 if a screen has a definite FAIL. Normal generation refuses definite screen failures. `--allow-invalid-draft` is explicitly for reviewing failed trial geometry, never to issue a drawing. Missing engineering inputs remain NOT_CHECKED and are not equivalent to a PASS.
- `--template templates\SS_A3_mm.dxf` uses a clean mm seed; model space must be empty. Default creates a fresh DXF. Actual company DWT, CTB, PC3 and annotate contexts require local AutoCAD acceptance. See `docs/WindowsCAD.md`.

## 4. Editing inputs

Copy the closest configuration workbook to a new local project file; change typed inputs in columns D onward, keep field keys in B and descriptions in C. Each equipment, independent geta group or bar mark is a separate column. For standard B/C, set repeat row parameters rather than defining groups individually. Blank optional values are omitted. No formulas in these input forms; the Python engine is the calculation authority. `json:` prefix is used for advanced arrays in cells. The first two reinforcement families in A/B/C use regular pitch-driven distributions; some geta and Hidaka positions are deliberately explicit to avoid the observed clashes. Resizing requires reviewing sections, explicit positions, cover and cage relationships.

See `docs/InputGuide.md` and `docs/PrototypeFields.md` for data definitions, geometry coordinate convention, rule settings and migration. The original B01 keyed workbook and reference JSON are preserved under `examples/reference_beta01` (the old `Foundation_Input_V4.xlsx` is also retained). Legacy workbook inputs require the JSON extension; old ambiguous REBAR values are deliberately not inferred.

## 5. Output contract

| File | Purpose |
| --- | --- |
| 00_Combined.dxf | 1:1 model regions and separate A3 foundation/rebar/bending layouts |
| 01_Foundation.dxf / 02_Reinforcement.dxf | Optional separate 2D outputs |
| 02b_Bar_Details.dxf | Optional standalone bending review layouts |
| 03_Model_3D.dxf | ACIS box solids and nominal-diameter faceted bar meshes |
| *.tables.json | Hash-matched manifest of editable fallback table geometry; optional Windows TABLE converter |
| 04_Bar_schedule.csv | Mark, role, length source, per-mark count and mass |
| 05_Bar_shapes.csv | Exact tangent line and true arc lengths, radius and aggregate length |
| 06_Bar_inventory.csv | Physical instance ID, role, vertices and exact segments |
| 07_Job_snapshot.json | Raw reusable input snapshot; no normalized/repeated equipment arrays |
| 08_Verification_report.json | Rule profile hash, checks, warnings, quantities, DXF entity/layout inventory |
| 09_Physical_model.json | Shared resolved model (box extents, bar exact primitives and sampled coordinates) |
| PNG previews | Offline A3 rendering with substitute Japanese font; 3D schematic from shared physical model |

## 6. Module map and next development

```
inputs.py -> core/layout.py -> core/model.py
                                  |-> core/rules.py + core/validation.py
                                  |-> core/quantities.py
                                  |-> drawing/{views,rebar,details,tables,sheet,render,cad}.py
                                  |-> 09_Physical_model.json
main.py -> audit, atomic export, review reports
backends/autocad.py + native/ -> optional Windows-only CAD finishing
```

- `standards/rebar_rules_v0.1.json`: versioned provisional detailing rules; change through a new revision/file, not by editing the historical profile in place.
- `tests/test_v4.py`: independent geometry/quantity benchmark, input parity, explicit failures, legacy regression and DXF/3D integrity.
- `docs/Coverage.md`: B02-01–16 and B01 limitations. `docs/Benchmarks.md`: independent quantities and differences; `docs/WindowsCAD.md`: local CAD acceptance.
- `tools/preview_samples.py`: optional offline preview generator, requires additional `pymupdf` and `matplotlib`. `tools/build_workbooks.mjs`: reproducible authoring utility for the editable input workbooks (optional authoring environment; `@oai/artifact-tool`); Node is not required for normal execution.

Chat 04 remains authoritative for design steel, actions, anchorage critical sections and structural sufficiency. The next integration should exchange approved dimensions, design bar families, role, required anchorage, source, revision and status, not regenerate assumed structural specifications. MCP and calculation-sheet orchestration are future work.
