#drawing_eigine.py

import math
import time
from pyautocad import Autocad, aDouble, APoint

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
            linetype = info.get('linetype')
            try:
                # Option A: Layer Exists (Do nothing, respect existing)
                acad_layers.Item(jp_name)
                # print(f"   Using existing layer: {jp_name}")
            except:
                # Option B: Create new, and set properties here only
                lay = acad_layers.Add(jp_name)               
                lay.Color = color
                # if 'linetype' in info:
                # lay.Linetype = info['linetype'] 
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
                

    # --- BASIC DRAWING HELPERS ---
    def draw_polyline(self, points, layer_key, close=True):
        flat_data = []
        for x, y in points: flat_data.extend([x, y])
        pline = self.ms.AddLightWeightPolyline(aDouble(flat_data))
        pline.Closed = close
        pline.Layer = self.get_layer_name(layer_key)
        return pline
    
    def draw_multiple_polylines(self, poly_data_list, layer_key, close=True):
        """
        Draws multiple polylines in one go.
        Args:
            poly_data_list: A List of Lists of Points.
                            Example: [ 
                                [(x1,y1), (x2,y2), ...],  # Polyline 1
                                [(x5,y5), (x6,y6), ...],  # Polyline 2
                            ]
            layer_key: Layer name from config.
            close: Boolean (True/False) to close all shapes.
            
        Returns:
            list: List of created polyline entities.
        """
        created_ents = []
        for points in poly_data_list:            
            pline = self.draw_polyline(points, layer_key, close=close)
            created_ents.append(pline)            
        return created_ents

    def draw_rebar_double_u_cage(self, x_left, y_bottom, x_right, y_top, layer_key):
        """
        Draws two U-bars facing each other to form a cage (Plan/Front/Side main reinforcement).
        """
        # Lower U-Bar (Floor)
        # Points: Top-Left -> Bottom-Left -> Bottom-Right -> Top-Right
        pl_bottom = [
            (x_left, y_top), 
            (x_left, y_bottom), 
            (x_right, y_bottom), 
            (x_right, y_top)
        ]
        
        # Upper U-Bar (Ceiling)
        # Points: Bottom-Left -> Top-Left -> Top-Right -> Bottom-Right
        pl_top = [
            (x_left, y_bottom),
            (x_left, y_top),
            (x_right, y_top),
            (x_right, y_bottom)
        ]
        
        self.draw_multiple_polylines([pl_bottom, pl_top], layer_key, close=False)
    
    def draw_rebar_stirrup_with_feet(self, x1, y1, x2, y2, foot_length, layer_key):
        """
        Draws an inverted U-Bar with outward bent feet (6 Points).
        Used for Geta Stirrups in Side View.
        
        x1, y1: Bottom-Left coordinate of the VERTICAL leg.
        x2, y2: Top-Right coordinate of the VERTICAL leg.
        """
        points = [
            (x1 - foot_length, y1), # Left Toe
            (x1, y1),               # Left Heel
            (x1, y2),               # Top Left
            (x2, y2),               # Top Right
            (x2, y1),               # Right Heel
            (x2 + foot_length, y1)  # Right Toe
        ]
        self.draw_polyline(points, layer_key, close=False)
    
    def draw_line(self, p1, p2, layer_key):
        line = self.ms.AddLine(aDouble([p1[0], p1[1], 0]), aDouble([p2[0], p2[1], 0]))
        line.Layer = self.get_layer_name(layer_key)
        return line
    
    def draw_multiple_lines(self, line_data, layer_key):
        """
        Draws multiple independent lines in one go.
        Args:
            line_data: List of tuples [ ((x1,y1), (x2,y2)), ... ]
            layer_key: Layer name from config
        """
        created_lines = []
        for p1, p2 in line_data:
            line = self.draw_line(p1, p2, layer_key)
            created_lines.append(line)
        return created_lines

    def draw_rectangle(self, x1, y1, x2, y2, layer_key):
        return self.draw_polyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], layer_key, close=True)
    
    def place_linear_bars(self, positions_list, start_val, end_val, layer_key, orientation="vertical"):
        """
        Draws straight rebar lines at specific positions.
        """
        lines_data = []
        if orientation == "vertical":
            # positions are X-coordinates. Lines run vertically (Y1 to Y2).
            for x in positions_list:
                lines_data.append([(x, start_val), (x, end_val)])
        else:
            # positions are Y-coordinates. Lines run horizontally (X1 to X2).
            for y in positions_list:
                lines_data.append([(start_val, y), (end_val, y)])
        
        self.draw_multiple_lines(lines_data, layer_key)
    
    # def place_linear_bars(self, positions, start_limit, end_limit, layer, orientation="vertical"):
    #     """
    #     Draws a batch of straight rebar lines.
    #     """
    #     lines_data = []
    #     for pos in positions:
    #         if orientation == "vertical":
    #             p1 = (pos, start_limit)
    #             p2 = (pos, end_limit)
    #         else: # horizontal
    #             p1 = (start_limit, pos)
    #             p2 = (end_limit, pos)
    #         lines_data.append((p1, p2))
        
    #     self.draw_multiple_lines(lines_data, layer)

    # --- ANNOTATION HELPERS ---
    def add_view_label(self, content, insert_x, insert_y, scale=1.0, justify="middle", underline=False, layer_key=None):
        if not self.config['gen']['DO_TEXT']: return
        
        # Map justification string to AutoCAD AttachmentPoints
        justify_map = {"top_left": 1, "top_middle": 2, "top_right": 3, "left": 4, "middle": 5, "right": 6, "bottom_left": 7, "bottom_middle": 8, "bottom_right": 9}
        # Fallback safety
        attach = justify_map.get(justify.lower(), 5)
        try:
            mtext = self.ms.AddMText(APoint(insert_x, insert_y), 0, content)
            mtext.TextString = f"\\L{content}\\l" if underline else content
            mtext.Height = float(self.config['dim']['TextHeight']) * scale
            target_key = layer_key if layer_key is not None else "TEXT"
            mtext.Layer = self.get_layer_name(target_key)
            mtext.AttachmentPoint = attach
            mtext.InsertionPoint = APoint(insert_x, insert_y)
        except Exception as e: print(f"Text Label error: {e}")

    def add_dim_rotated(self, p1, p2, text_pt, layer_key="DIM"):
        if not self.config['gen']['DO_DIMENSIONS']: return
        try:
            angle = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
            dim = self.ms.AddDimRotated(APoint(p1[0], p1[1]), APoint(p2[0], p2[1]), APoint(text_pt[0], text_pt[1]), angle)
            dim.Layer = self.get_layer_name(layer_key)
            dim.ArrowheadSize = float(self.config['dim']['ArrowSize'])
            dim.TextHeight = float(self.config['dim']['TextHeight'])
            return dim
        except Exception as e: print(f"Dim error: {e}")

    def add_chain_dimensions(self, points, dim_line_pos,text_pos,orientation="horizontal", layer_key="DIM"):
        """
        Draws a chain of dimensions between a list of points.
        Args:
            points: List of values (x coordinates if horizontal, y if vertical)
            dim_line_pos: The fixed value (Y for horiz, X for vert) where the dim line sits.
            orientation: "horizontal" or "vertical"
        """
        if not self.config['gen']['DO_DIMENSIONS'] or len(points) < 2:
            return

        # d_off = self.config['dim']['DimOffset']
        unique_points = sorted(list(set(points)))
        # Loop through points: 0 to N-1
        for i in range(len(unique_points) - 1):
            val1 = unique_points[i]
            val2 = unique_points[i+1]
            mid_val = (val1 + val2) / 2
            
            if orientation == "horizontal":
                # Points are X values, dim_line_pos is Y
                p1 = (val1, dim_line_pos) # Object Point 1
                p2 = (val2, dim_line_pos) # Object Point 2
                text_pt = (mid_val, text_pos) # Text location
                self.add_dim_rotated(p1, p2, text_pt, layer_key)
            
            elif orientation == "vertical":
                # Points are Y values, dim_line_pos is X
                p1 = (dim_line_pos, val1)
                p2 = (dim_line_pos, val2)
                text_pt = (text_pos, mid_val)
                self.add_dim_rotated(p1, p2, text_pt, layer_key)
                
                
                
    
    def add_grouped_chain_dimensions(self, points_list, loc_fixed, loc_variable, orientation="horizontal", group_threshold=3):
        """
        Draws chain dimensions, but groups consecutive equal segments.
        Example: Instead of 200, 200, 200 -> "3 @ 200 = 600"
        
        Parameters:
        group_threshold: Minimum repeats to trigger grouping. 
                         Default is 3. (So 2 repeats will still draw as 200, 200).
        """
        # 1. Clean and Sort Points
        unique_pts = sorted(list(set(points_list)))
        if len(unique_pts) < 2: return

        # 2. Calculate Segments
        # We store: {'start': 0, 'end': 200, 'dist': 200}
        segments = []
        for i in range(len(unique_pts) - 1):
            p1 = unique_pts[i]
            p2 = unique_pts[i+1]
            # Round to 1 decimal to ensure floating point math doesn't mess up equality checks
            dist = round(abs(p2 - p1), 1) 
            segments.append({'start': p1, 'end': p2, 'dist': dist})

        # 3. Group Consecutive Identical Segments
        grouped_segments = []
        if not segments: return

        current_group = [segments[0]]
        
        for i in range(1, len(segments)):
            # Check if this segment distance equals the previous one
            if segments[i]['dist'] == current_group[-1]['dist']:
                current_group.append(segments[i])
            else:
                # Value changed, save current group and start new one
                grouped_segments.append(current_group)
                current_group = [segments[i]]
        # Append the final group
        grouped_segments.append(current_group)

        # 4. Draw Dimensions
        for group in grouped_segments:
            count = len(group)
            dist_val = group[0]['dist']
            
            # --- DECISION: Group or Individual? ---
            if count >= group_threshold:
                # DRAW AS GROUP (e.g., "4 @ 200 = 800")
                total_dist = sum(s['dist'] for s in group)
                start_pt = group[0]['start']
                end_pt = group[-1]['end']
                
                # Create Text Override string
                # <> represents the measured value (Autocad default), but we want to override it completely.
                # However, usually we explicit text:
                dim_text = f"{count} @ {int(dist_val)} = {int(total_dist)}"
                
                # Determine points based on orientation
                if orientation == "horizontal":
                    p1, p2 = (start_pt, loc_variable), (end_pt, loc_variable)
                    text_pt = ((start_pt + end_pt)/2, loc_variable)
                else: # vertical
                    p1, p2 = (loc_fixed, start_pt), (loc_fixed, end_pt)
                    text_pt = (loc_fixed, (start_pt + end_pt)/2)

                # Draw ONE dimension spanning the whole group
                dim = self.add_dim_rotated(p1, p2, text_pt)
                if dim:
                    dim.TextOverride = dim_text
            
            else:
                # DRAW INDIVIDUALLY (e.g., 200 | 200)
                for seg in group:
                    if orientation == "horizontal":
                        p1, p2 = (seg['start'], loc_variable), (seg['end'], loc_variable)
                        text_pt = ((seg['start'] + seg['end'])/2, loc_variable)
                    else:
                        p1, p2 = (loc_fixed, seg['start']), (loc_fixed, seg['end'])
                        text_pt = (loc_fixed, (seg['start'] + seg['end'])/2)
                    
                    # Draw standard dim (no override)
                    self.add_dim_rotated(p1, p2, text_pt)
                
    def add_chain_dimensions_rotated(self, point_list, dim_offset, layer_key="DIM"):
        """
        Chain dimensions along a rotated/inclined path.
        point_list: [(x1,y1), (x2,y2), ...]
        dim_offset: perpendicular offset distance
        """
        if not self.config['gen']['DO_DIMENSIONS'] or len(point_list) < 2:
             return

        # Loop through each segment
        for i in range(len(point_list) - 1):
            p1 = point_list[i]
            p2 =  point_list[i+1]

            # Find direction angle of segment
            angle = math.atan2(p2[1] - p1[1], p2[0] - p1[0])

            # Perpendicular offset direction
            nx = -math.sin(angle)
            ny =  math.cos(angle)

            # Text position is midpoint + offset
            mid_x = (p1[0] + p2[0]) / 2
            mid_y = (p1[1] + p2[1]) / 2

            text_pt = (
            mid_x + nx * dim_offset,
            mid_y + ny * dim_offset
            )
            # Call your existing dim function
            self.add_dim_rotated(p1, p2, text_pt, layer_key)

    def add_mleader(self, target_pt, landing_pt, text, layer_key="TEXT"):
        if not self.config['gen']['DO_LEADERS']: return
        try:
            is_going_left = landing_pt[0] < target_pt[0]
            shoulder_length =150  # Length of the underline
            # shoulder_length = max(float(self.config['dim']['LeaderShoulderLength']), 150)
            # shoulder_length = float(self.config['dim']['LeaderShoulderLength']) 
            text_connect_x = landing_pt[0] - shoulder_length if is_going_left else landing_pt[0] + shoulder_length
            
            pts = aDouble([target_pt[0], target_pt[1], 0.0, landing_pt[0], landing_pt[1], 0.0, text_connect_x, landing_pt[1], 0.0])
            leader = self.ms.AddMLeader(pts, 0)
            leader.TextString = str(text)
            leader.Layer = self.get_layer_name(layer_key)
            leader.TextHeight = float(self.config['dim']['TextHeight'])
            leader.ArrowheadSize = float(self.config['dim']['ArrowSize'])
            leader.TextJustify = 3 if is_going_left else 1
            leader.TextLeftAttachmentType = 1
            leader.TextRightAttachmentType = 1
            try: leader.LandingGap = float(self.config['dim']['LeaderLandingGap'])
            except: pass
            return leader
        except Exception as e: print(f"Leader error: {e}")
        
    def hatch(self, poly_ent, hatch_key, layer_name=None):
        """
        Safely hatch a polyline.
        Args:
        poly_ent: Polyline object to hatch
        hatch_key: Key to look up hatch config
        layer_name: Optional layer name; defaults to "HATCH"
        """
        if not self.config['gen']['DO_HATCH'] or poly_ent is None: return

        try: handle = poly_ent.Handle
        except: return

        h_conf = self.config['hatches'].get(hatch_key)
        if not h_conf:return
        # Use provided layer or default
        if layer_name is None:layer_name = self.get_layer_name("HATCH")
        else: layer_name = self.get_layer_name(layer_name)

         # Build AutoCAD command
        cmd = (
                 f'(setvar "CLAYER" "{layer_name}") '
                 f'_-HATCH P {h_conf["pattern"]} {h_conf["scale"]} {h_conf["angle"]} '
                 f'S (handent "{handle}") \n\n'
                 f'(setvar "CLAYER" "0") \n' )

          # Retry logic for "Call Rejected"
        for _ in range(3):
            try:
                time.sleep(0.2)
                self.acad.doc.SendCommand(cmd)
                return
            except Exception as e:
                if "rejected" in str(e):time.sleep(1)
                else: return


    def safe_hatch(self, poly_ent, hatch_key):
        if not self.config['gen']['DO_HATCH'] or poly_ent is None: return
        try: handle = poly_ent.Handle
        except: return 
        h_conf = self.config['hatches'].get(hatch_key)
        if not h_conf: return
        layer_name = self.get_layer_name("HATCH")
        cmd = (f'(setvar "CLAYER" "{layer_name}") '
               f'_-HATCH P {h_conf["pattern"]} {h_conf["scale"]} {h_conf["angle"]} S (handent "{handle}") \n\n'
               f'(setvar "CLAYER" "0") \n')
        for _ in range(3):
            try:
                time.sleep(0.2)
                self.acad.doc.SendCommand(cmd)
                return
            except Exception as e:
                if "rejected" in str(e): time.sleep(1)
                else: return

    # ==========================================
    # GEOMETRY HELPERS
    # ==========================================
    def draw_concrete_plan(self, geo, origin, layer_override="BASE"):
        ox, oy = origin
        self.draw_rectangle(ox, oy, ox+geo['L'], oy+geo['B'], layer_override)
        for pos in geo['pos']:
            self.draw_rectangle(ox, oy+pos, ox+geo['L'], oy+pos+geo['Bg'], "GETA")

    def draw_concrete_front(self, geo, origin, layer_override="BASE"):
        ox, oy = origin
        y_base = oy + geo['stone_thk'] + geo['level_thk']
        y_base_top = y_base + geo['T']
        self.draw_rectangle(ox, y_base, ox+geo['L'], y_base_top, layer_override)
        if geo['pos']:
            self.draw_rectangle(ox, y_base_top, ox+geo['L'], y_base_top+geo['Hg'], "GETA")

    def draw_subbase_front(self, geo, origin):
        ox, oy = origin
        y_stone = oy
        y_lev = y_stone + geo['stone_thk']
        y_base = y_lev + geo['level_thk']
        st = self.draw_rectangle(ox, y_stone, ox+geo['L'], y_lev, "STONE")
        lv = self.draw_rectangle(ox, y_lev, ox+geo['L'], y_base, "LEVELLING")
        return st, lv

    def draw_concrete_side(self, geo, origin, layer_override="BASE"):
        ox, oy = origin
        y_base = oy + geo['stone_thk'] + geo['level_thk']
        y_base_top = y_base + geo['T']
        y_geta_top = y_base_top + geo['Hg']
        B = geo['B']
        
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
        self.draw_polyline(pts, layer_override, close=True)

    def draw_subbase_side(self, geo, origin):
        ox, oy = origin
        y_stone = oy
        y_lev = y_stone + geo['stone_thk']
        st = self.draw_rectangle(ox, y_stone, ox+geo['B'], y_lev, "STONE")
        lv = self.draw_rectangle(ox, y_lev, ox+geo['B'], y_lev+geo['level_thk'], "LEVELLING")
        return st, lv

    # ==========================================
    # DIMENSION HELPERS
    # ==========================================
    def add_plan_dimensions(self, geo, origin):
        ox, oy = origin
        L, B = geo['L'], geo['B']
        d_off = self.config['dim']['DimOffset']
        
        # Horizontal
        dim_y = oy + B + d_off
        self.add_dim_rotated((ox, oy+B), (ox+L, oy+B), (ox + L/2, dim_y))

        # Vertical (Detail Loop)
        dim_x = ox - d_off
        cur_y = oy
        for pos in geo['pos']:
            next_y = oy + pos
            self.add_dim_rotated((ox, cur_y), (ox, next_y), (dim_x, (cur_y+next_y)/2))
            self.add_dim_rotated((ox, next_y), (ox, next_y+geo['Bg']), (dim_x, next_y + geo['Bg']/2))
            cur_y = next_y + geo['Bg']
        self.add_dim_rotated((ox, cur_y), (ox, oy+B), (dim_x, (cur_y + oy+B)/2))
        self.add_dim_rotated((ox, oy), (ox, oy+B), (dim_x - 200, oy + B/2))

    def add_vertical_stack_dims(self, geo, origin, include_subbase=True):
        ox, oy = origin
        d_off = self.config['dim']['DimOffset']
        dx = ox - d_off
        
        
        y_stone = oy
        y_lev = y_stone + geo['stone_thk']
        y_base = y_lev + geo['level_thk']
        y_base_top = y_base + geo['T']
        
        if include_subbase:
            self.add_dim_rotated((ox, y_stone), (ox, y_lev), (dx, (y_stone+y_lev)/2))
            self.add_dim_rotated((ox, y_lev), (ox, y_base), (dx, (y_lev+y_base)/2))
            bottom_ref = y_stone
        else:
            bottom_ref = y_base

        self.add_dim_rotated((ox, y_base), (ox, y_base_top), (dx, (y_base+y_base_top)/2))
        
        top_ref = y_base_top
        if geo['pos']:
            top_ref = y_base_top + geo['Hg']
            self.add_dim_rotated((ox, y_base_top), (ox, top_ref), (dx, (y_base_top+top_ref)/2))
            
        self.add_dim_rotated((ox, bottom_ref), (ox, top_ref), (dx-200, (bottom_ref+top_ref)/2))
        
        
        
    def add_title_block(self, insert_x, insert_y):
        if not self.config['gen']['DO_TEXT']: return
        # Simple Title Block Rectangle
        w, h = 1200, 350
        self.draw_rectangle(insert_x, insert_y, insert_x + w, insert_y + h, "TEXT")
        # North Arrow (Triangle)
        nx, ny = insert_x - 200, insert_y + 100
        self.draw_polyline([(nx, ny), (nx+100, ny+200), (nx-100, ny+200)], "TEXT", close=True)
