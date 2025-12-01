"""
AutoCAD Mat Foundation Automation (Refactored for Reusability)-20251126- Added draw reabr function but not complete.
- Geometry & Dimensions moved to AcadTool
- Rebar placeholders ready
"""
import pandas as pd
import pythoncom
from pyautocad import Autocad, aDouble, APoint
import traceback
import math
import time
import sys
import os  

# ==============================================================================
# 1. DATA LOADING MODULE 
# ==============================================================================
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
        print(f"📂 Loading parameters from {full_path}...")
        xls = pd.ExcelFile(full_path)
               
        config = {}
        def df_to_dict(sheet_name, key_col, val_col):
            df = pd.read_excel(xls, sheet_name)
            return dict(zip(df[key_col], df[val_col]))

        # 1. Foundation Geometry
        raw_geo = df_to_dict('FOUNDATION', 'Parameter', 'Value')
        geta_str = str(raw_geo.get('Geta_Positions_CSV', ''))
        if geta_str.lower() in ['nan', 'none', '']:
            geta_list = []
        else:
            geta_list = [float(x.strip()) for x in geta_str.split(',') if x.strip()]
        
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

        # 2. Layers, Hatches, Dims, Text, General
        df_layers = pd.read_excel(xls, 'LAYERS')
        config['layers'] = {}
        for _, row in df_layers.iterrows():
            config['layers'][row['Key']] = {'name': row['LayerNameJP'], 'color': int(row['Color']),'linetype':row['Linetype']}

        df_hatch = pd.read_excel(xls, 'HATCHES')
        config['hatches'] = {}
        for _, row in df_hatch.iterrows():
            config['hatches'][row['Key']] = {'pattern': row['Pattern'], 'scale': float(row['Scale']), 'angle': float(row['Angle'])}

        config['dim'] = df_to_dict('DIMENSIONS', 'Parameter', 'Value')
        config['text'] = df_to_dict('TEXT', 'Key', 'Content')
        config['gen'] = df_to_dict('GENERAL', 'Parameter', 'Value')
        config['rebar']=df_to_dict('REBAR','Parameter','Value')

        return config
    except Exception as e:
        print(f"❌ Error loading Excel: {e}")
        sys.exit(1)

# ==============================================================================
# 2. ACAD TOOLKIT (With User's Robust Logic)
# ==============================================================================
class AcadTool:
    def __init__(self, config):
        self.config = config
        self.acad = Autocad(create_if_not_exists=True)
        self.ms = self.acad.doc.ModelSpace
        self.layers_map = self.config['layers'] 

    def get_layer_name(self, key):
        return self.layers_map[key]['name'] if key in self.layers_map else "0"

    def setup_layers(self):
        print("🎨 Setting up layers...")
        acad_layers = self.acad.doc.Layers
        
        for key, info in self.layers_map.items():
            jp_name = info['name']
            color = info['color']
            linetype = info.get('linetype') # Get linetype from Excel

            try:
                # OPTION A: Layer Exists, Attempt to grab the layer
                lay = acad_layers.Item(jp_name)
                # --- DO NOTHING HERE ---
                # The layer exists, so we respect its current settings.
                # print(f"   Using existing layer: {jp_name}")
            except:
                # OPTION B: Layer Does Not Exist (Error was raised)
                # Create the layer
                lay = acad_layers.Add(jp_name)               
                # --- SET PROPERTIES HERE ONLY ---
                # Since we just created it, we must apply our standards.
                lay.Color = color                
                # if 'linetype' in info:
                #    lay.Linetype = info['linetype']  
                if linetype:
                    try:
                        # Attempt to load linetype if missing (standard AutoCAD types)
                        try:
                            self.acad.doc.Linetypes.Load(linetype, "acad.lin") # or acadiso.lin
                        except:
                            pass # Already loaded or file not found
                        
                        lay.Linetype = linetype
                    except Exception as e:
                        print(f"   ⚠️ Could not set linetype {linetype} for {jp_name}")    

    def add_view_label(self, content, insert_x, insert_y, scale=1.0, justify="middle", underline=False, layer_key=None):
        """
        Add view labels with selectable justification and optional layer control.
        
        Parameters:
            layer_key (str): The Excel layer key (e.g., "DIM", "BASE"). 
                             If None, defaults to "TEXT".
        """
        if not self.config['gen']['DO_TEXT']: 
            return

        # Map justification string to AutoCAD AttachmentPoints
        justify_map = {
            "top_left":   1, "top_middle": 2, "top_right":  3,
            "left":   4,     "middle": 5,     "right":  6,
            "bottom_left": 7, "bottom_middle": 8, "bottom_right": 9
        }

        # Fallback safety
        attach = justify_map.get(justify.lower(), 5)

        try:
            insert_pt = APoint(insert_x, insert_y)
            mtext = self.ms.AddMText(insert_pt, 0, content)
            
            # Add formatting
            if underline:
                mtext.TextString = f"\\L{content}\\l"
            else:
                mtext.TextString = content
            
            # Height
            base_height = float(self.config['dim']['TextHeight'])
            mtext.Height = base_height * scale
            
            # --- LAYER LOGIC ---
            # If a specific key is passed, use it. Otherwise, default to "TEXT"
            target_key = layer_key if layer_key is not None else "TEXT"
            mtext.Layer = self.get_layer_name(target_key)
            
            # Set justification
            mtext.AttachmentPoint = attach
            # Optional: Ensure insertion point is respected after justification change
            mtext.InsertionPoint = APoint(insert_x, insert_y)

        except Exception as e:
            print(f"Text Label error: {e}")

    

    def draw_polyline(self, points, layer_key, close=True):
        flat_data = []
        for x, y in points: flat_data.extend([x, y])
        pline = self.ms.AddLightWeightPolyline(aDouble(flat_data))
        pline.Closed = close
        pline.Layer = self.get_layer_name(layer_key)
        return pline

    def draw_line(self, p1, p2, layer_key):
        line = self.ms.AddLine(aDouble([p1[0], p1[1], 0]), aDouble([p2[0], p2[1], 0]))
        line.Layer = self.get_layer_name(layer_key)        
        return line

    def draw_rectangle(self, x1, y1, x2, y2, layer_key):
        return self.draw_polyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], layer_key, close=True)

    # --- USER'S ROBUST DIMENSION LOGIC IMPORTED ---
    def add_dim_rotated(self, p1, p2, text_pt, layer_key="DIM"):
        if not self.config['gen']['DO_DIMENSIONS']: return
        try:
            x1, y1 = p1
            x2, y2 = p2
            dim_x, dim_y = text_pt
            
            # User's Math Logic
            ap1 = APoint(x1, y1)
            ap2 = APoint(x2, y2)
            adpt = APoint(dim_x, dim_y)
            angle = math.atan2(y2 - y1, x2 - x1)

            dim = self.ms.AddDimRotated(ap1, ap2, adpt, angle)
            dim.Layer = self.get_layer_name(layer_key)
            dim.ArrowheadSize = float(self.config['dim']['ArrowSize'])
            dim.TextHeight = float(self.config['dim']['TextHeight'])
            return dim
        except Exception as e:
            print(f"Dim error: {e}")

    # --- USER'S LEADER LOGIC IMPORTED ---
    
    def add_mleader(self, target_pt, landing_pt, text, layer_key="TEXT"):
        if not self.config['gen']['DO_LEADERS']: return
        try:
            # 1. Determine Direction
            # If landing X is less than target X, we are going LEFT.
            is_going_left = landing_pt[0] < target_pt[0]
            
            # 2. Calculate the "Dogleg" (The horizontal shoulder line)
            # We must provide a 3rd point to force AutoCAD to draw text on the correct side.
            shoulder_length =150  # Length of the underline
            
            if is_going_left:
                text_x = landing_pt[0] - shoulder_length
            else:
                text_x = landing_pt[0] + shoulder_length
            
            # 3. Create Leader with 3 Points (Arrow -> Elbow -> TextStart)
            pts = aDouble([
                target_pt[0], target_pt[1], 0.0,  # Arrow
                landing_pt[0], landing_pt[1], 0.0,  # Landing (Elbow)
                text_x,       landing_pt[1], 0.0   # Text Connection
            ])
            
            leader = self.ms.AddMLeader(pts, 0)
            leader.TextString = str(text)
            leader.Layer = self.get_layer_name(layer_key)
            leader.TextHeight = float(self.config['dim']['TextHeight'])
            leader.ArrowheadSize = float(self.config['dim']['ArrowSize'])
            
            # 4. CRITICAL FIX: Set Justification based on direction
            # 1 = Left Justify, 2 = Center, 3 = Right Justify
            if is_going_left:
                leader.TextJustify = 3  # Right Justify (Text grows to the left)
            else:
                leader.TextJustify = 1  # Left Justify (Text grows to the right)
            
            # 5. Set Landing Gap (Space between text and line)
            try: leader.LandingGap = float(self.config['dim']['LeaderLandingGap'])
            except: pass
            
            return leader

        except Exception as e:
            print(f"Leader error: {e}")
    
    
    # --- BULLETPROOF HATCH LOGIC ---
    def safe_hatch(self, poly_ent, hatch_key):
        if not self.config['gen']['DO_HATCH'] or poly_ent is None: return
        try:
            handle = poly_ent.Handle
        except: return 

        h_conf = self.config['hatches'].get(hatch_key)
        if not h_conf: return

        layer_name = self.get_layer_name("HATCH")
        cmd = (
            f'(setvar "CLAYER" "{layer_name}") '
            f'_-HATCH P {h_conf["pattern"]} {h_conf["scale"]} {h_conf["angle"]} S (handent "{handle}") \n\n'
            f'(setvar "CLAYER" "0") \n'
        )
        
        # Retry logic for "Call Rejected"
        for _ in range(3):
            try:
                time.sleep(0.2)
                self.acad.doc.SendCommand(cmd)
                return
            except Exception as e:
                if "rejected" in str(e): time.sleep(1)
                else: return

    def add_title_block(self, insert_x, insert_y):
        if not self.config['gen']['DO_TEXT']: return
        # Simple Title Block Rectangle
        w, h = 1200, 350
        self.draw_rectangle(insert_x, insert_y, insert_x + w, insert_y + h, "TEXT")
        # North Arrow (Triangle)
        nx, ny = insert_x - 200, insert_y + 100
        self.draw_polyline([(nx, ny), (nx+100, ny+200), (nx-100, ny+200)], "TEXT", close=True)

# ==============================================================================
# 3. DRAWING MODULES (With User's Detailed Steps)
# ==============================================================================
def draw_plan_view(tool: AcadTool, geo: dict, origin: tuple):
    print("   drawing Plan View...")
    ox, oy = origin
    L, B = geo['L'], geo['B']
    # 0. Addting label
    text_x = ox + L / 2
    text_y = oy+B+1000 # 1000mm above the drawing
    tool.add_view_label(tool.config['text']['PLAN_VIEW_NOTE'], text_x, text_y,1.5,justify="middle",underline="TRUE") #plan view label
    tool.add_view_label(tool.config['text']['DRAWING_NAME'], text_x+2500, text_y+500,2,justify="middle",underline="TRUE") #drawing name label

    # 1. Geometry
    tool.draw_rectangle(ox, oy, ox+L, oy+B, "BASE")
    for pos in geo['pos']:
        tool.draw_rectangle(ox, oy+pos, ox+L, oy+pos+geo['Bg'], "GETA")

    # 2. Dimensions (User's Logic)
    d_off = tool.config['dim']['DimOffset']
    
    # Horizontal (Below)
    dim_y = oy + B + d_off
    tool.add_dim_rotated((ox, oy+B), (ox+L, oy+B), (ox + L/2, dim_y))

    # Vertical (Left Side - Detailed Loop)
    dim_x = ox - d_off
    cur_y = oy
    
    # Dimension the gaps and beams
    for pos in geo['pos']:
        next_y = oy + pos
        # Gap
        tool.add_dim_rotated((ox, cur_y), (ox, next_y), (dim_x, (cur_y+next_y)/2))
        # Beam
        tool.add_dim_rotated((ox, next_y), (ox, next_y+geo['Bg']), (dim_x, next_y + geo['Bg']/2))
        cur_y = next_y + geo['Bg']
    
    # Final gap to top
    tool.add_dim_rotated((ox, cur_y), (ox, oy+B), (dim_x, (cur_y + oy+B)/2))

    # Overall Vertical
    tool.add_dim_rotated((ox, oy), (ox, oy+B), (dim_x - 200, oy + B/2))

    return {} 

def draw_front_view(tool: AcadTool, geo:dict, origin:tuple):
    print("   drawing Front View...")
    ox, oy = origin
    L = geo['L']
      
    # Y Levels
    y_stone = oy
    y_lev = y_stone + geo['stone_thk']
    y_base = y_lev + geo['level_thk']
    y_base_top = y_base + geo['T']
    y_geta_top= y_base_top+geo['Hg']

     # 0. Addding label
    text_x = ox + L / 2
    text_y = y_geta_top+3000 # 3000mm above the drawing
    tool.add_view_label(tool.config['text']['FRONT_VIEW_NOTE'], text_x, text_y,1.5,justify="middle",underline="TRUE") #front view label

    # 1. Geometry
    st_ent = tool.draw_rectangle(ox, y_stone, ox+L, y_lev, "STONE")
    lv_ent = tool.draw_rectangle(ox, y_lev, ox+L, y_base, "LEVELLING")
    ba_ent = tool.draw_rectangle(ox, y_base, ox+L, y_base_top, "BASE")
    if geo['pos']:
        tool.draw_rectangle(ox, y_base_top, ox+L, y_base_top+geo['Hg'], "GETA")

    # 2. GL and Freezing Depth (User's Logic)
    gl_y = y_base_top - geo['GL']
    fd_y = gl_y -  geo['FD']
    tool.draw_line((ox-150, gl_y), (ox+L+1000, gl_y), "GROUND_LEVEL") # GL
    tool.add_view_label(tool.config['text']['GL_NOTE'], ox+L+100, gl_y,1,justify="bottom_left",layer_key="GROUND_LEVEL") #GL label
    tool.draw_line((ox-150, fd_y), (ox+L+1000, fd_y), "FREEZING_DEPTH") # FD
    tool.add_view_label(tool.config['text']['FD_NOTE'], ox+L+100, fd_y,1,justify="bottom_left",layer_key="FREEZING_DEPTH") #FD label

    # 3. Leaders (User's Logic)
    tx=ox+L #Targetx
    lx = tx +100 # Landing X
    
    tool.add_mleader((tx, y_stone + geo['stone_thk']/2), (lx, y_stone - geo['stone_thk']/2), 
                     tool.config['text']['STONE_NOTE'].format(int(geo['stone_thk'])))
    
    tool.add_mleader((tx, y_lev + geo['level_thk']/2), (lx, y_lev + geo['level_thk']/2), 
                     tool.config['text']['LEVELLING_NOTE'].format(int(geo['level_thk'])))
    tool.add_mleader((tx, y_base + geo['T']/2), (lx, y_base + geo['T']/2+50), 
                     tool.config['text']['BASE_CONCRETE_NOTE'].format(int(geo['T'])))
    tool.add_mleader((tx, y_base_top + geo['Hg']/2), (lx, y_base_top + geo['Hg']/2), 
                     tool.config['text']['GETA_CONCRETE_NOTE'].format(int(geo['T'])))
    
        
    # 4. Dimensions (Stacked on Left)
    d_off = tool.config['dim']['DimOffset']
    dx = ox-d_off
    dim_y = oy - d_off
    # Stone
    tool.add_dim_rotated((ox, y_stone), (ox, y_lev), (dx, (y_stone+y_lev)/2))
    # Levelling
    tool.add_dim_rotated((ox, y_lev), (ox, y_base), (dx, (y_lev+y_base)/2))
    # Base
    tool.add_dim_rotated((ox, y_base), (ox, y_base_top), (dx, (y_base+y_base_top)/2))
    # Geta
    if geo['pos']:
        tool.add_dim_rotated((ox, y_base_top), (ox, y_base_top+geo['Hg']), (dx, y_base_top + geo['Hg']/2))
    # Total
    tool.add_dim_rotated((ox, y_stone), (ox, y_base_top+geo['Hg']), (dx-200, y_stone + geo['Hg']/2))
    #horizontal
    tool.add_dim_rotated((ox, oy), (ox+L, oy), (ox + L/2, dim_y))

    return {"STONE": st_ent, "LEVELLING": lv_ent}

def draw_side_view(tool:AcadTool, geo:dict, origin:tuple):
    print("   drawing Side View...")
    ox, oy = origin
    B = geo['B']
    
    y_stone = oy
    y_lev = y_stone + geo['stone_thk']
    y_base = y_lev + geo['level_thk']
    y_base_top = y_base + geo['T']
    y_geta_top = y_base_top + geo['Hg']

    # 0. Addding label
    text_x = ox + B / 2
    text_y = y_geta_top+3000 # 3000mm above the drawing
    tool.add_view_label(tool.config['text']['SIDE_VIEW_NOTE'], text_x, text_y,1.5,justify="middle",underline="TRUE") #front view label
    

    # 1. Geometry
    st_ent = tool.draw_rectangle(ox, y_stone, ox+B, y_lev, "STONE")
    lv_ent = tool.draw_rectangle(ox, y_lev, ox+B, y_base, "LEVELLING")

    # Monolithic Profile
    pts = [(ox, y_base), (ox+B, y_base), (ox+B, y_base_top)]
    if not geo['pos']:
        pts.append((ox, y_base_top))
    else:
        for pos in sorted(geo['pos'], reverse=True):
            beam_right = ox + pos + geo['Bg']
            beam_left = ox + pos
            pts.extend([(beam_right, y_base_top), (beam_right, y_geta_top), 
                        (beam_left, y_geta_top), (beam_left, y_base_top)])
        pts.append((ox, y_base_top))
    
    tool.draw_polyline(pts, "BASE", close=True)

    # 2. GL Lines
    gl_y = y_base_top - geo['GL']
    fd_y = gl_y - geo['FD']
    tool.draw_line((ox-150, gl_y), (ox+B+500, gl_y), "GROUND_LEVEL")
    tool.add_view_label(tool.config['text']['GL_NOTE'], ox+B+100, gl_y,1,justify="bottom_left",layer_key="GROUND_LEVEL") #GL label
    tool.draw_line((ox-150, fd_y), (ox+B+500, fd_y), "FREEZING_DEPTH")
    tool.add_view_label(tool.config['text']['FD_NOTE'], ox+B+100, fd_y,1,justify="bottom_left",layer_key="FREEZING_DEPTH") #GL label

    # 3. Leaders (Left side)
    tx=ox+B #Targetx
    lx = tx +100 # Landing X
    
    tool.add_mleader((tx, y_stone + geo['stone_thk']/2), (lx, y_stone - geo['stone_thk']/2), 
                     tool.config['text']['STONE_NOTE'].format(int(geo['stone_thk'])))
    
    tool.add_mleader((tx, y_lev + geo['level_thk']/2), (lx, y_lev + geo['level_thk']/2), 
                     tool.config['text']['LEVELLING_NOTE'].format(int(geo['level_thk'])))
    tool.add_mleader((tx, y_base + geo['T']/2), (lx, y_base + geo['T']/2+50), 
                     tool.config['text']['BASE_CONCRETE_NOTE'].format(int(geo['T'])))
    tool.add_mleader((tx-geo['pos'][0], y_base_top + geo['Hg']/2), (lx, y_base_top + geo['Hg']/2), 
                     tool.config['text']['GETA_CONCRETE_NOTE'].format(int(geo['T'])))
    

    # 4. Dimensions (Stacked on Left)
    d_off = tool.config['dim']['DimOffset']
    dx = ox-d_off
    dim_y = oy - d_off
    # Stone
    tool.add_dim_rotated((ox, y_stone), (ox, y_lev), (dx, (y_stone+y_lev)/2))
    # Levelling
    tool.add_dim_rotated((ox, y_lev), (ox, y_base), (dx, (y_lev+y_base)/2))
    # Base
    tool.add_dim_rotated((ox, y_base), (ox, y_base_top), (dx, (y_base+y_base_top)/2))
    # Geta
    if geo['pos']:
        tool.add_dim_rotated((ox, y_base_top), (ox, y_geta_top), (dx, y_base_top + geo['Hg']/2))
    # Total
    tool.add_dim_rotated((ox, y_stone), (ox, y_geta_top), (dx-200, y_stone +y_geta_top))
    #horizontal
    tool.add_dim_rotated((ox, oy), (ox+B, oy), (ox + B/2, dim_y))

    # 5. Title Block
    # tool.add_title_block(ox + B + 2000, oy)

    return {"STONE": st_ent, "LEVELLING": lv_ent}

# ==============================================================================
# 4. REINFORCEMENT DRAWING MODULES (With User's Detailed Steps)
# ==============================================================================
def draw_plan_view_rebar(tool: AcadTool, geo: dict, origin: tuple):
    print("   drawing REINFORCEMENT Plan View...")
    ox, oy = origin
    L, B = geo['L'], geo['B']
    # # 0. Addting label
    # text_x = ox + L / 2
    # text_y = oy+B+1000 # 1000mm above the drawing
    # tool.add_view_label(tool.config['text']['PLAN_VIEW_NOTE'], text_x, text_y,1.5,justify="middle",underline="TRUE") #plan view label
    # tool.add_view_label(tool.config['text']['DRAWING_NAME'], text_x+2500, text_y+500,2,justify="middle",underline="TRUE") #drawing name label

    # 1. Geometry
    tool.draw_rectangle(ox, oy, ox+L, oy+B, "BASE")
    for pos in geo['pos']:
        tool.draw_rectangle(ox, oy+pos, ox+L, oy+pos+geo['Bg'], "GETA")

    #calculate coordinates for rebar
    rebar_hz_x1=ox+50
    rebar_hz_x2=ox+L-50
    tool.draw_line((rebar_hz_x1,oy+50),(rebar_hz_x2,oy+50),"REBAR_D13")


    # 2. Dimensions (User's Logic)
    d_off = tool.config['dim']['DimOffset']
    
    # Horizontal (Below)
    dim_y = oy + B + d_off
    tool.add_dim_rotated((ox, oy+B), (ox+L, oy+B), (ox + L/2, dim_y))

    # Vertical (Left Side - Detailed Loop)
    dim_x = ox - d_off
    cur_y = oy
    
    # Dimension the gaps and beams
    for pos in geo['pos']:
        next_y = oy + pos
        # Gap
        tool.add_dim_rotated((ox, cur_y), (ox, next_y), (dim_x, (cur_y+next_y)/2))
        # Beam
        tool.add_dim_rotated((ox, next_y), (ox, next_y+geo['Bg']), (dim_x, next_y + geo['Bg']/2))
        cur_y = next_y + geo['Bg']
    
    # Final gap to top
    tool.add_dim_rotated((ox, cur_y), (ox, oy+B), (dim_x, (cur_y + oy+B)/2))

    # Overall Vertical
    tool.add_dim_rotated((ox, oy), (ox, oy+B), (dim_x - 200, oy + B/2))

    return {} 

def draw_front_view_rebar(tool: AcadTool, geo:dict, origin:tuple):
    print("   drawing Front View...")
    ox, oy = origin
    L = geo['L']
      
    # Y Levels
    y_stone = oy
    y_lev = y_stone + geo['stone_thk']
    y_base = y_lev + geo['level_thk']
    y_base_top = y_base + geo['T']
    y_geta_top= y_base_top+geo['Hg']

     # 0. Addding label
    text_x = ox + L / 2
    text_y = y_geta_top+3000 # 3000mm above the drawing
    tool.add_view_label(tool.config['text']['FRONT_VIEW_NOTE'], text_x, text_y,1.5,justify="middle",underline="TRUE") #front view label

    # 1. Geometry
    st_ent = tool.draw_rectangle(ox, y_stone, ox+L, y_lev, "STONE")
    lv_ent = tool.draw_rectangle(ox, y_lev, ox+L, y_base, "LEVELLING")
    ba_ent = tool.draw_rectangle(ox, y_base, ox+L, y_base_top, "BASE")
    if geo['pos']:
        tool.draw_rectangle(ox, y_base_top, ox+L, y_base_top+geo['Hg'], "GETA")

    # # 2. GL and Freezing Depth (User's Logic)
    # gl_y = y_base_top - geo['GL']
    # fd_y = gl_y -  geo['FD']
    # tool.draw_line((ox-150, gl_y), (ox+L+1000, gl_y), "GROUND_LEVEL") # GL
    # tool.add_view_label(tool.config['text']['GL_NOTE'], ox+L+100, gl_y,1,justify="bottom_left",layer_key="GROUND_LEVEL") #GL label
    # tool.draw_line((ox-150, fd_y), (ox+L+1000, fd_y), "FREEZING_DEPTH") # FD
    # tool.add_view_label(tool.config['text']['FD_NOTE'], ox+L+100, fd_y,1,justify="bottom_left",layer_key="FREEZING_DEPTH") #FD label

    # # 3. Leaders (User's Logic)
    # tx=ox+L #Targetx
    # lx = tx +100 # Landing X
    
    # tool.add_mleader((tx, y_stone + geo['stone_thk']/2), (lx, y_stone - geo['stone_thk']/2), 
    #                  tool.config['text']['STONE_NOTE'].format(int(geo['stone_thk'])))
    
    # tool.add_mleader((tx, y_lev + geo['level_thk']/2), (lx, y_lev + geo['level_thk']/2), 
    #                  tool.config['text']['LEVELLING_NOTE'].format(int(geo['level_thk'])))
    # tool.add_mleader((tx, y_base + geo['T']/2), (lx, y_base + geo['T']/2+50), 
    #                  tool.config['text']['BASE_CONCRETE_NOTE'].format(int(geo['T'])))
    # tool.add_mleader((tx, y_base_top + geo['Hg']/2), (lx, y_base_top + geo['Hg']/2), 
    #                  tool.config['text']['GETA_CONCRETE_NOTE'].format(int(geo['T'])))
    
        
    # 4. Dimensions (Stacked on Left)
    d_off = tool.config['dim']['DimOffset']
    dx = ox-d_off
    dim_y = oy - d_off
    # Stone
    tool.add_dim_rotated((ox, y_stone), (ox, y_lev), (dx, (y_stone+y_lev)/2))
    # Levelling
    tool.add_dim_rotated((ox, y_lev), (ox, y_base), (dx, (y_lev+y_base)/2))
    # Base
    tool.add_dim_rotated((ox, y_base), (ox, y_base_top), (dx, (y_base+y_base_top)/2))
    # Geta
    if geo['pos']:
        tool.add_dim_rotated((ox, y_base_top), (ox, y_base_top+geo['Hg']), (dx, y_base_top + geo['Hg']/2))
    # Total
    tool.add_dim_rotated((ox, y_stone), (ox, y_base_top+geo['Hg']), (dx-200, y_stone + geo['Hg']/2))
    #horizontal
    tool.add_dim_rotated((ox, oy), (ox+L, oy), (ox + L/2, dim_y))

    return {"STONE": st_ent, "LEVELLING": lv_ent}

def draw_side_view_rebar(tool:AcadTool, geo:dict, origin:tuple):
    print("   drawing Side View...")
    ox, oy = origin
    B = geo['B']
    
    y_stone = oy
    y_lev = y_stone + geo['stone_thk']
    y_base = y_lev + geo['level_thk']
    y_base_top = y_base + geo['T']
    y_geta_top = y_base_top + geo['Hg']

    # 0. Addding label
    text_x = ox + B / 2
    text_y = y_geta_top+3000 # 3000mm above the drawing
    tool.add_view_label(tool.config['text']['SIDE_VIEW_NOTE'], text_x, text_y,1.5,justify="middle",underline="TRUE") #front view label
    

    # 1. Geometry
    st_ent = tool.draw_rectangle(ox, y_stone, ox+B, y_lev, "STONE")
    lv_ent = tool.draw_rectangle(ox, y_lev, ox+B, y_base, "LEVELLING")

    # Monolithic Profile
    pts = [(ox, y_base), (ox+B, y_base), (ox+B, y_base_top)]
    if not geo['pos']:
        pts.append((ox, y_base_top))
    else:
        for pos in sorted(geo['pos'], reverse=True):
            beam_right = ox + pos + geo['Bg']
            beam_left = ox + pos
            pts.extend([(beam_right, y_base_top), (beam_right, y_geta_top), 
                        (beam_left, y_geta_top), (beam_left, y_base_top)])
        pts.append((ox, y_base_top))
    
    tool.draw_polyline(pts, "BASE", close=True)

    # 2. GL Lines
    # gl_y = y_base_top - geo['GL']
    # fd_y = gl_y - geo['FD']
    # tool.draw_line((ox-150, gl_y), (ox+B+500, gl_y), "GROUND_LEVEL")
    # tool.add_view_label(tool.config['text']['GL_NOTE'], ox+B+100, gl_y,1,justify="bottom_left",layer_key="GROUND_LEVEL") #GL label
    # tool.draw_line((ox-150, fd_y), (ox+B+500, fd_y), "FREEZING_DEPTH")
    # tool.add_view_label(tool.config['text']['FD_NOTE'], ox+B+100, fd_y,1,justify="bottom_left",layer_key="FREEZING_DEPTH") #GL label

    # 3. Leaders (Left side)
    # tx=ox+B #Targetx
    # lx = tx +100 # Landing X
    
    # tool.add_mleader((tx, y_stone + geo['stone_thk']/2), (lx, y_stone - geo['stone_thk']/2), 
    #                  tool.config['text']['STONE_NOTE'].format(int(geo['stone_thk'])))
    
    # tool.add_mleader((tx, y_lev + geo['level_thk']/2), (lx, y_lev + geo['level_thk']/2), 
    #                  tool.config['text']['LEVELLING_NOTE'].format(int(geo['level_thk'])))
    # tool.add_mleader((tx, y_base + geo['T']/2), (lx, y_base + geo['T']/2+50), 
    #                  tool.config['text']['BASE_CONCRETE_NOTE'].format(int(geo['T'])))
    # tool.add_mleader((tx-geo['pos'][0], y_base_top + geo['Hg']/2), (lx, y_base_top + geo['Hg']/2), 
    #                  tool.config['text']['GETA_CONCRETE_NOTE'].format(int(geo['T'])))
    

    # 4. Dimensions (Stacked on Left)
    d_off = tool.config['dim']['DimOffset']
    dx = ox-d_off
    dim_y = oy - d_off
    # Stone
    tool.add_dim_rotated((ox, y_stone), (ox, y_lev), (dx, (y_stone+y_lev)/2))
    # Levelling
    tool.add_dim_rotated((ox, y_lev), (ox, y_base), (dx, (y_lev+y_base)/2))
    # Base
    tool.add_dim_rotated((ox, y_base), (ox, y_base_top), (dx, (y_base+y_base_top)/2))
    # Geta
    if geo['pos']:
        tool.add_dim_rotated((ox, y_base_top), (ox, y_geta_top), (dx, y_base_top + geo['Hg']/2))
    # Total
    tool.add_dim_rotated((ox, y_stone), (ox, y_geta_top), (dx-200, y_stone +y_geta_top))
    #horizontal
    tool.add_dim_rotated((ox, oy), (ox+B, oy), (ox + B/2, dim_y))

    # 5. Title Block
    # tool.add_title_block(ox + B + 2000, oy)

    return {"STONE": st_ent, "LEVELLING": lv_ent}




# ==============================================================================
# 4. MAIN ORCHESTRATOR
# ==============================================================================
def main():
    pythoncom.CoInitialize()
    try:
        config = load_excel_parameters()
        geo = config['geo']
        tool = AcadTool(config)
        tool.setup_layers()

        # Origins
        plan_org = (config['gen']['Origin_X'], config['gen']['Origin_Y'])
        front_org = (plan_org[0], plan_org[1] + geo['dist_y'])
        side_org = (plan_org[0] + geo['dist_x'], plan_org[1] + geo['dist_y'])

        # Draw-Foundation Drawing
        draw_plan_view(tool, geo, plan_org)
        front_ents = draw_front_view(tool, geo, front_org)
        side_ents = draw_side_view(tool, geo, side_org)

      
     
        # Hatch
        if config['gen']['DO_HATCH']:
            print("   applying hatches...")
            time.sleep(0.5)
            for ent_dict in [front_ents, side_ents]:
                tool.safe_hatch(ent_dict.get('STONE'), 'STONE')
                tool.safe_hatch(ent_dict.get('LEVELLING'), 'LEVELLING')


         # Rabar Origins
        y_offset_rebar=config['rebar']['REBAR_DRAWING_OFFSET']
        plan_org_rebar = (config['gen']['Origin_X'], config['gen']['Origin_Y']+y_offset_rebar)
        front_org_rebar = (plan_org[0], plan_org[1] + geo['dist_y']+y_offset_rebar)
        side_org_rebar = (plan_org[0] + geo['dist_x'], plan_org[1] + geo['dist_y']+y_offset_rebar)
       
        # # Draw-Reinforcement Drawing
        # draw_plan_view_rebar(tool, geo, plan_org_rebar)
        # front_ents = draw_front_view_rebar(tool, geo, front_org_rebar)
        # side_ents = draw_side_view_rebar(tool, geo, side_org_rebar)


        # Finalize
        print("   finalizing...")
        time.sleep(0.5)
        try: tool.acad.doc.SendCommand("._ZOOM _E \n")
        except: pass
        print("✅ Automation Complete.")

    except Exception as e:
        print(f"❌ Fatal Error: {e}")
        traceback.print_exc()
    finally:
        pythoncom.CoUninitialize()

if __name__ == "__main__":
    main()