# V4.0 Beta-01 requirement checklist

IDs refer to the agreed Sections 1–14. Ranges include every intermediate item. Complete means implemented for the bounded offline cases. Partial indicates a known gap. Unverified requires external testing. Deferred means no implementation is claimed. A completed drafting feature carries no design approval.

| Section | Complete | Partial | Unverified | Deferred | Evidence and boundary |
|---|---|---|---|---|---|
| 1 Architecture | 1.1–1.6, 1.8 | 1.7 | — | 1.9 | Modules share the model. Selected legacy settings only. Git worktree untouched. |
| 2 Template | 2.1, 2.10–2.11, 2.13, 2.16 | 2.2–2.4, 2.7–2.9, 2.12, 2.14–2.15 | 2.5–2.6 | — | Frame/logo geometry extracted. Rebuilt attributes and viewport. DWT and native contexts require Windows. Fixed paper sizes on regeneration. |
| 3 Inputs | 3.1, 3.3–3.8, 3.10 | 3.2, 3.9 | — | — | Keyed Excel and JSON, legacy extension. Schema and geometric checks are selective. |
| 4 Geometry | 4.1–4.8, 4.10–4.11 | 4.9 | — | — | One or two X cuts. Orthogonal rectangular members. Envelope outline uses an interval union. |
| 5 Equipment | 5.1–5.5, 5.7–5.8 | 5.6, 5.9–5.10 | — | — | Mixed equipment supported. Simplified occlusion and reserved envelope. Point support checks only. |
| 6 Foundation | 6.2, 6.7–6.12, 6.15 | 6.1, 6.3–6.6, 6.13–6.14 | — | — | G1–G3 circled tags. Simplified material text, directional views and colors. Confirm FH and plot settings. |
| 7 Dimensions | 7.3–7.4, 7.9 | 7.1–7.2, 7.5–7.8, 7.10–7.14 | — | — | Native dimension chains, four decimal precision, selected grouped spacing. Limited offsets and crowding control. No fully automatic routing or exact style clone. |
| 8 Rebar | 8.2, 8.4–8.9, 8.11, 8.13, 8.16 | 8.1, 8.3, 8.10, 8.12, 8.14–8.15 | — | — | Layer-specific bars and true cut symbols. Dots switch only. Representative arrows, covers and chains. Manual checks for hidden and superimposed bars. |
| 9 Inventory | 9.1–9.8, 9.11 | 9.9–9.10 | — | — | Full identical/reverse paths rejected. Sampling cannot detect all partial overlaps or clashes. |
| 10 Details | 10.1–10.2, 10.5–10.6, 10.8 | 10.3–10.4, 10.7, 10.9 | — | — | Integrated schematics with straight lengths, bend values and a leader. Supplemental theoretical linear dimensions. Native arc dimension objects and validated fabrication conventions remain open. |
| 11 Tables | 11.2–11.10, 11.12–11.14 | 11.1, 11.11 | 11.15 | — | Editable grid plus experimental COM tables. Weight basis identified per family. C04 is a separate reconciliation. |
| 12 3D | 12.1–12.5 | 12.6–12.7 | — | — | Solids and faceted mesh counts verified. Geta/slab share a concrete layer. No native visual certification. |
| 13 Outputs | 13.1, 13.4–13.7 | 13.8 | 13.2–13.3 | — | COM SaveAs adapter supplied. Model and CLI reusable. Live MCP outside scope. |
| 14 QA | 14.1–14.6, 14.13 | 14.7–14.8, 14.10 | 14.9, 14.11–14.12 | — | See Tests.txt, Benchmarks.md, WindowsCAD.md. PNGs are selected offline renders, not an AutoCAD plot. |

Deferred parts within partial items include arbitrary section directions, full annotative style templates, native arc-length dimension entities, unrestricted sheet pagination, exact legacy line-for-line reproduction and independent physical fabrication validation. Section 15 remains outside this release. There is no automatic structural design or construction approval.
