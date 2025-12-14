#assemblers_concrete.py

from config_schema import ProjectConfig
from drawing_backend import AutocadBackend
from structural_components import ConcreteRect
# We need direct primitives for the complex side view shape
from pyautocad import aDouble 

class ConcreteAssembler:
    def __init__(self, config: ProjectConfig, backend: AutocadBackend):
        self.conf = config
        self.draw = backend
        self.geo = config.geo
        self.dim_conf = config.dimensions

    def run_all(self):
        print("🏗️ Starting Concrete Drawing Phase ...")
        p_org = (self.conf.general['Origin_X'], self.conf.general['Origin_Y'])
        f_org = (p_org[0], p_org[1] + self.geo.dist_front_view_y)
        s_org = (p_org[0] + self.geo.dist_side_view_x, p_org[1] + self.geo.dist_front_view_y)

        self.draw_plan_view(p_org)
        self.draw_front_view(f_org)
        self.draw_side_view(s_org)

    def draw_plan_view(self, origin):
        print("   drawing Plan View...")
        ox, oy = origin
        L, B = self.geo.length, self.geo.width
        
        # 1. Geometry
        self.draw.draw_entity(ConcreteRect((ox, oy), L, B, "BASE"))
        for pos in self.geo.beam_positions:
            # In Plan, Geta is drawn as a strip across the Length?
            self.draw.draw_entity(ConcreteRect((ox, oy+pos), L, self.geo.beam_width, "GETA"))

        # 2. Dimensions
        d_off1 = self.dim_conf['DimOffset']
        d_off2=self.dim_conf['DimOffset_2']
        # Horizontal (Bottom)
        self.draw.draw_dimension((ox, oy+B), (ox+L, oy+B), (ox+L/2, oy+B+d_off1), "DIM")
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
        # Overall Vertical
        self.draw.draw_dimension((ox, oy), (ox, oy+B), (dim_x - d_off2, oy+B/2), "DIM")

        # 3. Annotations
        tx, ty = ox + L/2, oy + B + 1000
        self.draw.draw_text(self.conf.text['PLAN_VIEW_NOTE'], (tx, ty), 1.5, underline=True)
        self.draw.draw_text(self.conf.text['DRAWING_NAME_FOUNDATION'], (tx+2500, ty+500), 2.0, underline=True)

    def draw_front_view(self, origin):
        print("   drawing Front View...")
        ox, oy = origin
        L = self.geo.length
        
        # Y-Levels
        y_stone = oy
        y_lev = y_stone + self.geo.stone_thk
        y_base = y_lev + self.geo.level_thk
        y_base_top = y_base + self.geo.thickness
        y_geta_top = y_base_top + self.geo.beam_height
        #GL and FD Levels
        gl_y = y_base_top - self.geo.gl_offset
        fd_y = gl_y - self.geo.fd_offset

        # 1. Geometry
        # Subbase
        self.draw.draw_entity(ConcreteRect((ox, y_stone), L, self.geo.stone_thk, "STONE", "STONE"))
        self.draw.draw_entity(ConcreteRect((ox, y_lev), L, self.geo.level_thk, "LEVELLING", "LEVELLING"))
        # Concrete Base
        self.draw.draw_entity(ConcreteRect((ox, y_base), L, self.geo.thickness, "BASE"))
        # Geta (In Front view, if Geta runs along Length, we see it as a layer on top)
        if self.geo.beam_positions:
            self.draw.draw_entity(ConcreteRect((ox, y_base_top), L, self.geo.beam_height, "GETA"))

        
        # 2. GL & FD
        self._draw_ref_line(ox, gl_y, L, "GROUND_LEVEL", self.conf.text['GL_NOTE'])
        fd_value = int(self.geo.fd_offset) # Get 500 from 500.0
        fd_text_formatted = f"{self.conf.text['FD_NOTE']}({fd_value}mm)"
        self._draw_ref_line(ox, fd_y, L, "FREEZING_DEPTH", fd_text_formatted)
        
        # 3. Dimensions        
        d_off1 = self.dim_conf['DimOffset']
        d_off2= self.dim_conf['DimOffset_2']
        dx1 = ox - d_off1
        dx2 = ox - d_off1-d_off2
    
        # Vertical Stack
        #Inner - base slab bottom -GL, GL to base slab top
        #
        self.draw.draw_dimension((ox, y_base), (ox, gl_y), (dx1, (y_base+gl_y)/2), "DIM")
        self.draw.draw_dimension((ox, gl_y), (ox, y_base_top), (dx1, (gl_y+y_base_top)/2), "DIM")
        #Outer (stone, leveling, base, geta)        
        self.draw.draw_dimension((ox, y_stone), (ox, y_lev), (dx2, (y_stone+y_lev)/2), "DIM")
        self.draw.draw_dimension((ox, y_lev), (ox, y_base), (dx2, (y_lev+y_base)/2), "DIM")
        self.draw.draw_dimension((ox, y_base), (ox, y_base_top), (dx2, (y_base+y_base_top)/2), "DIM")
        if self.geo.beam_positions:
             self.draw.draw_dimension((ox, y_base_top), (ox, y_geta_top), (dx2, (y_base_top+y_geta_top)/2), "DIM")
        # # Overall Vertical
        top_ref = y_geta_top if self.geo.beam_positions else y_base_top
        # self.draw.draw_dimension((ox, y_stone), (ox, top_ref), (dx-200, (y_stone+top_ref)/2), "DIM")
        # Horizontal
        self.draw.draw_dimension((ox, oy), (ox+L, oy), (ox+L/2, oy-d_off1), "DIM")


        # 4. Leaders
        lx = ox + L + self.dim_conf['LeaderLandingGap']
        self.draw.draw_mleader((ox+L, y_stone + self.geo.stone_thk/2), (lx, y_stone-100), self.conf.text['STONE_NOTE'])
        self.draw.draw_mleader((ox+L, y_lev + self.geo.level_thk/2), (lx, y_lev), self.conf.text['LEVELLING_NOTE'])
        self.draw.draw_mleader((ox+L, y_base + self.geo.thickness/2), (lx, gl_y-100), self.conf.text['BASE_CONCRETE_NOTE'])
        if self.geo.beam_positions:
             self.draw.draw_mleader((ox+L, y_base_top + self.geo.beam_height/2), (lx, y_base_top + self.geo.beam_height/2+200), self.conf.text['GETA_CONCRETE_NOTE'])

        # 5. Title
        self.draw.draw_text(self.conf.text['FRONT_VIEW_NOTE'], (ox + L/2, top_ref + 3000), 1.5, underline=True)

    def draw_side_view(self, origin):
        print("   drawing Side View...")
        ox, oy = origin
        B = self.geo.width
        
        # Y-Levels
        y_stone = oy
        y_lev = y_stone + self.geo.stone_thk
        y_base = y_lev + self.geo.level_thk
        y_base_top = y_base + self.geo.thickness
        y_geta_top = y_base_top + self.geo.beam_height
        #GL and FD Levels
        gl_y = y_base_top - self.geo.gl_offset
        fd_y = gl_y - self.geo.fd_offset

        # 1. Subbase
        self.draw.draw_entity(ConcreteRect((ox, y_stone), B, self.geo.stone_thk, "STONE", "STONE"))
        self.draw.draw_entity(ConcreteRect((ox, y_lev), B, self.geo.level_thk, "LEVELLING", "LEVELLING"))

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
        
        # 3. GL/FD        
        self._draw_ref_line(ox, gl_y, B, "GROUND_LEVEL", self.conf.text['GL_NOTE'])
        fd_value = int(self.geo.fd_offset) # Get 500 from 500.0
        fd_text_formatted = f"{self.conf.text['FD_NOTE']}({fd_value}mm)"
        self._draw_ref_line(ox, fd_y, B, "FREEZING_DEPTH", fd_text_formatted)
        # self._draw_ref_line(ox, fd_y, B, "FREEZING_DEPTH", self.conf.text['FD_NOTE'])

        # 4. Dimensions
        d_off1 = self.dim_conf['DimOffset']
        d_off2= self.dim_conf['DimOffset_2']
        dx1 = ox - d_off1
        dx2 = ox - d_off1-d_off2
        # d_off = self.dim_conf['DimOffset']
        # Vertical Stack
        #Inner dimension
        self.draw.draw_dimension((ox, y_base), (ox, gl_y), (dx1, (y_base+gl_y)/2), "DIM")
        self.draw.draw_dimension((ox,gl_y ), (ox, y_base_top), (dx1, (y_base_top-gl_y+y_base_top)/2), "DIM")
        #Outer dimension
        self.draw.draw_dimension((ox, y_stone), (ox, y_lev), (dx2, (y_stone+y_lev)/2), "DIM")
        self.draw.draw_dimension((ox, y_lev), (ox, y_base), (dx2, (y_lev+y_base)/2), "DIM")
        self.draw.draw_dimension((ox, y_base), (ox, y_base_top), (dx2, (y_base+y_base_top)/2), "DIM")
        self.draw.draw_dimension((ox, y_base_top), (ox+self.geo.beam_positions[0], y_geta_top), (dx2, (y_base_top+y_geta_top)/2), "DIM", "vertical")
        
        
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
        self._draw_chain_dimensions(dim_pts, oy, dim_y)

        # Overall Horizontal
        self.draw.draw_dimension((ox, oy), (ox+B, oy), (ox+B/2, oy-d_off1-d_off2), "DIM")
      
                   

        # 5. Leaders (Right side)
        lx = ox + B+ self.dim_conf['LeaderLandingGap']
        self.draw.draw_mleader((ox+B, y_stone + self.geo.stone_thk/2), (lx, y_stone-100), self.conf.text['STONE_NOTE'])
        self.draw.draw_mleader((ox+B, y_lev + self.geo.level_thk/2), (lx, y_lev), self.conf.text['LEVELLING_NOTE'])
        self.draw.draw_mleader((ox+B, y_base + self.geo.thickness/2), (lx, gl_y-100), self.conf.text['BASE_CONCRETE_NOTE'])
        if self.geo.beam_positions:
             self.draw.draw_mleader((ox+B-self.geo.beam_positions[0], y_base_top + self.geo.beam_height/2), (lx, y_base_top + self.geo.beam_height/2+200), self.conf.text['GETA_CONCRETE_NOTE'])

        # Title
        top_ref = y_geta_top if self.geo.beam_positions else y_base_top
        self.draw.draw_text(self.conf.text['SIDE_VIEW_NOTE'], (ox+B/2, top_ref+2000), 1.5, underline=True)

    # --- Helpers ---
    def _draw_ref_line(self, ox, y, length, layer_key, text):
        ext_l = self.dim_conf['GLOffsetLeft']
        ext_r = self.dim_conf['GLOffsetRight']
        p1 = (ox - ext_l, y)
        p2 = (ox + length + ext_r, y)
        self.draw._draw_line_primitive(p1, p2, self.conf.layers[layer_key].name_jp)
        self.draw.draw_text(text, (ox + length+100, y+10), justify="bottom_left", layer_key=layer_key)

    def _draw_chain_dimensions(self, points, ref_level, text_level):
        """Replicates add_chain_dimensions logic."""
        unique = sorted(list(set(points)))
        for i in range(len(unique)-1):
            p1 = (unique[i], ref_level)
            p2 = (unique[i+1], ref_level)
            mid = (unique[i] + unique[i+1]) / 2
            self.draw.draw_dimension(p1, p2, (mid, text_level), "DIM")
            

