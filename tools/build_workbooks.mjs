/* Authoring utility (optional; requires @oai/artifact-tool in authoring environment).
 * End users edit the delivered macro-free XLSX, no Node needed for drawing.
 */
import fs from "node:fs/promises";
import path from "node:path";
import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";
const root=process.argv[2], preview=process.argv[3];
const cases=[["D_Hidaka","Hidaka"],["B_Otaru","Otaru"],["C_Grid","Grid"],["A_Flat","flat_slab_DRAFT"]];
const keys={
 project:"schema_version project drawing_id revision site fc mix snow_mm date design drawn check approve verification_status reference_notes",
 geometry:"configuration type mode length_mm width_mm base_thickness_mm base_top_above_gl_mm fh_above_gl_mm blinding_mm stone_mm freezing_depth_mm margin_x_mm margin_y_mm rail_rows.row_count rail_rows.axis rail_rows.transverse_start_mm rail_rows.row_pitch_mm rail_rows.width_mm rail_rows.height_mm rail_rows.rails_per_row rail_rows.clear_mm rail_rows.start_offset_mm rail_rows.end_offset_mm geta",
 equipment:"id length_mm width_mm height_mm x_mm y_mm rotation_deg rows cols gap_x_mm gap_y_mm mass_kg group reserved method anchors",
 groups:"id axis x_mm y_mm length_mm width_mm height_mm count clear_mm",
 reinforcement:"mark enabled role shape axis group diameter_mm grade unit_mass_kg_m envelope_diameter_mm inside_bend_diameter_mm bend_centerline_radius_mm side_clear_cover_mm end_clear_cover_mm top_clear_cover_mm distribution.pitch_mm distribution.start_offset_mm distribution.end_offset_mm distribution.count distribution.positions_mm variants.0.z_from_bottom_mm variants.0.z_from_top_mm variants.0.z_above_base_top_mm variants.0.leg_mm variants.0.leg_direction variants.1.z_from_bottom_mm variants.1.z_from_top_mm variants.1.z_above_base_top_mm variants.1.leg_mm variants.1.leg_direction foot_mm foot_z_from_base_bottom_mm path_mm translations_mm stock_length_mm ends reference_cut_length_mm reference_count",
 detailing:"profile_file profile_id minimum_cover_mm parallel_clear_spacing_mm stock_length_mm",
 cad:"scale minimum_scale font dim_text arrow offset dots native_mleaders section_projection_mm hatches.stone hatches.blinding hatches.stone_scale hatches.blinding_scale layers text",
 output:"sections include_rebar foundation_title rebar_title"
};
const labels={
 schema_version:"入力形式（4固定）", project:"工事名", drawing_id:"図面番号", revision:"版数", verification_status:"検討用ステータス", reference_notes:"根拠・注意事項（JSON）",
 configuration:"基礎形式 A/B/C/D",type:"底版 flat / ゲタ geta",mode:"寸法基準 foundation / equipment",length_mm:"長さ X (mm)",width_mm:"幅 Y (mm)",height_mm:"高さ (mm)",base_thickness_mm:"底版厚 (mm)",base_top_above_gl_mm:"底版天端 GL+ (mm)",fh_above_gl_mm:"FH GL+ (mm)",stone_mm:"砕石厚 (mm)",blinding_mm:"均し厚 (mm)",freezing_depth_mm:"凍結深 (mm)",margin_x_mm:"機器端 X 余裕 (mm)",margin_y_mm:"機器端 Y 余裕 (mm)",site:"地点",snow_mm:"設計積雪 (mm)",fc:"Fc (N/mm²)",mix:"配合表記",id:"識別子",axis:"方向 X/Y",x_mm:"原点から X (mm)",y_mm:"原点から Y (mm)",rows:"配置行数 Y",cols:"配置列数 X",gap_x_mm:"機器間 X (mm)",gap_y_mm:"機器間 Y (mm)",rotation_deg:"回転 0/90/180/270",mass_kg:"重量 (kg)",group:"ゲタ群 ID",reserved:"増設予定 (TRUE/FALSE)",anchors:"アンカー (JSON、機器ローカル座標)",count:"同一ゲタ本数",clear_mm:"ゲタ間内法 (mm)",
 mark:"鉄筋記号",enabled:"使用 (TRUE/FALSE、空欄=TRUE)",role:"役割 structural/assembly/support 等",shape:"形状（InputGuide参照）",diameter_mm:"公称径 (mm)",grade:"材質",unit_mass_kg_m:"単位質量 (kg/m)",envelope_diameter_mm:"干渉判定径 (mm)",inside_bend_diameter_mm:"曲げ内法径 (mm)",bend_centerline_radius_mm:"曲げ芯半径 (mm)",side_clear_cover_mm:"側面かぶり (mm)",end_clear_cover_mm:"端部かぶり (mm)",top_clear_cover_mm:"ゲタ上面かぶり (mm)",foot_mm:"脚部水平長 (mm)",foot_z_from_base_bottom_mm:"脚部 Z (底版下端から mm)",path_mm:"任意鉄筋 XYZ (JSON)",translations_mm:"複製 XYZ (JSON)",stock_length_mm:"定尺上限 (mm)",ends:"定着確認条件 (JSON)",reference_cut_length_mm:"旧図面集計長 (mm・参考のみ)",reference_count:"旧図面本数 (参考)",
 profile_file:"ルールファイル名",profile_id:"ルールID",minimum_cover_mm:"試行最小かぶり (mm)",parallel_clear_spacing_mm:"試行平行鉄筋内法 (mm)",scale:"尺度分母（固定）",minimum_scale:"最小尺度分母",font:"日本語フォント",dim_text:"寸法紙上字高 (mm)",arrow:"紙上矢印 (mm)",offset:"寸法離れ (紙上mm)",dots:"切断鉄筋丸印",native_mleaders:"ネイティブ MLEADER",section_projection_mm:"近傍投影距離 (mm)",sections:"X切断位置 (JSON)",include_rebar:"3D鉄筋 (TRUE/FALSE)",foundation_title:"基礎図名称",rebar_title:"配筋図名称"
};
function label(k){
 if(labels[k])return labels[k];
 if(k.startsWith("rail_rows."))return "ゲタ列: "+(labels[k.split(".")[1]]||k.split(".")[1]);
 if(k.startsWith("distribution.")){let z=k.split(".")[1];return ({pitch_mm:"最大ピッチ (mm)",positions_mm:"個別位置 JSON（空欄で自動配置）",count:"本数指定（配列なし）",start_offset_mm:"配列開始 (mm)",end_offset_mm:"配列端部余裕 (mm)"})[z]||z}
 if(k.startsWith("variants.")){let [,i,z]=k.split(".");return "層"+(Number(i)+1)+": "+({z_from_bottom_mm:"下面から芯高 (mm)",z_from_top_mm:"上面から芯下がり (mm)",z_above_base_top_mm:"底版天端から芯高 (mm)",leg_mm:"直角仮想角まで脚長 (mm)",leg_direction:"脚方向 up/down"})[z]}
 return k;
}
function flat(o,p="",res={}){
 for(const [k,v] of Object.entries(o||{})){
  const key=p+k;
  if(v&&typeof v==="object"&&!Array.isArray(v)&&!["ends","layers","text"].includes(k)){flat(v,key+".",res)}
  else if(k==="variants"&&Array.isArray(v)){v.forEach((x,i)=>flat(x,key+"."+i+".",res))}
  else res[key]=v&&typeof v==="object"?"json:"+JSON.stringify(v):v;
 }
 return res;
}
const titles={project:"プロジェクト | Project",geometry:"基礎寸法 | Foundation",equipment:"機器配置 | Equipment",groups:"独立ゲタ群 | Independent rails",reinforcement:"配筋入力 | Reinforcement",detailing:"配筋標準 | Detailing rules",cad:"作図設定 | CAD settings",output:"出力設定 | Output"};
const names={project:"01_PROJECT",geometry:"02_FOUNDATION",equipment:"03_EQUIPMENT",groups:"04_GETA",reinforcement:"05_REBAR",detailing:"06_RULES",cad:"07_CAD",output:"08_OUTPUT"};
const dropdown={configuration:["A","B","C","D"],type:["flat","geta"],mode:["foundation","equipment","custom"],axis:["X","Y"],role:["structural","assembly","support","side","shear","local","unclassified"],shape:["slab_straight","slab_u","geta_cross","geta_longitudinal","explicit"]};
for(const [tag,base] of cases){
 const j=JSON.parse(await fs.readFile(path.join(root,"examples",base+".json"),"utf8"));
 const {geometry,equipment,reinforcement,detailing,cad,sections,include_rebar,foundation_title,rebar_title,...project}=j;
 const {groups,...g}=geometry;
 const sources={project:[project],geometry:[g],equipment,groups:groups||[],reinforcement,detailing:[detailing],cad:[cad],output:[{sections,include_rebar,foundation_title,rebar_title}]};
 const wb=Workbook.create({defaultFont:"Helvetica Neue"});
 for(const [part,name] of Object.entries(names)){
  const sh=wb.worksheets.add(name);sh.showGridLines=false;
  const rec=sources[part].map(f=>flat(f));
  let multi=["equipment","groups","reinforcement"].includes(part);
  let count=multi?Math.max(2,rec.length+1):1;
  const fields=[...new Set([...keys[part].split(" "),...rec.flatMap(x=>Object.keys(x))])];
  const N=fields.length+5, W=count+2;
  const area=sh.getRangeByIndexes(1,1,N-1,W);
  area.format.font={name:"Helvetica Neue",size:10,color:"#203042"};area.format.rowHeight=14;area.format.verticalAlignment="center";
  sh.getRange("A:A").format.columnWidth=2.83203125;
  sh.getRange("B:B").format.columnWidth=32;
  sh.getRange("C:C").format.columnWidth=46;
  for(let c=3;c<count+3;c++)sh.getRangeByIndexes(0,c,N,1).format.columnWidth=multi?24:62;
  const tit=sh.getRangeByIndexes(1,1,1,W);tit.format.borders={bottom:{style:"thin",color:"#91A8B8"}};
  sh.getRange("B2").values=[[titles[part]]];sh.getRange("B2").format.font={name:"Helvetica Neue",size:14,bold:true,color:"#233B50"};sh.getRange("B2").format.rowHeight=22;
  sh.getRange("B3").values=[[name]];sh.getRange("B3").format.font={name:"Helvetica Neue",size:10,italic:true,color:"#536B79"};
  sh.getRangeByIndexes(4,1,1,W).values=[["Field / key","説明 / Definition",...Array.from({length:count},(_,i)=>multi?"入力 "+(i+1):"Value")]];
  sh.getRangeByIndexes(4,1,1,W).format={fill:"#F2F2F2",font:{name:"Helvetica Neue",size:10,bold:true,color:"#233B50"},horizontalAlignment:"center",verticalAlignment:"center",rowHeight:17};
  sh.getRange("A5").values=[["x"]];sh.getRange("A5").format.font.color="#A3B6C4";
  for(const [i,k] of fields.entries()){
   sh.getRangeByIndexes(i+5,1,1,W).values=[[k,label(k),...Array.from({length:count},(_,n)=>rec[n]?.[k]??null)]];
   let rng=sh.getRangeByIndexes(i+5,3,1,count);rng.format.fill="#FFF4D4";
   if(dropdown[k])rng.dataValidation={rule:{type:"list",values:dropdown[k]}};
   // Long advanced JSON remains one-cell data; the formula bar shows the full string.
  }
  sh.freezePanes.freezeRows(5);sh.tabColor=multi?"#B6C6D1":"#DAE4EA";
 }
 wb.recalculate();
 if(preview&&tag==="D_Hidaka"){
  for(const name of Object.values(names)){
   const s=wb.worksheets.getItem(name);
   const b=await wb.render({sheetName:name,range:"A1:F18",scale:1,format:"png"});
   await fs.writeFile(path.join(preview,name+".png"),new Uint8Array(await b.arrayBuffer()));
  }
 }
 const target=path.join(root,"examples","Foundation_Input_Beta02_"+tag+".xlsx");
 const b=await SpreadsheetFile.exportXlsx(wb);await b.save(target);console.log(target);
}
