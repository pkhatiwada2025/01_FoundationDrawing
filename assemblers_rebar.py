from config_schema import ProjectConfig
from drawing_backend import AutocadBackend
from structural_components import RebarUBar, RebarLine, ConcreteRect
import layout_logic as brain

class RebarAssembler:
    def __init__(self, config: ProjectConfig, backend: AutocadBackend):
        self.conf = config
        self.draw = backend
        self.geo = config.geo
        self.dim_conf = config.dimensions
        
        # Common Rebar Config
        self.cover_base = self.conf.rebar['COVER_BASE']
        self.cover_geta=self.conf.rebar['COVER_GETA']
        self.spacing = self.conf.rebar['MAX_REBAR_SPACING']
        self.bar_layer = "REBAR_D13" 
        
        

    def run_all(self):
        print("⛓️  Starting Rebar Detailing Phase (Refined Plan & Dims)...")
        y_off = self.conf.rebar['REBAR_DRAWING_OFFSET']
        p_org = (self.conf.general['Origin_X'], self.conf.general['Origin_Y'] + y_off)
        f_org = (p_org[0], p_org[1] + self.geo.dist_front_view_y)
        s_org = (p_org[0] + self.geo.dist_side_view_x, p_org[1] + self.geo.dist_front_view_y)
        
        self.draw_rebar_plan(p_org)
        self.draw_rebar_front(f_org)
        self.draw_rebar_side(s_org)

    def draw_rebar_plan(self, origin):
        print("   > Rebar Plan...")
        ox, oy = origin
        L, B = self.geo.length, self.geo.width
        # d_off = self.conf.dimensions['DimOffset']
        
        # 1. Concrete Ghost (Base + Geta)
        self.draw.draw_entity(ConcreteRect((ox, oy), L, B, "BASE"))
        for pos in self.geo.beam_positions:
            self.draw.draw_entity(ConcreteRect((ox, oy+pos), L, self.geo.beam_width, "GETA"))
            
        # 2. Dimensions
        d_off1 = self.dim_conf['DimOffset']
        d_off2=self.dim_conf['DimOffset_2']
        # Horizontal (Bottom)
       
        # Vertical (Left side - Detailed)
        dim_x = ox - d_off1
        cur_y = oy
        for pos in self.geo.beam_positions:
            next_y = oy + pos
            self.draw.draw_dimension((ox, cur_y), (ox, next_y), (dim_x, (cur_y+next_y)/2), "DIM")
            self.draw.draw_dimension((ox, next_y), (ox, next_y+self.geo.beam_width), (dim_x, next_y+self.geo.beam_width/2), "DIM")
            cur_y = next_y + self.geo.beam_width
        # Remaining vertical
        self.draw.draw_dimension((ox, cur_y), (ox, oy+B), (dim_x, (cur_y+oy+B)/2), "DIM")

        # 2. Dimensions (Standard)
        self.draw.draw_dimension((ox, oy), (ox+L, oy), (ox+L/2, oy-d_off1-d_off2), "DIM") # Horiz Overall
        self.draw.draw_dimension((ox+L, oy), (ox+L, oy+B), (ox+L+d_off1+d_off2, oy+B/2), "DIM") # Vert Overall

        # 3. Vertical Bars (Distribution along Length X)
        # Area: X=0+Cover to X=L-Cover
        start_x, end_x = ox + self.cover_base, ox + L - self.cover_base
        x_positions, meta_x = brain.calculate_rebar_spacing(start_x, end_x, self.spacing)
        
        # Vertical bars go from Y=oy+cover to Y=oy+B-cover
        y_start, y_end = oy + self.cover_base, oy + B - self.cover_base
        for x in x_positions:
            self.draw.draw_entity(RebarLine((x, y_start), (x, y_end), self.bar_layer))
            
        # 4. Horizontal Bars (Specific Geta Logic)
        cage_x1, cage_x2 = ox + self.cover_base, ox + L - self.cover_base
        
        # We collect Y positions for dimensions
        dim_y_pts = [oy] 
        start_y_gap = oy + self.cover_base
        
        # A. Iterate Geta Beams
        for i, pos in enumerate(self.geo.beam_positions):
            # Geta Geometry
            geta_start_y = oy + pos
            geta_end_y = geta_start_y + self.geo.beam_width
            
            # Geta Rebar Limits (Inside Geta)
            y1_geta = geta_start_y + self.cover_geta
            y2_geta = geta_end_y - self.cover_geta
            
            # 1. Draw Double-U Cage INSIDE this Geta
            self.draw.draw_entity(RebarUBar(cage_x1, y1_geta, cage_x2, y2_geta, self.bar_layer, orientation="double"))
            
            # 2. Draw Straight Bars in the GAP (Before this Geta)
            # Gap is from start_y_gap to y1_geta (start of this cage)
            gap_bars, _ = brain.calculate_rebar_spacing(start_y_gap, y1_geta, self.spacing)
            
            if len(gap_bars) > 0:
                if i == 0:
                    # FIRST GAP (Slab Start -> Geta 1)
                    # Keep the first bar (at Slab Edge).
                    # DROP the last bar (overlaps Geta 1 U-bar).
                    gap_bars = gap_bars[:-1]
                else:
                    # MIDDLE GAP (Geta X -> Geta Y)
                    # DROP the first bar (overlaps Geta X U-bar).
                    # DROP the last bar (overlaps Geta Y U-bar).
                    gap_bars = gap_bars[1:-1]
            
            for y in gap_bars:
                self.draw.draw_entity(RebarLine((cage_x1, y), (cage_x2, y), self.bar_layer))
            
            # Collect Dims
            dim_y_pts.extend(gap_bars)
            # Add Geta Cage dims (Start/End of cage)
            dim_y_pts.append(y1_geta)
            dim_y_pts.append(y2_geta)
            
            # Reset start for next gap (Start from end of this cage)
            start_y_gap = y2_geta
            
        # B. Final Gap (After last Geta)
        last_bars, _ = brain.calculate_rebar_spacing(start_y_gap, oy+B-self.cover_base, self.spacing)
        if len(last_bars) > 0:
            # DROP the first bar (overlaps Last Geta U-bar).
            # Keep the last bar (at Slab Edge).
            last_bars = last_bars[1:]
        for y in last_bars:
            self.draw.draw_entity(RebarLine((cage_x1, y), (cage_x2, y), self.bar_layer))
        dim_y_pts.extend(last_bars)
        dim_y_pts.append(oy+B)

        # 5. Dimensions for Rebar (GROUPED)
        # Horizontal Grouping (Spacing of vertical bars)
        x_dim_pts = [ox, ox+L] + x_positions
        self.draw.draw_grouped_dimensions(x_dim_pts, oy, oy-d_off1, orientation="horizontal")
        
        # Vertical Grouping (Spacing of horizontal bars)
        self.draw.draw_grouped_dimensions(dim_y_pts, ox+L, ox+L+d_off1, orientation="vertical")

        # Title
        self.draw.draw_text(self.conf.text['PLAN_VIEW_NOTE'], (ox+L/2, oy+B+1000), 1.5, underline=True)


    def draw_rebar_front(self, origin):
        print("   > Rebar Front View...")
        ox, oy = origin
        L = self.geo.length
        d_off = self.conf.dimensions['DimOffset']
        
        y_base = oy + self.geo.stone_thk + self.geo.level_thk
        y_base_top = y_base + self.geo.thickness
        y_geta_top = y_base_top + self.geo.beam_height

        # 1. Concrete Ghost
        self.draw.draw_entity(ConcreteRect((ox, y_base), L, self.geo.thickness, "BASE"))
        if self.geo.beam_positions:
            self.draw.draw_entity(ConcreteRect((ox, y_base_top), L, self.geo.beam_height, "GETA"))
        
         # 3. Dimensions        
        d_off1 = self.dim_conf['DimOffset']
        d_off2= self.dim_conf['DimOffset_2']
        dx1 = ox - d_off1
        dx2 = ox - d_off1-d_off2
    
        # Vertical Stack
        #Inner - base slab bottom -GL, GL to base slab top              
        self.draw.draw_dimension((ox, y_base), (ox, y_base_top), (dx1, (y_base+y_base_top)/2), "DIM")
        if self.geo.beam_positions:
             self.draw.draw_dimension((ox, y_base_top), (ox, y_geta_top), (dx1, (y_base_top+y_geta_top)/2), "DIM")
        # Overall Vertical
       
        # Horizontal
        self.draw.draw_dimension((ox, oy), (ox+L, oy), (ox+L/2, oy-d_off1), "DIM")

        # 2. Vertical Bars (Seen as straight lines)
        y_start_v = y_base + self.cover_base
        y_end_v = y_geta_top - self.cover_geta
        start_x, end_x = ox + self.cover_base, ox + L - self.cover_base
        x_positions, _ = brain.calculate_rebar_spacing(start_x, end_x, self.spacing)
        for x in x_positions:
             self.draw.draw_entity(RebarLine((x, y_start_v), (x, y_end_v), self.bar_layer))

        dia = self.conf.rebar['REBAR_DIA']
        available_height = self.geo.thickness - (2 * self.cover_base)
        anchorage_req = 40 * dia
        actual_bend = min(available_height, anchorage_req)
        
        # 3. Horizontal Bars (Seen as U-bars & Lines)
        # Main Base Cage (Double U)
        x1, x2 = ox + self.cover_base, ox + L - self.cover_base
        y1, y2 = y_base + self.cover_base, y_base_top - self.cover_base
        self.draw.draw_entity(RebarUBar(x1, y1, x2, y2, self.bar_layer, orientation="double",bend_length=actual_bend))
        
        # Distribution Bars (Dots/Lines) logic
        # all_y_bars = [y_base, y_base_top, y_geta_top] # Structure reference points
        all_y_bars = [y_base, y_base + self.cover_base, y_geta_top] # Structure reference points
        
        
        # Bars in Base Slab
        # hb_slab, _ = brain.calculate_rebar_spacing(y1, y2, self.spacing)
        # for y in hb_slab:
        #     self.draw.draw_entity(RebarLine((x1, y), (x2, y), self.bar_layer))
        # all_y_bars.extend(hb_slab)
            
        # Bars in Geta
        hb_geta, _ = brain.calculate_rebar_spacing(y2, y_geta_top - self.cover_geta, self.spacing)
        all_y_bars.extend(hb_geta)
        if len(hb_geta) > 0:
            # DROP the first bar (overlaps Last Geta U-bar).
            # Keep the last bar (at Slab Edge).
            hb_geta = hb_geta[1:]
        for y in hb_geta:
            self.draw.draw_entity(RebarLine((x1, y), (x2, y), self.bar_layer))
        

        # 4. Dimensions (GROUPED)
        # Horizontal
        x_dim_pts = [ox, ox+L] + x_positions
        self.draw.draw_grouped_dimensions(x_dim_pts, y_base, y_base-d_off, orientation="horizontal")
        
        # Vertical (Structure + Rebar)
        dx = ox + L
        self.draw.draw_grouped_dimensions(all_y_bars, dx, dx+d_off, orientation="vertical")
        
        # Title
        self.draw.draw_text(self.conf.text['FRONT_VIEW_NOTE'], (ox+L/2, y_geta_top+2000), 1.5, underline=True)

    def draw_rebar_side(self, origin):
        print("   > Rebar Side View (Fixed Geta Longitudinal Bars)...")
        ox, oy = origin
        B = self.geo.width
        d_off = self.conf.dimensions['DimOffset']
        
        y_base = oy + self.geo.stone_thk + self.geo.level_thk
        y_base_top = y_base + self.geo.thickness
        y_geta_top = y_base_top + self.geo.beam_height
        
        # 1. Ghost Concrete
        # self.draw.draw_entity(ConcreteRect((ox, y_base), B, self.geo.thickness, "BASE"))
        # 2. Monolithic Concrete Shape (Original Logic)
        pts = [(ox, y_base), (ox+B, y_base), (ox+B, y_base_top)]
        if not self.geo.beam_positions:
            pts.append((ox, y_base_top))
        else:
            for pos in sorted(self.geo.beam_positions, reverse=True):
                # Geta runs along Length, so in Side View we see the Cut Section (width = B_geta)
                # pos is offset from Plan Origin Y. Side View X corresponds to Plan Y.
                beam_left = ox + pos
                beam_right = ox + pos + self.geo.beam_width
                pts.extend([
                    (beam_right, y_base_top),
                    (beam_right, y_geta_top),
                    (beam_left, y_geta_top),
                    (beam_left, y_base_top)
                ])
            pts.append((ox, y_base_top))        
        # Draw the Polyline
        self.draw._draw_polyline_primitive(pts, self.conf.layers['BASE'].name_jp, close=True)
        
        
        # 4. Concrete geometry Dimensions
        d_off1 = self.dim_conf['DimOffset']
        d_off2= self.dim_conf['DimOffset_2']
        dx1 = ox - d_off1
        dx2 = ox - d_off1-d_off2
        # d_off = self.dim_conf['DimOffset']
        # Vertical Stack        
        self.draw.draw_dimension((ox, y_base), (ox, y_base_top), (dx1, (y_base+y_base_top)/2), "DIM")
        self.draw.draw_dimension((ox, y_base_top), (ox+self.geo.beam_positions[0], y_geta_top), (dx1, (y_base_top+y_geta_top)/2), "DIM", "vertical")
        
        # Horizontal Chain
        curr_x = ox
        dim_y = oy - d_off1
        # Start
        # self.draw.draw_dimension((ox, oy), (ox, oy), (ox, dim_y), "DIM") # Zero point? Or just start chain.
        
        # Replicate old chain logic: [ox, ox+pos, ox+pos+bg, ..., ox+B]
        dim_pts = [ox]
        for pos in self.geo.beam_positions:
            dim_pts.append(ox + pos)
            dim_pts.append(ox + pos + self.geo.beam_width)
        dim_pts.append(ox + B)
        # Using helper to draw chain from points
        self._draw_chain_dimensions(dim_pts, y_geta_top+100, y_geta_top+100+d_off2)

        # Overall Horizontal
        self.draw.draw_dimension((ox, y_base), (ox+B, y_base), (ox+B/2, y_base-d_off1-d_off2), "DIM")
        dia = self.conf.rebar['REBAR_DIA']
        available_height = self.geo.thickness - (2 * self.cover_base)
        anchorage_req = 40 * dia
        actual_bend = min(available_height, anchorage_req)
        
        # 2. Main U-Cage (Base Slab)
        x1, x2 = ox + self.cover_base, ox + B - self.cover_base
        y1, y2 = y_base + self.cover_base, y_base_top - self.cover_base
        self.draw.draw_entity(RebarUBar(x1, y1, x2, y2, self.bar_layer, orientation="double", bend_length=actual_bend))
        
        # 3. Horizontal Distribution & Geta Logic
        dim_x_pts = [ox, ox+B]
        # dim_x_pts_geta_all=[]
        dim_x_pts_geta=[]
        
        
        # We start tracking vertical bars from the Base Slab Bottom
        # y_dims = [y_base, y_base_top, y_geta_top] 
        y_dims = [y_base, y_base + self.cover_base, y_geta_top] 
        
        
        
        start_x_gap = ox + self.cover_base
        dia = self.conf.rebar['REBAR_DIA']
        space_available_left = self.geo.beam_positions[0] +self.cover_geta-  self.cover_base
        # 2. Calculate Foot Length (40d or space)
        foot_len = min(space_available_left, 40 * dia)
        
        
        for i, pos in enumerate(self.geo.beam_positions):
            dim_x_pts_geta.clear()
            geta_x_start = ox + pos
            geta_x_end = geta_x_start + self.geo.beam_width
            dim_x_pts_geta=[geta_x_start,geta_x_end]
            
            # A. Draw Slab Bars in the Gap (Before Geta)
            gap_bars, _ = brain.calculate_rebar_spacing(start_x_gap, geta_x_start + self.cover_geta, self.spacing)
            if len(gap_bars) > 0:
                gap_bars = gap_bars[1:-1]
                
            for x in gap_bars:
                self.draw.draw_entity(RebarLine((x, y1), (x, y2), self.bar_layer))
            dim_x_pts.extend(gap_bars)
                
            start_x_gap = geta_x_end - self.cover_geta 
            
            # B. GETA STIRRUPS (Vertical U)
            sx1, sx2 = geta_x_start + self.cover_geta, geta_x_end - self.cover_geta
            sy1, sy2 = y_base + self.cover_base, y_geta_top - self.cover_geta
            self.draw.draw_entity(RebarUBar(sx1, sy1, sx2, sy2, self.bar_layer, orientation="down",bend_length=foot_len))
            
            dim_x_pts.append(sx1)
            dim_x_pts.append(sx2)
            dim_x_pts_geta.append(sx1)
            dim_x_pts_geta.append(sx2)
            self.draw.draw_grouped_dimensions(dim_x_pts_geta, y_geta_top, y_geta_top+d_off2/2, orientation="horizontal")                   

            # C. GETA LONGITUDINAL BARS (The Missing Piece!)
            # These are horizontal bars INSIDE the Geta, spaced vertically.
            # Range: Top of Slab -> Top of Geta
            
            # Calculate Y positions
            long_bars_y, _ = brain.calculate_rebar_spacing(y_base_top-self.cover_base, sy2, self.spacing)
            # Add these Y-levels to the vertical dimension chain
            y_dims.extend(long_bars_y)
            
            if len(long_bars_y) > 0:
                long_bars_y = long_bars_y[1:-1]
            
            for y in long_bars_y:
                # Draw horizontal line inside the stirrup
                self.draw.draw_entity(RebarLine((sx1, y), (sx2, y), self.bar_layer))
            
            

        # 4. Last Gap (After last Geta)
        last_bars, _ = brain.calculate_rebar_spacing(start_x_gap, ox+B-self.cover_base, self.spacing)
        if len( last_bars) > 0:
                last_bars =  last_bars[1:-1]
        for x in last_bars:
             self.draw.draw_entity(RebarLine((x, y1), (x, y2), self.bar_layer))
        dim_x_pts.extend(last_bars)

        # 5. Dimensions
        # Horizontal (Grouped)
        self.draw.draw_grouped_dimensions(dim_x_pts, y_base, y_base-d_off, orientation="horizontal")
        
        # Vertical (Total Height + Geta Bars)
        dx = ox + B
        self.draw.draw_grouped_dimensions(y_dims, dx, dx+d_off, orientation="vertical")

        # Title
        self.draw.draw_text(self.conf.text['SIDE_VIEW_NOTE'], (ox+B/2, y_geta_top+2000), 1.5, underline=True)
        
    def _draw_chain_dimensions(self, points, ref_level, text_level):
        """Replicates add_chain_dimensions logic."""
        unique = sorted(list(set(points)))
        for i in range(len(unique)-1):
            p1 = (unique[i], ref_level)
            p2 = (unique[i+1], ref_level)
            mid = (unique[i] + unique[i+1]) / 2
            self.draw.draw_dimension(p1, p2, (mid, text_level), "DIM")

    # def draw_rebar_side(self, origin):
    #     print("   > Rebar Side View...")
    #     ox, oy = origin
    #     B = self.geo.width
    #     d_off = self.conf.dimensions['DimOffset']
        
    #     y_base = oy + self.geo.stone_thk + self.geo.level_thk
    #     y_base_top = y_base + self.geo.thickness
    #     y_geta_top = y_base_top + self.geo.beam_height
        
    #     # 1. Ghost
    #     self.draw.draw_entity(ConcreteRect((ox, y_base), B, self.geo.thickness, "BASE"))
        
    #     # 2. Main U-Cage (Base)
    #     x1, x2 = ox + self.cover, ox + B - self.cover
    #     y1, y2 = y_base + self.cover, y_base_top - self.cover
    #     self.draw.draw_entity(RebarUBar(x1, y1, x2, y2, self.bar_layer, orientation="double"))
        
    #     # 3. Horizontal Distribution (Gap Logic along Geta widths)
    #     # In Side view, we look at Geta cross-sections. 
    #     # Plan-Y axis maps to Side-X axis.
        
    #     dim_x_pts = [ox, ox+B]
        
    #     start_x_gap = ox + self.cover
    #     for pos in self.geo.beam_positions:
    #         geta_x_start = ox + pos
    #         geta_x_end = geta_x_start + self.geo.beam_width
            
    #         # Bars in gap before Geta
    #         gap_bars, _ = brain.calculate_rebar_spacing(start_x_gap, geta_x_start + self.cover, self.spacing)
    #         for x in gap_bars:
    #             self.draw.draw_entity(RebarLine((x, y1), (x, y2), self.bar_layer))
    #         dim_x_pts.extend(gap_bars)
                
    #         start_x_gap = geta_x_end - self.cover 
            
    #         # 4. GETA STIRRUPS (Corrected Depth)
    #         # Width: Inside Geta
    #         sx1, sx2 = geta_x_start + self.cover, geta_x_end - self.cover
            
    #         # Height: From BOTTOM of Base Slab to TOP of Geta
    #         sy1 = y_base + self.cover        # <--- FIX: Goes to bottom
    #         sy2 = y_geta_top - self.cover    # Top
            
    #         self.draw.draw_entity(RebarUBar(sx1, sy1, sx2, sy2, self.bar_layer, orientation="down"))
            
    #         # Add dim points for stirrups
    #         dim_x_pts.append(sx1)
    #         dim_x_pts.append(sx2)

    #     # Last Gap
    #     last_bars, _ = brain.calculate_rebar_spacing(start_x_gap, ox+B-self.cover, self.spacing)
    #     for x in last_bars:
    #          self.draw.draw_entity(RebarLine((x, y1), (x, y2), self.bar_layer))
    #     dim_x_pts.extend(last_bars)

    #     # 5. Dimensions
    #     # Horizontal (Grouped)
    #     self.draw.draw_grouped_dimensions(dim_x_pts, y_base, y_base-d_off, orientation="horizontal")
        
    #     # Vertical (Total Height)
    #     # Stirrup height + Base height
    #     y_dims = [y_base, y_base_top, y_geta_top]
    #     dx = ox + B
    #     self.draw.draw_grouped_dimensions(y_dims, dx, dx+d_off, orientation="vertical")

    #     # Title
    #     self.draw.draw_text(self.conf.text['SIDE_VIEW_NOTE'], (ox+B/2, y_geta_top+2000), 1.5, underline=True)



# from config_schema import ProjectConfig
# from drawing_backend import AutocadBackend
# from structural_components import RebarUBar, RebarLine, ConcreteRect
# import layout_logic as brain

# class RebarAssembler:
#     def __init__(self, config: ProjectConfig, backend: AutocadBackend):
#         self.conf = config
#         self.draw = backend
#         self.geo = config.geo
        
#         self.cover = self.conf.rebar['COVER_BASE']
#         self.spacing = self.conf.rebar['MAX_REBAR_SPACING']
#         self.bar_layer = "REBAR_D13" 

#     def run_all(self):
#         print("⛓️  Starting Rebar Detailing Phase (Exact Port)...")
#         y_off = self.conf.rebar['REBAR_DRAWING_OFFSET']
#         p_org = (self.conf.general['Origin_X'], self.conf.general['Origin_Y'] + y_off)
#         f_org = (p_org[0], p_org[1] + self.geo.dist_front_view_y)
#         s_org = (p_org[0] + self.geo.dist_side_view_x, p_org[1] + self.geo.dist_front_view_y)
        
#         self.draw_rebar_plan(p_org)
#         self.draw_rebar_front(f_org)
#         self.draw_rebar_side(s_org)

#     def draw_rebar_plan(self, origin):
#         ox, oy = origin
#         L, B = self.geo.length, self.geo.width
        
#         # 1. Concrete Outline
#         self.draw.draw_entity(ConcreteRect((ox, oy), L, B, "BASE"))
#         # Standard Dims
#         d_off = self.conf.dimensions['DimOffset']
#         self.draw.draw_dimension((ox, oy), (ox+L, oy), (ox+L/2, oy-d_off), "DIM") # Horiz
#         self.draw.draw_dimension((ox, oy), (ox, oy+B), (ox-d_off, oy+B/2), "DIM") # Vert

#         # 2. Vertical Bars (Linear Distribution)
#         start_x, end_x = ox + self.cover, ox + L - self.cover
#         x_positions, meta_x = brain.calculate_rebar_spacing(start_x, end_x, self.spacing)
        
#         y_start, y_end = oy + self.cover, oy + B - self.cover
#         for x in x_positions:
#             self.draw.draw_entity(RebarLine((x, y_start), (x, y_end), self.bar_layer))
            
#         # 3. Horizontal Bars (With Geta Gaps)
#         cage_x1, cage_x2 = ox + self.cover, ox + L - self.cover
#         cage_y1, cage_y2 = oy + self.cover, oy + B - self.cover
        
#         # Main U Cage
#         self.draw.draw_entity(RebarUBar(cage_x1, cage_y1, cage_x2, cage_y2, self.bar_layer, orientation="double"))
        
#         # Gap Logic (Exact copy of old logic)
#         start_y_gap = oy + self.cover
#         dim_y_pts = [oy]
        
#         # We need to fill bars between Start -> Geta 1 -> Geta 2 -> End
#         for pos in self.geo.beam_positions:
#             geta_start = oy + pos
#             geta_end = geta_start + self.geo.beam_width
            
#             y1_gap = geta_start + self.cover
#             y2_gap = geta_end - self.cover
            
#             # Draw bars in the gap BEFORE this geta
#             gap_bars, _ = brain.calculate_rebar_spacing(start_y_gap, y1_gap, self.spacing)
#             for y in gap_bars:
#                 self.draw.draw_entity(RebarLine((cage_x1, y), (cage_x2, y), self.bar_layer))
            
#             # Store points for dimensions
#             dim_y_pts.extend(gap_bars)
            
#             # Move start point to AFTER this geta
#             start_y_gap = geta_end - self.cover # Wait, logic check. 
#             # In old code: "y2 = geta_end_y - cover. start_y = y2"
#             # It implies bars stop INSIDE the Geta? No, gap logic is usually BETWEEN Getas.
#             # Old code: "start_y = y2" -> means next gap starts from end of current Geta.
#             start_y_gap = y2_gap 

#         # Final Gap (After last Geta)
#         last_bars, _ = brain.calculate_rebar_spacing(start_y_gap, oy+B-self.cover, self.spacing)
#         for y in last_bars:
#             self.draw.draw_entity(RebarLine((cage_x1, y), (cage_x2, y), self.bar_layer))
#         dim_y_pts.extend(last_bars)
#         dim_y_pts.append(oy+B)

#         # 4. Dimensions for Rebar (Grouped Chain)
#         # Using simple chain for now to ensure robustness
#         self._draw_grouped_dims(x_positions, oy, oy-d_off, orientation="horizontal")
#         self._draw_grouped_dims(dim_y_pts, ox+L, ox+L+d_off, orientation="vertical")

#         # Title
#         self.draw.draw_text(self.conf.text['PLAN_VIEW_NOTE'], (ox+L/2, oy+B+1000), 1.5, underline=True)


#     def draw_rebar_front(self, origin):
#         # Was missing, now added based on logic
#         print("   > Rebar Front View...")
#         ox, oy = origin
#         L = self.geo.length
        
#         y_base = oy + self.geo.stone_thk + self.geo.level_thk
#         y_base_top = y_base + self.geo.thickness
#         y_geta_top = y_base_top + self.geo.beam_height

#         # 1. Concrete Ghost
#         self.draw.draw_entity(ConcreteRect((ox, y_base), L, self.geo.thickness, "BASE"))
#         if self.geo.beam_positions:
#             self.draw.draw_entity(ConcreteRect((ox, y_base_top), L, self.geo.beam_height, "GETA"))

#         # 2. Vertical Bars (Seen as straight lines)
#         y_start_v = y_base + self.cover
#         y_end_v = y_geta_top - self.cover
#         start_x, end_x = ox + self.cover, ox + L - self.cover
#         x_positions, _ = brain.calculate_rebar_spacing(start_x, end_x, self.spacing)
        
#         for x in x_positions:
#              self.draw.draw_entity(RebarLine((x, y_start_v), (x, y_end_v), self.bar_layer))

#         # 3. Horizontal Bars (Seen as U-bars)
#         # Main Base Cage
#         x1, x2 = ox + self.cover, ox + L - self.cover
#         y1, y2 = y_base + self.cover, y_base_top - self.cover
#         self.draw.draw_entity(RebarUBar(x1, y1, x2, y2, self.bar_layer, orientation="double"))
        
#         # Horizontal Distribution (dots in section, lines in front view?)
#         # In Front View, horizontal bars are lines running Left-Right.
#         # Main Slab distribution
#         hb_slab, _ = brain.calculate_rebar_spacing(y1, y2, self.spacing)
#         for y in hb_slab:
#             self.draw.draw_entity(RebarLine((x1, y), (x2, y), self.bar_layer))
            
#         # Geta Distribution
#         hb_geta, _ = brain.calculate_rebar_spacing(y2, y_geta_top - self.cover, self.spacing)
#         for y in hb_geta:
#             self.draw.draw_entity(RebarLine((x1, y), (x2, y), self.bar_layer))

#         # 4. Dimensions
#         d_off = self.conf.dimensions['DimOffset']
#         self._draw_grouped_dims(x_positions, y_base, y_base-d_off, orientation="horizontal")
        
#         # Title
#         self.draw.draw_text(self.conf.text['FRONT_VIEW_NOTE'], (ox+L/2, y_geta_top+2000), 1.5, underline=True)


#     def draw_rebar_side(self, origin):
#         ox, oy = origin
#         B = self.geo.width
#         y_base = oy + self.geo.stone_thk + self.geo.level_thk
#         y_base_top = y_base + self.geo.thickness
#         y_geta_top = y_base_top + self.geo.beam_height
        
#         # 1. Ghost
#         # Need the monolithic ghost for side view
#         # We can re-use the specific primitive logic or just draw rects for context
#         self.draw.draw_entity(ConcreteRect((ox, y_base), B, self.geo.thickness, "BASE"))
        
#         # 2. Main U-Cage (Base)
#         x1, x2 = ox + self.cover, ox + B - self.cover
#         y1, y2 = y_base + self.cover, y_base_top - self.cover
#         self.draw.draw_entity(RebarUBar(x1, y1, x2, y2, self.bar_layer, orientation="double"))
        
#         # 3. Horizontal Distribution (Gap Logic along Geta widths)
#         # In Side view, we look at Geta cross-sections.
#         # Horizontal bars run Left-Right (0 to B).
#         # We need bars in the Slab (continuous?) + bars inside Geta (short?)
#         # Based on old code: "Draw Straight Bars in the Gap... Draw Them Horizontal"
        
#         # Slab Vertical Bars (Seen as dots or lines?) -> In Side view, X is Plan-Y.
#         # So "Horizontal Bars" here correspond to Plan-Vertical bars (Distribution along X)
#         # Wait, Side View X-axis = Plan Y-axis.
        
#         # Let's trust the old code logic:
#         # "Part B: Horizontal Bars... Loop through Geta Beams... Draw Straight Bars in Gap"
        
#         start_x_gap = ox + self.cover
#         for pos in self.geo.beam_positions:
#             geta_x_start = ox + pos
#             geta_x_end = geta_x_start + self.geo.beam_width
            
#             # Bars in gap before Geta
#             gap_bars, _ = brain.calculate_rebar_spacing(start_x_gap, geta_x_start + self.cover, self.spacing)
#             for x in gap_bars:
#                 # Vertical Line (Standing up in slab)
#                 self.draw.draw_entity(RebarLine((x, y1), (x, y2), self.bar_layer))
                
#             start_x_gap = geta_x_end - self.cover # Logic from old code
            
#             # 4. GETA STIRRUPS (Inside the Geta width)
#             sx1, sx2 = geta_x_start + self.cover, geta_x_end - self.cover
#             sy1, sy2 = y_base_top, y_geta_top - self.cover
#             self.draw.draw_entity(RebarUBar(sx1, sy1, sx2, sy2, self.bar_layer, orientation="down"))

#         # Last Gap
#         last_bars, _ = brain.calculate_rebar_spacing(start_x_gap, ox+B-self.cover, self.spacing)
#         for x in last_bars:
#              self.draw.draw_entity(RebarLine((x, y1), (x, y2), self.bar_layer))

#         # Title
#         self.draw.draw_text(self.conf.text['SIDE_VIEW_NOTE'], (ox+B/2, y_geta_top+2000), 1.5, underline=True)

#     def _draw_grouped_dims(self, points, ref_loc, text_loc, orientation="horizontal"):
#         """Wrapper to draw grouped dimensions."""
#         # Clean points
#         unique = sorted(list(set(points)))
#         if len(unique) < 2: return
        
#         # Simple implementation: Draw all segments (Expansion: Add grouping logic here later)
#         for i in range(len(unique)-1):
#             val1, val2 = unique[i], unique[i+1]
#             if orientation == "horizontal":
#                 p1, p2 = (val1, ref_loc), (val2, ref_loc)
#                 txt = ( (val1+val2)/2, text_loc )
#             else:
#                 p1, p2 = (ref_loc, val1), (ref_loc, val2)
#                 txt = ( text_loc, (val1+val2)/2 )
            
#             self.draw.draw_dimension(p1, p2, txt, "DIM")