# Job specification field guide (legacy-compatible fields; see InputGuide.md for Beta-02 additions)
All geometry mm; weight kg; unit mass kg/m; volumes m³. Copy an example JSON. No comments inside JSON. Origin is slab lower-left underside: X along long direction, Y across, Z up. Previous standalone battery drawer had a different axis convention.

## Geometry
| Field | Meaning |
|---|---|
| geometry.type | geta with one or more longitudinal raised beams; flat with geta [] |
| length_mm / width_mm / base_thickness_mm | Structural slab X length, Y width, Z thickness; not equipment |
| geta[].offset_y_mm | Distance from slab Y=0 to **near edge of geta**, not centres or equipment spacing |
| geta[].width_mm / height_mm | Geta width along Y and height above base top; full length in legacy input |
| base_top_above_gl_mm | Slab top relative to GL (positive above ground). GL Z=T−value |
| blinding_mm / stone_mm | Thickness below structural slab, separate materials |
| freezing_depth_mm | Positive distance downward from GL, not depth below slab |
| equipment[].id | Equipment name/mark |
| length_mm/width_mm/height_mm | Equipment X/Y/Z dimensions, not geta |
| mass_kg | Manufacturer stated mass, reporting only |
| anchors[].x_mm/y_mm/diameter_mm | Plan anchors relative to equipment lower-left, not foundation origin |

## Reinforcement
Only enter approved detailing or label provisional. Clear cover to bar surface where named clear cover. For drawing centreline offsets calculate clear cover = centreline offset − nominal diameter/2, after verifying definition. z_from_bottom_mm, z_from_top_mm, z_above_base_top_mm and foot_z_from_base_bottom_mm are **centreline elevations**, not clear cover. bend_centerline_radius_mm is centreline radius, not inside or outside radius. Legs and feet are theoretical straight intersection/end distances. No automated anchorage or minimum bend radius chosen.

| Field | Meaning |
|---|---|
| mark | Unique S1 etc; instances same centreline length |
| diameter_mm, grade, unit_mass_kg_m | Approved nominal size, grade and unit mass. VERIFY placeholder not approval |
| distribution.pitch_mm | Maximum centre-to-centre spacing, unrelated to equipment/geta |
| distribution.start_offset_mm/end_offset_mm | Centreline position from domain ends; omit to use side clear cover + dia/2 |
| distribution.positions_mm | Explicit increasing centreline coordinates; optional max pitch check |
| distribution.minimum_center_spacing_mm | Optional min centre spacing, NOT clear spacing |
| end_clear_cover_mm | Clear cover at bar ends |
| side_clear_cover_mm | Clear cover at distribution edge or geta side |
| top_clear_cover_mm | Clear cover from top of geta to bar surface |
| reference_cut_length_mm/reference_count | Entered reference schedule values, not auto-inferred |
| reference_detail_sha256 | QA fingerprint of ref geometry AND reinforcement; must match when using entered cuts |
| bend_centerline_radius_mm | Actual centreline bend radius; > dia/2 for bent path; 0 for straight |
| variants | Physical sets/levels, not drawing views |

### Supported shape families
- slab_straight / slab_u: axis X or Y. Distribution orthogonal to bar direction. Each variant z_from_bottom_mm or z_from_top_mm. U requires leg_mm and leg_direction up/down. One bar per position per variant.
- geta_cross: transverse inverted U with outward feet, one per longitudinal X position per geta; side_clear_cover_mm, top_clear_cover_mm, end_clear_cover_mm, foot_z_from_base_bottom_mm, foot_mm. No geta family for flat. Feet outside slab rejected.
- geta_longitudinal: two bars per geta per variant, one each side; side_clear_cover_mm, end_clear_cover_mm, variants z_above_base_top_mm and optional equal leg_mm/leg_direction. Different lengths need separate marks.
- explicit: path_mm = array of [X,Y,Z] theoretical vertices; translations_mm = array of XYZ vectors for repeats. Supplemental detail supports axis-planar paths; complex shapes require manual detail.

Spacing: full nominal pitch internally + symmetric residuals, exact endpoints. Span <= pitch: single interval (one bar if zero span). Geometry only; verify code-required spacing and arrangement.

