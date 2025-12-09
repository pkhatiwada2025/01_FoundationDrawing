#drawing_backend.py

import math
import time
import pythoncom
from pyautocad import Autocad, aDouble, APoint
from config_schema import ProjectConfig, LayerConfig
from structural_components import DrawingEntity, ConcreteRect, RebarUBar, RebarLine, GenericLine

class AutocadBackend:
    def __init__(self, config: ProjectConfig):
        self.config = config
        self.acad = Autocad(create_if_not_exists=True)
        self.ms = self.acad.doc.ModelSpace
        
    def setup_layers(self):
        """
        Creates layers ONLY if they don't exist. 
        Preserves existing colors/settings.
        Warns if linetypes are missing.
        """
        print("🎨 Setting up layers...")
        acad_layers = self.acad.doc.Layers
        
        for key, layer_conf in self.config.layers.items():
            try:
                # 1. Try to find the layer
                # If this works, the layer exists, and we SKIP modification.
                lay = acad_layers.Item(layer_conf.name_jp)
                
            except:
                # 2. Layer is missing. Create it.
                lay = acad_layers.Add(layer_conf.name_jp)
                lay.Color = layer_conf.color
                
                # 3. Handle Linetype (Only for new layers)
                ltype_name = layer_conf.linetype
                
                if ltype_name and ltype_name.lower() != "continuous":
                    # Step A: Try to Load it from AutoCAD's file
                    try:
                        self.acad.doc.Linetypes.Load(ltype_name, "acad.lin")
                    except:
                        # It might already be loaded, or file not found. We continue.
                        pass
                    
                    # Step B: Try to Apply it to the Layer
                    try:
                        lay.Linetype = ltype_name
                    except Exception as e:
                        # Step C: If it fails, TELL THE USER
                        print(f"   ⚠️ Warning: Could not set linetype '{ltype_name}' for layer '{layer_conf.name_jp}'")
        
    
    # --- GENERIC DRAWING PRIMITIVES ---
    def draw_entity(self, entity: DrawingEntity):
        layer_name = self.config.layers[entity.layer_key].name_jp
        
        if isinstance(entity, ConcreteRect):
            points = entity.get_corners()
            pline = self._draw_polyline_primitive(points, layer_name, close=True)
            if entity.hatch_key and self.config.general.get('DO_HATCH'):
                self._apply_hatch(pline, entity.hatch_key)
                
        elif isinstance(entity, RebarUBar):
            polys = entity.get_polylines() 
            for pts in polys:
                self._draw_polyline_primitive(pts, layer_name, close=False)
                
        elif isinstance(entity, RebarLine):
            pts = entity.get_geometry()
            self._draw_line_primitive(pts[0], pts[1], layer_name)
        
        elif isinstance(entity, GenericLine):
            self._draw_line_primitive(entity.start, entity.end, layer_name)
            

    # --- LOW LEVEL IMPLEMENTATION ---
    def _draw_polyline_primitive(self, points, layer_name, close=True):
        flat_data = []
        for x, y in points: flat_data.extend([x, y])
        pline = self.ms.AddLightWeightPolyline(aDouble(flat_data))
        pline.Closed = close
        pline.Layer = layer_name
        return pline

    def _draw_line_primitive(self, p1, p2, layer_name):
        line = self.ms.AddLine(aDouble([p1[0], p1[1], 0]), aDouble([p2[0], p2[1], 0]))
        line.Layer = layer_name
        return line
    
    def _apply_hatch(self, poly_ent, hatch_key):
        """
        Applies hatch using LISP. 
        Includes 'Retry Logic' to handle AutoCAD 'Call Rejected' errors.
        """
        hatch_conf = self.config.hatches.get(hatch_key)
        if not hatch_conf: return
        
        # Get the Layer Name safely
        hatch_layer = self.config.layers['HATCH'].name_jp
        
        try:
            handle = poly_ent.Handle
            
            # Construct the LISP command
            # 1. Set Layer
            # 2. Run Hatch (-HATCH Pattern Scale Angle Select_Object)
            # 3. Reset Layer to 0
            cmd = (f'(setvar "CLAYER" "{hatch_layer}") '
                   f'_-HATCH P {hatch_conf["pattern"]} {hatch_conf["scale"]} {hatch_conf["angle"]} '
                   f'S (handent "{handle}") \n\n'
                   f'(setvar "CLAYER" "0") \n')
            
            # --- ROBUSTNESS: Retry Loop ---
            # Try 3 times before giving up.
            for attempt in range(3):
                try:
                    self.acad.doc.SendCommand(cmd)
                    time.sleep(0.1) # Small pause to let AutoCAD finish
                    return # Success! Exit the function.
                except Exception as e:
                    # Check if it is the specific "Busy" error
                    if "rejected" in str(e).lower():
                        time.sleep(0.5) # Wait half a second and try again
                        continue
                    else:
                        print(f"Hatch Error (Attempt {attempt+1}): {e}")
                        return
                        
        except Exception as e:
            print(f"Hatch Critical Error: {e}")

    # def _apply_hatch(self, poly_ent, hatch_key):
    #     hatch_conf = self.config.hatches.get(hatch_key)
    #     if not hatch_conf: return
    #     hatch_layer = self.config.layers['HATCH'].name_jp
    #     try:
    #         handle = poly_ent.Handle
    #         cmd = (f'(setvar "CLAYER" "{hatch_layer}") '
    #                f'_-HATCH P {hatch_conf["pattern"]} {hatch_conf["scale"]} {hatch_conf["angle"]} '
    #                f'S (handent "{handle}") \n\n'
    #                f'(setvar "CLAYER" "0") \n')
    #         self.acad.doc.SendCommand(cmd)
    #         time.sleep(0.1)
    #     except Exception as e: pass

    # --- ANNOTATIONS ---
    def draw_dimension(self, p1, p2, loc_pt, layer_key="DIM", orientation=None, text_override=None):
        if not self.config.general.get('DO_DIMENSIONS'): return
        layer_name = self.config.layers[layer_key].name_jp
        # --- ANGLE LOGIC ---
        if orientation == "horizontal":
            angle = 0
        elif orientation == "vertical":
            angle = 1.57079632679  # math.pi / 2
        else:
            angle = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        try:
            dim = self.ms.AddDimRotated(APoint(p1[0], p1[1]), APoint(p2[0], p2[1]), APoint(loc_pt[0], loc_pt[1]), angle)
            dim.Layer = layer_name
            dim.ArrowheadSize = self.config.dimensions['ArrowSize']
            dim.TextHeight = self.config.dimensions['TextHeight']
            if text_override: dim.TextOverride = text_override
        except Exception as e: print(f"Dim Error: {e}")

    def draw_grouped_dimensions(self, points, loc_fixed, loc_variable, orientation="horizontal", group_threshold=3):
        """
        Smart Dimensioning: Groups equal segments (e.g. '3 @ 200 = 600').
        """
        unique_pts = sorted(list(set(points)))
        if len(unique_pts) < 2: return

        # 1. Calculate Segments
        segments = []
        for i in range(len(unique_pts) - 1):
            p1, p2 = unique_pts[i], unique_pts[i+1]
            dist = round(abs(p2 - p1), 1)
            segments.append({'start': p1, 'end': p2, 'dist': dist})

        # 2. Group Consecutive
        if not segments: return
        grouped_segments = []
        current_group = [segments[0]]
        
        for i in range(1, len(segments)):
            if segments[i]['dist'] == current_group[-1]['dist']:
                current_group.append(segments[i])
            else:
                grouped_segments.append(current_group)
                current_group = [segments[i]]
        grouped_segments.append(current_group)

        # 3. Draw
        for group in grouped_segments:
            count = len(group)
            dist_val = group[0]['dist']
            start_pt, end_pt = group[0]['start'], group[-1]['end']
            
            # Determine coordinates
            if orientation == "horizontal":
                # Points are X values
                p1 = (start_pt, loc_fixed)
                p2 = (end_pt, loc_fixed)
                text_pt = ((start_pt+end_pt)/2, loc_variable)
            else:
                # Points are Y values
                p1 = (loc_fixed, start_pt)
                p2 = (loc_fixed, end_pt)
                text_pt = (loc_variable, (start_pt+end_pt)/2)

            # Decide: Group or Single?
            if count >= group_threshold:
                total_dist = sum(s['dist'] for s in group)
                txt = f"{count} @ {int(dist_val)} = {int(total_dist)}"
                self.draw_dimension(p1, p2, text_pt, "DIM", text_override=txt)
            else:
                # Draw individually
                for seg in group:
                    if orientation == "horizontal":
                        sp1, sp2 = (seg['start'], loc_fixed), (seg['end'], loc_fixed)
                        stxt = ((seg['start']+seg['end'])/2, loc_variable)
                    else:
                        sp1, sp2 = (loc_fixed, seg['start']), (loc_fixed, seg['end'])
                        stxt = (loc_variable, (seg['start']+seg['end'])/2)
                    self.draw_dimension(sp1, sp2, stxt, "DIM")

    def draw_text(self, content, insert_pt, scale=1.0, justify="middle", underline=False, layer_key="TEXT"):
        # 1. Config Check
        if not self.config.general.get('DO_TEXT'): return
        
        # 2. Layer Lookup (Safe)
        layer_name = self.config.layers[layer_key].name_jp
        
        # 3. Justification Logic (With .lower() restoration!)
        justify_map = {
            "top_left": 1, "top_middle": 2, "top_right": 3, 
            "left": 4, "center": 4, "middle": 5, "right": 6, 
            "bottom_left": 7, "bottom_middle": 8, "bottom_right": 9
        }
        # Restoration: .lower() ensures "Middle" and "middle" both work
        attach_pt = justify_map.get(justify.lower(), 5)
        
        try:
            txt_str = f"\\L{content}\\l" if underline else content
            
            # Note: insert_pt is a tuple (x, y)
            mtext = self.ms.AddMText(APoint(insert_pt[0], insert_pt[1]), 0, txt_str)
            
            mtext.Layer = layer_name
            mtext.Height = float(self.config.dimensions['TextHeight']) * scale
            mtext.AttachmentPoint = attach_pt
            mtext.InsertionPoint = APoint(insert_pt[0], insert_pt[1])
        except Exception as e: 
            print(f"Text Error: {e}")
    
    # def draw_text(self, content, insert_pt, scale=1.0, justify="middle", underline=False, layer_key="TEXT"):
    #     if not self.config.general.get('DO_TEXT'): return
    #     layer_name = self.config.layers[layer_key].name_jp
    #     justify_map = {"top_left": 1, "top_middle": 2, "top_right": 3, "left": 4, "middle": 5, "right": 6, "bottom_left": 7, "bottom_middle": 8, "bottom_right": 9}
    #     attach_pt = justify_map.get(justify, 5)
    #     try:
    #         txt_str = f"\\L{content}\\l" if underline else content
    #         mtext = self.ms.AddMText(APoint(insert_pt[0], insert_pt[1]), 0, txt_str)
    #         mtext.Layer = layer_name
    #         mtext.Height = float(self.config.dimensions['TextHeight']) * scale
    #         mtext.AttachmentPoint = attach_pt
    #         mtext.InsertionPoint = APoint(insert_pt[0], insert_pt[1])
    #     except Exception as e: print(f"Text Error: {e}")

    def draw_mleader(self, target_pt, landing_pt, text, layer_key="TEXT"):
        if not self.config.general.get('DO_LEADERS'): return
        layer_name = self.config.layers[layer_key].name_jp
        is_going_left = landing_pt[0] < target_pt[0]
        shoulder_len = float(self.config.dimensions.get('LeaderShoulderLength', 200))
        text_x = landing_pt[0] - shoulder_len if is_going_left else landing_pt[0] + shoulder_len
        points = aDouble([target_pt[0], target_pt[1], 0.0, landing_pt[0], landing_pt[1], 0.0, text_x, landing_pt[1], 0.0])
        try:
            mleader = self.ms.AddMLeader(points, 0)
            mleader.TextString = str(text)
            mleader.Layer = layer_name
            mleader.TextHeight = float(self.config.dimensions['TextHeight'])
            mleader.ArrowheadSize = float(self.config.dimensions['ArrowSize'])
            mleader.TextJustify = 3 if is_going_left else 1
        except Exception as e: print(f"Leader Error: {e}")
