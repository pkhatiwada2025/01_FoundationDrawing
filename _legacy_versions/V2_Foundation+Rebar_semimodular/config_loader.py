#config_loader.py

import pandas as pd
import sys
import os  

def load_excel_parameters(file_path="Foundation_Input_new.xlsx"):
    try:
        # check if we are running as a compiled .exe (frozen)
        if getattr(sys, 'frozen', False):
            # If .exe, the 'base' is where the .exe file is located
            base_dir = os.path.dirname(sys.executable)
        else:
            # If script, the 'base' is where this .py file is located
            base_dir = os.path.dirname(os.path.abspath(__file__))
            
        full_path = os.path.join(base_dir, file_path)
        print(f"📂 Loading parameters from: {full_path}")
        
        xls = pd.ExcelFile(full_path)       
        config = {}
        def df_to_dict(sheet_name, key_col, val_col):
            df = pd.read_excel(xls, sheet_name)
            return dict(zip(df[key_col], df[val_col]))

        # 1. Foundation Geometry
        raw_geo = df_to_dict('FOUNDATION_GEOMETRY', 'Parameter', 'Value')
        geta_str = str(raw_geo.get('Geta_Positions_CSV', ''))
        geta_list = [] if geta_str.lower() in ['nan', 'none', ''] else [float(x.strip()) for x in geta_str.split(',') if x.strip()]
        
        config['geo'] = {
            'L': float(raw_geo['L_base']),
            'B': float(raw_geo['B_base']),
            'T': float(raw_geo['T_base']),
            'Bg': float(raw_geo['B_geta']),
            'Hg': float(raw_geo['H_geta']),
            'pos': geta_list,
            'stone_thk': float(raw_geo['Stone_Thickness']),
            'level_thk': float(raw_geo['Levelling_Thickness']),
            'dist_x': float(raw_geo['Side_View_Dist_X']),
            'dist_y': float(raw_geo['Front_View_Dist_Y']),
            'GL': float(raw_geo['Ground_Level']),
            'FD': float(raw_geo['Freezing_Depth']),
        }
        
        # 2. Layers & Hatches
        df_layers = pd.read_excel(xls, 'LAYERS')
        config['layers'] = {row['Key']: {'name': row['LayerNameJP'], 'color': int(row['Color'])} for _, row in df_layers.iterrows()}
        
        df_hatch = pd.read_excel(xls, 'HATCHES')
        config['hatches'] = {row['Key']: {'pattern': row['Pattern'], 'scale': float(row['Scale']), 'angle': float(row['Angle'])} for _, row in df_hatch.iterrows()}

        # 3. Settings
        config['dim'] = df_to_dict('DIMENSIONS', 'Parameter', 'Value')
        config['text'] = df_to_dict('TEXT', 'Key', 'Content')
        config['gen'] = df_to_dict('GENERAL', 'Parameter', 'Value')    
        
        #4. Rebar details    
        config['rebar']=df_to_dict('REBAR','Parameter','Value')

        return config
    
    except Exception as e:
        print(f"❌ Error loading Excel: {e}")
        # Helpful debugging hint for user
        print(f"   (Check if '{file_path}' exists in folder: {os.path.dirname(os.path.abspath(__file__))})")
        sys.exit(1)