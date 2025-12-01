#foundation_drawer.py

# Import the class so VS Code understands what "tool" is
from drawing_engine import AcadTool

def draw_plan_view(tool: AcadTool, geo: dict, origin: tuple):
    print("   drawing Plan View...")
    ox, oy = origin
    L, B = geo['L'], geo['B']
    
    # 1. Geometry (via Helper)
    tool.draw_concrete_plan(geo, origin)
    
    # 2. Dimensions (via Helper)
    tool.add_plan_dimensions(geo, origin)
    
    # 3. Annotations
    text_x = ox + L / 2
    text_y = oy + B + 1000
    tool.add_view_label(tool.config['text']['PLAN_VIEW_NOTE'], text_x, text_y, 1.5, justify="middle", underline=True)
    tool.add_view_label(tool.config['text']['DRAWING_NAME_FOUNDATION'], text_x+2500, text_y+500, 2, justify="middle", underline=True)
    return {} 

def draw_front_view(tool: AcadTool, geo:dict, origin:tuple):
    print("   drawing Front View...")
    ox, oy = origin
    L = geo['L']
    
    # 1. Geometry (Subbase + Concrete)
    st_ent, lv_ent = tool.draw_subbase_front(geo, origin)
    tool.draw_concrete_front(geo, origin)
    
    # 2.1 . Dimensions (Full)
    tool.add_vertical_stack_dims(geo, origin, include_subbase=True)
    # 2.2 . Horizontal Overall
    d_off = tool.config['dim']['DimOffset']
    tool.add_dim_rotated((ox, oy), (ox+L, oy), (ox + L/2, oy - d_off))

    # 3. GL & FD
    y_base_top = oy + geo['stone_thk'] + geo['level_thk'] + geo['T']
    gl_y = y_base_top - geo['GL']
    fd_y = gl_y - geo['FD']
    
    tool.draw_line((ox-tool.config['dim']['GLOffsetLeft'], gl_y), (ox+L+tool.config['dim']['GLOffsetRight'], gl_y), "GROUND_LEVEL")
    tool.add_view_label(tool.config['text']['GL_NOTE'], ox+L+100, gl_y, 1, justify="bottom_left", layer_key="GROUND_LEVEL")
    
    tool.draw_line((ox-tool.config['dim']['GLOffsetLeft'], fd_y), (ox+L+tool.config['dim']['GLOffsetRight'], fd_y), "FREEZING_DEPTH")
    tool.add_view_label(tool.config['text']['FD_NOTE'], ox+L+100, fd_y, 1, justify="bottom_left", layer_key="FREEZING_DEPTH")

    # 4. Leaders
    lx = ox + L + 100
    y_stone = oy
    y_lev = oy + geo['stone_thk']
    y_base = y_lev + geo['level_thk']
    
    tool.add_mleader((ox+L, y_stone + geo['stone_thk']/2), (lx, y_stone - geo['stone_thk']/2), 
                     tool.config['text']['STONE_NOTE'].format(int(geo['stone_thk'])))
    tool.add_mleader((ox+L, y_lev + geo['level_thk']/2), (lx, y_lev + geo['level_thk']/2), 
                     tool.config['text']['LEVELLING_NOTE'].format(int(geo['level_thk'])))    
    tool.add_mleader((ox+L, y_base + geo['T']/2), (lx, y_base + geo['T']/2+50), 
                     tool.config['text']['BASE_CONCRETE_NOTE'].format(int(geo['T'])))
    tool.add_mleader((ox+L, y_base_top + geo['Hg']/2), (lx, y_base_top + geo['Hg']/2), 
                     tool.config['text']['GETA_CONCRETE_NOTE'].format(int(geo['T'])))

    # Title
    y_top = y_base_top + (geo['Hg'] if geo['pos'] else 0)
    tool.add_view_label(tool.config['text']['FRONT_VIEW_NOTE'], ox+L/2, y_top+3000, 1.5, justify="middle", underline=True)

    return {"STONE": st_ent, "LEVELLING": lv_ent}

def draw_side_view(tool:AcadTool, geo:dict, origin:tuple):
    print("   drawing Side View...")
    ox, oy = origin
    B = geo['B']
    
    # 1. Geometry
    st_ent, lv_ent = tool.draw_subbase_side(geo, origin)
    tool.draw_concrete_side(geo, origin)
    
    # 2.1 . Dimensions
    tool.add_vertical_stack_dims(geo, origin, include_subbase=True)
    #2.2 Horizontal dimension
    d_off = tool.config['dim']['DimOffset']
    geo_hor_dim=[ox]
    for pos in geo['pos']:
        # Define Geta Y-Zone
        geo_hor_dim.append(ox+pos)
        geo_hor_dim.append(ox+pos+geo['Bg'])
    geo_hor_dim.append(ox+B)
    tool.add_chain_dimensions(geo_hor_dim,oy,oy-d_off,"horizontal")
    tool.add_dim_rotated((ox, oy), (ox+B, oy), (ox + B/2, oy - 2*d_off))

    L=B
    # 3. Leaders and GL (Similar logic to Front View can be added here)
    y_base_top = oy + geo['stone_thk'] + geo['level_thk'] + geo['T']
    gl_y = y_base_top - geo['GL']
    fd_y = gl_y - geo['FD']
    
    tool.draw_line((ox-tool.config['dim']['GLOffsetLeft'], gl_y), (ox+L+tool.config['dim']['GLOffsetRight'], gl_y), "GROUND_LEVEL")
    tool.add_view_label(tool.config['text']['GL_NOTE'], ox+L+100, gl_y, 1, justify="bottom_left", layer_key="GROUND_LEVEL")
    
    tool.draw_line((ox-tool.config['dim']['GLOffsetLeft'], fd_y), (ox+L+tool.config['dim']['GLOffsetRight'], fd_y), "FREEZING_DEPTH")
    tool.add_view_label(tool.config['text']['FD_NOTE'], ox+L+100, fd_y, 1, justify="bottom_left", layer_key="FREEZING_DEPTH")

    # 4. Leaders
    lx = ox + L + 100
    y_stone = oy
    y_lev = oy + geo['stone_thk']
    y_base = y_lev + geo['level_thk']
    
    tool.add_mleader((ox+L, y_stone + geo['stone_thk']/2), (lx, y_stone - geo['stone_thk']/2), 
                     tool.config['text']['STONE_NOTE'].format(int(geo['stone_thk'])))
    tool.add_mleader((ox+L, y_lev + geo['level_thk']/2), (lx, y_lev + geo['level_thk']/2), 
                     tool.config['text']['LEVELLING_NOTE'].format(int(geo['level_thk'])))    
    tool.add_mleader((ox+L, y_base + geo['T']/2), (lx, y_base + geo['T']/2+50), 
                     tool.config['text']['BASE_CONCRETE_NOTE'].format(int(geo['T'])))
    tool.add_mleader((ox+L, y_base_top + geo['Hg']/2), (lx, y_base_top + geo['Hg']/2), 
                     tool.config['text']['GETA_CONCRETE_NOTE'].format(int(geo['T'])))


    # Title
    y_top = y_base_top + geo['Hg']
    tool.add_view_label(tool.config['text']['SIDE_VIEW_NOTE'], ox + B/2, y_top+3000, 1.5, justify="middle", underline=True)

    return {"STONE": st_ent, "LEVELLING": lv_ent}