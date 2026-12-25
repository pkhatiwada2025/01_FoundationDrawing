# Evidence and open engineering decisions

## Hidaka C03 and C04, 2026-10-29

C03 PDF and the six-layout DXF are the main presentation references. The original DXF defines DWG Standard with MS PGothic, text 100, arrow 75, offset 50 and gap 30 in model units. 570 ordinary model dimensions use that style, 23 Standard and 21 Standard_Equipments. There are also 37 arc dimensions. Model hatch counts are 12 DOTS, 12 GRAVEL and 22 SOLID. Standard layers include GL 7, frost 8, equipment 23 and D13 1. The screenshot shows a warning at msgothic.ttc and Legend uses @MS Pゴシック. The beta requests horizontal MS PGothic.ttf and uses its own scale-based dimension styles with decimal support. Native font matching is open.

All 545 in-memory reference audit fixes were INVALID_OWNER_HANDLE (202), including invalid dictionary references. No original was saved. Only 411 frame/brand line, polyline and circle primitives from layout 03 were extracted. Title fields were rebuilt to avoid copying approval names. No unreviewed civil objects or source dictionary were transferred. Generated files undergo fresh readback and an audit requiring zero errors and zero repairs.

C03 transverse chains are 300+400+1000+400+300 and 425+400+750+400+425. Longitudinal zones are 1100+500+4500. The independent checks assume full perimeter formwork and no subbase extension.

| Measure | Independent calculation | Result |
|---|---|---:|
| Slab | 6.1 × 2.4 × 1.05 | 15.372 m³ |
| Geta | 2 × (1.1 + 4.5) × 0.4 × 0.5 | 2.240 m³ |
| Blinding | 14.64 × 0.05 | 0.732 m³ |
| Stone | 14.64 × 0.15 | 2.196 m³ |
| Slab forms | 2 × (6.1 + 2.4) × 1.05 | 17.850 m² |
| Geta forms | 4 × (1.1 + 0.4 + 4.5 + 0.4) × 0.5 | 12.800 m² |

The PDF shows 2.19 m³ stone. Ordinary rounding to two decimals gives 2.20. Keep three decimals until the company confirms truncation. DXF table block *T193 gives H=1000 for geta formwork. The PDF, section dimensions and area support H=500, used here. The trial uses illustrative support and bar elevations, no structural verification.

C04 table block *T538 contains repeated marks. Retain all eight rows when reconciling the source. (6.925×18 + 3.225×42 + 3.469×40 + 4.685×8 + 1.285×8 + 1.235×20 + 6.925×8 + 3.225×24) × 0.995 = 601.0994 kg. This is a reference arithmetic test. The beta sample uses 124 illustrative bars in six families, 497.3001 kg by centreline. Its -103.7993 kg difference does not represent a saving or permissible omission. Replace the sample cage before procurement.

## Otaru PowerX, supplied draft sheets

7 × 4 × 0.75 + 2 × 7 × 0.6 × 1 = 29.4 m³. The entered 32, 48, 48 and 16 bars and reference cuts 7925, 4925, 4569 and 7685 mm give 828.11064 kg at 0.995 kg/m. The generated centrelines give 811.15063 kg. Reference cut lengths drive the Otaru schedule only. The discrepancy is unresolved. Confirm whether dimensions extend to tangency, inside, outside or theoretical intersections, and confirm bend allowance, extensions, laps and rounding. The beta uses 1:60 to fit its arrangement. Original 1:50 sheet fit remains open.

## Checks beyond these examples

Grid uses 2 rows × 4 units with gaps and margins. The derived slab is 9.0 × 3.8 m. Flat and Legacy are separate smoke tests. No project-specific Mukawa or Koga design has been assumed. The model samples containment along discretized bends. It does not certify clear cover throughout bends, minimum spacing, bar clashes or structural compliance. Arc lengths use centreline R × angle in radians. Straight lengths deduct tangent setbacks. Check supplied bar masses and grade conventions independently.
