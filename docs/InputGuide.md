# Input guide — Beta-02

Use one copied workbook per design case. All lengths in mm, masses kg, stress N/mm². No Excel formulas accepted to avoid cached/stale calculations. The JSON inputs use schema_version=4; Beta-02 adds keys without invalidating Beta-01 data. The sample fixtures are trial detailing, not approved templates.

| Sheet | What to edit | Record structure |
|---|---|---|
| 01_PROJECT | Project, drawing ID, revision, site, Fc, mix, snow, approvers; draft status remains | Single column D |
| 02_FOUNDATION | A–D, foundation/equipment sizing mode, length/width/thickness, GL/FH, subbase, freeze; repeat rail settings for B/C | Single column D |
| 03_EQUIPMENT | ID, L/B/H, normalized XY, rows/cols, spacing, rotation, group, mass, anchor data | One equipment definition per column |
| 04_GETA | Independent rectangular rail groups (Type D); blank for A/B/C presets | One group per column |
| 05_REBAR | Mark, role, shape, dia, material, layer offsets, distribution, bends, optional paths | One family per column |
| 06_RULES | Profile file/ID, trial cover/parallel spacing/stock length | Single column D |
| 07_CAD | Scale, text/font, leader mode, hatches, dots, style overrides | Single column D |
| 08_OUTPUT | Cut X stations, 3D rebar switch, title overrides | Single column D |

Input cells are amber. Do not change the field-key cells. Copy an entire existing record column to append equipment/groups/bar families. Leave unused cells blank; remove a whole record's values to delete it. Use TRUE/FALSE Excel booleans rather than text for flags. To enter advanced objects/arrays, prefix valid JSON with `json:`, e.g. `json:[3250,570]` for X cuts. Use JSON examples to edit complex data. Advanced JSON cell values may extend beyond the visible width; select the cell and inspect the formula bar. No formulas in the typed input view; Python handles design geometry deterministically.

## Coordinates and A–D

Origin is the lower-left underside of the base slab. X = length, Y = width, Z positive upward. Base occupies [0,L] × [0,B] × [0,T]; GL = T - base_top_above_gl_mm. FH is optional and signed above GL (not implicitly equal to GL). Blinding and stone lie below the structural base. Confirm level conventions and design requirements separately.

| Configuration | Main input | Meaning |
|---|---|---|
| A (flat) | `type=flat`, no rail_rows, no independent groups | One base slab |
| B (regular single equipment row) | `type=geta`, rail_rows.row_count=1; X/Y axis, transverse start, width, height, rails_per_row, clear gap | Full-length rail set; optional start/end offsets |
| C (regular multiple rows) | As B, row_count ≥ 2, row_pitch_mm | Each row contains an independently generated set of rails; no shared/overlapping rails |
| D (custom mixed groups) | `type=geta`; 04_GETA, each with id, axis, x/y, length along axis, width across axis, height, count and clear gap | Individual length, location, level and spacing, e.g. Hidaka G1/G2 |

`mode=foundation`/custom uses explicit plan size. `mode=equipment` takes the maximum equipment envelope positive edge plus margin_x/y; negative edge allowance is represented by the starting coordinates. The user still supplies thickness, rail geometry, supports and engineering conditions. Not a load-bearing optimization. If changing type, start with that type's workbook and transfer edited values; do not leave contradictory group and rail settings populated.

Equipment is an orthogonal envelope, not a manufacturer block. x_mm/y_mm are the rotated normalized lower-left corner. Rotation is 0/90/180/270 degrees. Row repeats in +Y and column repeats in +X. Anchors are pre-rotation local coordinates in an optional JSON list, e.g. `json:[{"x_mm":100,"y_mm":200,"diameter_mm":18,"embedment_mm":350}]`. Embedment, if provided, is a screening proxy only. Reserved space is display-only and excluded from anchor checks. Use group ID for assigned supporting rails. Support footprint, bearing loads and anchor edge distances remain manual checks.

## Reinforcement entry

Roles: structural, assembly, support, side, shear, local, unclassified. The role separates inventory and weight; it is not a structural analysis model. The `structural_role_kg` subtotal includes only role=structural. All provided physical steel is included in total weight, while assembly/support must not be used to claim design reinforcement area. Chat 04 must provide appropriate calculation classifications.

| Shape | Key inputs |
| --- | --- |
| slab_straight | Axis, side/end clear cover, distribution, one or more centreline elevations from top OR bottom |
| slab_u | Same as straight + tangent bend radius or inside diameter and leg length/direction per elevation variant; leg length is from virtual corner, not fabrication tangent |
| geta_cross | Group ID, distribution along rail, end/side/top cover, foot length, foot centreline Z from slab bottom, inside diameter or radius |
| geta_longitudinal | Group, side/end clear cover and variants of Z above base top, optional end legs |
| explicit | XYZ path and optional translations, e.g. `json:[[200,200,100],[200,200,300]]`; bend radius if bent |

Two common elevation variants are exposed in Excel. For additional variants, add the appropriate `variants.2.` key row or use JSON; do not leave gaps in list indexes. Each mark must correspond to congruent geometry. Different lengths/shapes require distinct marks. `enabled=FALSE` deliberately excludes a family (example disabled assembly in Hidaka); this is not approval to omit reinforcement. Side/vertical/local/support bars use explicit paths, not automatic structural prescriptions.

Distribution:
- Regular: enter pitch_mm, optional start/end offsets; if omitted, defaults use clear cover plus nominal radius. Endpoints included and residual gaps adjusted symmetrically; pitch is a maximum. Alternatively count specifies equidistant points.
- Explicit: enter `json:[...]` in distribution.positions_mm, in increasing mm along the family distribution axis from member start. Optional pitch validates max internal and end gaps. Explicit positions do not resize automatically. For a new span clear the explicit list and enter a pitch/offset, then check clashes. Set the maximum pitch only if it is the intended design input; the fixture's value is not an approved structural requirement.
- Upper/lower mat elevations are independent: bottom X and Y are vertically offset by one nominal diameter in the samples, as are top X and Y. Do not confuse overall concrete face cover with the centreline depth. A physical clash screen permits nominal tangency and evaluates parallel spacing against the explicit trial value; it is not a steel placing or vibration certification.
- Optional `envelope_diameter_mm` expands the interference/cover screen (nominal physical mesh still uses diameter_mm); verify actual rib geometry and placing tolerances.
- Bends: provide `inside_bend_diameter_mm` or `bend_centerline_radius_mm`; if both, they must agree. Relation R=(inside_D+d)/2. A true arc replaces trimmed tangent segments. `05_Bar_shapes.csv` records tangent-to-tangent straight and arc length; aggregate centreline equals sum exactly. Nonplanar paths are included in 3D/CSV and explicitly marked for manual detail. 180° reversals and closed hoops are not automatically supported. 
- `ends` optional JSON check: `json:{"start":{"hook_type":"ordinary","required_development_mm":520,"critical_offset_from_tangent_mm":0,"measurement":"terminal_straight","source":"engineer-approved design reference"}}`. No generic automatic hooked anchorage equivalence is inferred. This example illustrates the field format, **not an approved required length**. The user supplies the critical datum relative to the terminal tangent. If omitted, development is NOT_CHECKED. No automatic laps. 
- `stock_length_mm`: enter approved supplier stock length globally or per family; exceeding fails the screen. Null is NOT_CHECKED. Profile sample 12,000 mm is only a demonstration input.
- Historical B01 reference cut-length overrides are preserved but hash-locked to original geometry/rebar; they are explicitly labeled in CSV/report. When redesigning do not use old overrides as calculated fabrication lengths. Remove old reference values and lock only after making a new engineering revision; do not hash merely to bypass a check.

## Drawing scale and scope

Full-size regions in model space are spatially separated; do not snap across regions as though they were one physical coordinate system. The 3D DXF and 09 model provide original coordinates. Paper title block, revision, notes, equipment/quantity schedules are at 1:1 mm. Individual viewport scales are locked. Native LINE/DIMENSION/MLEADER/ARC_DIMENSION exports are editable; generated grid table can be postprocessed to native TABLE in Windows. See local acceptance guide. 

A3 view layout currently supports at most two distinct interior X cuts and four equipment specification tables. Cut points in samples are intentionally placed at representative transverse bars; near-but-not-cut transverse lines are dashed blue with indicated projection range (configurable). True cut dots are nominal circular symbols, not an oblique bar/plane solid intersection. Overviews are not separated top/bottom plans. Fabrication layouts paginate and group shapes by scale. Rebar overview shows first 15 schedule marks and references CSV/details beyond that; first nine family cover notes. Arbitrary cut directions/sections, hole/sleeve diagrams, real component blocks, hidden-line solver, native annotative template and full fabrication QA remain open.
