# Beta-02 benchmark verification

## Reference sources and decisions

Reviewed: original legacy Python/Excel archive, Beta-01 code/output/coverage, Hidaka C03 PDF and C03–C08 DXF dated 2026-10-29, Otaru PowerX foundation and rebar PDFs dated 2026-01-30, supplied AutoCAD text/dimension and bar-detail screenshots, and Foundation Reinforcement Detailing Standard V0.1. Historical Beta-01 extracted settings and reference disagreements are retained in `Beta01_Benchmarks.md`. No supplied originals were modified. The source DXF was not inserted into the generated CAD database; the previously reviewed frame geometry is stored in the template master.

Hidaka primary transverse chains: 425+400+750+400+425 and 300+400+1000+400+300. Longitudinal 1100+500+4500. Otaru supplementary 7000×4000, bottom 750, full-length 600×1000 rails at Y=450 and 2950. Hidaka GL ACI 7/13 lineweight; matching source concrete ACI 8/35, D13 red, blinding and gravel hatches. FH is optional; a reliable FH-specific color was not established from the supplied source, provisional ACI 8. Japanese font selection must be confirmed locally. No @ vertical face forced. Preserve supplied PDF look as target, not an exact pixel/sheet replica.

### Independent quantities

Concrete V=L×B×H; full perimeter formwork (excludes top/bottom and assumes no connection deductions) A=2(L+B)H. Subbase footprints equal slab footprint. These are geometric measures, not verified construction methods or material purchasing allowances.

| Case | Type | Base m³ | Geta m³ | Total structural concrete m³ | Blinding m³ | Stone m³ | Base forms m² | Geta forms m² | Trial bars | Trial steel kg |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Flat | A | 6.000 | 0.000 | 6.000 | 0.750 | 2.250 | 6.400 | 0.000 | 71 | 254.213 |
| Otaru | B | 21.000 | 8.400 | 29.400 | 1.400 | 4.200 | 16.500 | 30.400 | 166 | 749.211 |
| Grid | C | 17.100 | 5.040 | 22.140 | 1.710 | 5.130 | 12.800 | 29.920 | 280 | 966.343 |
| Hidaka | D | 15.372 | 2.240 | 17.612 | 0.732 | 2.196 | 17.850 | 12.800 | 140 | 412.355 |

Hidaka: base 6.1×2.4×1.05=15.372, rails 2×(4.5+1.1)×0.4×0.5=2.240. The reference C03 stone 2.19 m³ reflects a source discrepancy versus 2.196 (ordinary two-digit rounding 2.20); preserve three decimals until company convention is approved. Geta formwork note H=1000 in a reference DXF block conflicts with the actual H=500 dimensions and area; use geometric H=500.

Grid: eight 2×1.4 m envelopes across 4 columns and 2 rows, 0.2 m and 0.6 m gaps plus end margins, giving 9.0×3.8 m plan. Four 9×0.35×0.4 m rails. 500 mm slab thickness is a trial feature for the demonstrator, not a design recommendation.

### Independent steel arithmetic

For a 90° bend with nominal diameter 13 and provisional inside diameter 39: centreline R=(39+13)/2=26 mm. Each theoretical straight corner loses 2R and gains πR/2, correction c=−11.1593 mm. Arc length 40.8407 mm. All revised benchmark cages use geometric centreline, grade SD345 trial nominal mass 0.995 kg/m, no allowance for splices/stock waste or unapproved rounding.

Example Hidaka B1: theoretical horizontal 6100−2(70+6.5)=5947 mm; 180 mm virtual corner legs. Two bends: 5947+2×180+2c=6284.6814 mm × 22 × 0.995/1000 = 137.5717 kg. Cross bar G1C: top CL 1473.5, foot CL 525, span 247, theoretical foot 120: 2×120 + 2×948.5 + 247 + 4c = 2339.3628 mm. Two rail copies, 20 cross positions per rail -> 40 physical instances. Full independent tests use known dimensions/count/length for every mark in each case, without using the model's fillet path computation.

| Benchmark steel basis | Hidaka | Otaru |
|---|---:|---:|
| Reference drawing schedule (as entered) | 601.0994 kg | 828.1106 kg |
| Beta-01 physical geometry, nominal mass | 497.3001 kg | 811.1506 kg |
| Beta-02 physical geometry, nominal mass | 412.3550 kg | 749.2108 kg |
| Beta-01 detected interfering pairs | 214 | 336 |
| Beta-02 detected interfering pairs | 0 | 0 |

These are **different illustrative cages**, not an optimization or reduction approved by structural design. C04 reference arithmetic includes all eight entries, including repeated bar marks: (6.925×18 + 3.225×42 + 3.469×40 + 4.685×8 + 1.285×8 + 1.235×20 + 6.925×8 + 3.225×24)×0.995=601.0994 kg. Otaru reference cutting lengths do not reconcile with generated centerlines in B01 (difference 16.9600 kg); the reference-cut override is retained only in the archived B01 input, not carried into active B02 fixtures. Do not use reference masses as structural approval or steel savings.

## Detail rule and geometry screens

Trial rule master explicitly records source: Foundation Reinforcement Detailing Standard V0.1 and MLIT 公共建築工事標準仕様書（建築工事編）令和7年版, Chapter 5, especially Tables 5.3.1, 5.3.4, 5.3.6 and 5.3.5(4). Source portal https://www.mlit.go.jp/gobuild/kenchiku_hyoushi.html. Treat it as a provisional comparison profile; applicability to standalone energy storage foundations, adopted design references (JSCE, AIJ, project requirements, JIS material specification) and latest approved editions must be confirmed by Chat 04. No universal foundation anchorage length or mandatory bar size hard-coded. 
Trial examples set 60 mm minimum cover screen and 25 mm parallel clear spacing input; nominal minimum sampled cover 70 mm for the representative models. Parallel spacing threshold is an explicit test parameter, not the full aggregate/diameter-dependent requirement. Other face types/exposures not certified. 12,000 mm stock trial limit only; not guaranteed supplier length. Actual anchors, development critical sections, local shear and other capacity checks are NOT_CHECKED for example jobs. Calculation/design/master approval is external.

Pairwise screen uses finite segment geometry with conservative arc chord error ≤0.01 mm, broad-phase AABB, nominal diameter/envelope. Nominal tangencies are permitted. A PASS_SCREEN is limited to what was actually assessed; no full swept-solid proof, all bar self-intersection cases, embedded details, construction tolerance or placing/vibration adequacy. 
