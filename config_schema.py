import pandas as pd
import sys
import os
from dataclasses import dataclass, field
from typing import List, Dict, Optional

# --- Data Classes (The Blueprint for your Data) ---

@dataclass
class LayerConfig:
    """Holds the mapping between English Key and Japanese AutoCAD Layer Name."""
    name_jp: str
    color: int
    linetype: str = "Continuous"

@dataclass
class GeometryConfig:
    """Standardized Geometry Parameters (Decoupled from Excel Headers)."""
    # Mat Dimensions
    length: float
    width: float
    thickness: float
    
    # Geta (Beam) Dimensions
    beam_width: float
    beam_height: float
    beam_positions: List[float]  # Pre-parsed list of offsets
    
    # Sub-base
    stone_thk: float
    level_thk: float
    
    # Levels
    gl_offset: float     # GL relative to Base Top
    fd_offset: float     # Freezing Depth relative to GL
    
    # View Distances
    dist_side_view_x: float
    dist_front_view_y: float

@dataclass
class ProjectConfig:
    """The Master Configuration Object."""
    geo: GeometryConfig
    layers: Dict[str, LayerConfig]
    hatches: Dict[str, Dict]
    dimensions: Dict[str, float]
    text: Dict[str, str]
    rebar: Dict[str, float]
    general: Dict[str, any]

# --- The Loader Logic ---

def load_config_from_excel(file_path="Foundation_Input_new.xlsx") -> ProjectConfig:
    try:
        # 1. Path Resolution (Keeps your existing freeze logic)
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))
        
        full_path = os.path.join(base_dir, file_path)
        print(f"📂 Loading Config from: {full_path}")
        
        xls = pd.ExcelFile(full_path)

        # --- Helper to read Key-Value sheets ---
        def read_kv(sheet, key_col, val_col):
            df = pd.read_excel(xls, sheet)
            return dict(zip(df[key_col], df[val_col]))

        # 2. Parse Geometry
        raw_geo = read_kv('FOUNDATION_GEOMETRY', 'Parameter', 'Value')
        
        # Handle the CSV string for Geta Positions safely
        geta_str = str(raw_geo.get('Geta_Positions_CSV', ''))
        if geta_str.lower() in ['nan', 'none', '']:
            geta_list = []
        else:
            geta_list = [float(x.strip()) for x in geta_str.split(',') if x.strip()]

        geo_config = GeometryConfig(
            length=float(raw_geo['L_base']),
            width=float(raw_geo['B_base']),
            thickness=float(raw_geo['T_base']),
            beam_width=float(raw_geo['B_geta']),
            beam_height=float(raw_geo['H_geta']),
            beam_positions=geta_list,
            stone_thk=float(raw_geo['Stone_Thickness']),
            level_thk=float(raw_geo['Levelling_Thickness']),
            gl_offset=float(raw_geo['Ground_Level']),
            fd_offset=float(raw_geo['Freezing_Depth']),
            dist_side_view_x=float(raw_geo['Side_View_Dist_X']),
            dist_front_view_y=float(raw_geo['Front_View_Dist_Y'])
        )

        # 3. Parse Layers
        df_lay = pd.read_excel(xls, 'LAYERS')
        layers_map = {}
        for _, row in df_lay.iterrows():
            # Handle potential NaN for linetype
            ltype = row['Linetype'] if pd.notna(row['Linetype']) else "Continuous"
            layers_map[row['Key']] = LayerConfig(
                name_jp=row['LayerNameJP'],
                color=int(row['Color']),
                linetype=ltype
            )

        # 4. Parse Hatches
        df_hatch = pd.read_excel(xls, 'HATCHES')
        hatches_map = {
            row['Key']: {
                'pattern': row['Pattern'], 
                'scale': float(row['Scale']), 
                'angle': float(row['Angle'])
            } for _, row in df_hatch.iterrows()
        }

        # 5. Other Settings
        dim_conf = read_kv('DIMENSIONS', 'Parameter', 'Value')
        text_conf = read_kv('TEXT', 'Key', 'Content')
        rebar_conf = read_kv('REBAR', 'Parameter', 'Value')
        gen_conf = read_kv('GENERAL', 'Parameter', 'Value')

        # 6. Assemble
        return ProjectConfig(
            geo=geo_config,
            layers=layers_map,
            hatches=hatches_map,
            dimensions=dim_conf,
            text=text_conf,
            rebar=rebar_conf,
            general=gen_conf
        )

    except Exception as e:
        print(f"❌ Critical Config Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

# Quick Test to ensure it works
if __name__ == "__main__":
    conf = load_config_from_excel()
    print(f"✅ Loaded Geometry: L={conf.geo.length}, Geta Positions={conf.geo.beam_positions}")
    print(f"✅ Loaded Layer: BASE -> {conf.layers['BASE'].name_jp}")