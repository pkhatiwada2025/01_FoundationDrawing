#rebar_drawer.py

from drawing_engine import AcadTool
from utils import calculate_rebar_positions # Import the brain

def draw_plan_view_rebar_new(tool: AcadTool, geo: dict, origin: tuple):
    print("   drawing REBAR Plan View...")
    origin_x, origin_y = origin
    len_base, width_base = geo['L'], geo['B']
    
    # --- CONFIG ---
    cover = tool.config['rebar']['COVER_BASE']
    spacing = tool.config['rebar']['MAX_REBAR_SPACING']
    bar_layer = "REBAR_D13" # Using the Excel Key Name
    d_off = tool.config['dim']['DimOffset']

    # 1. Background Geometry
    tool.draw_concrete_plan(geo, origin, layer_override="BASE")
    
    # 2. Dimensions (Standard)
    tool.add_plan_dimensions(geo, origin)

    # 3. Annotations
    cx = origin_x + len_base / 2
    cy = origin_y + width_base + 1000
    tool.add_view_label(tool.config['text']['PLAN_VIEW_NOTE'], cx, cy, 1.5, justify="middle", underline=True)

    # =============================================
    # REBAR LOGIC
    # =============================================
    
    # Bounds for Rebar (Concrete Edge - Cover)
    cage_x1 = origin_x + cover
    cage_x2 = origin_x + len_base - cover
    cage_y1 = origin_y + cover
    cage_y2 = origin_y + width_base - cover

    # --- PART A: VERTICAL BARS (Distribution along X) ---
    # These are straight bars running Top-to-Bottom
    x_positions = calculate_rebar_positions(cage_x1, cage_x2, spacing)
    tool.place_linear_bars(x_positions, cage_y1, cage_y2, bar_layer, orientation="vertical")

    # Dimension Chain (Horizontal)
    dim_pts_x = [origin_x, origin_x + len_base] + x_positions
    tool.add_grouped_chain_dimensions(dim_pts_x, 0, origin_y - d_off, orientation="horizontal")

    # --- PART B: HORIZONTAL BARS (Distribution along Y) ---
    # User Request: "U shaped twin bars in plan"
    # We interpret this as the main mesh having hooks/U-returns at the ends (Left/Right).
    
    # 1. Draw the Main Horizontal Cage (Double U Shape)
    # Since Geta beams interrupt the plan visually, we usually draw the main mesh across the whole L.
    tool.draw_rebar_double_u_cage(cage_x1, cage_y1, cage_x2, cage_y2, bar_layer)
    
    # 2. Draw Distribution Lines (The lines between the U-ends)
    # We need to calculate Y positions for these horizontal bars.
    # Note: If Geta beams exist, bars might be spaced differently, but usually main mesh is uniform.
    y_positions = calculate_rebar_positions(cage_y1, cage_y2, spacing)
    
    # Draw straight horizontal lines to fill the U-cage
    tool.place_linear_bars(y_positions, cage_x1, cage_x2, bar_layer, orientation="horizontal")

    # Dimension Chain (Vertical)
    dim_pts_y = [origin_y, origin_y + width_base] + y_positions
    tool.add_grouped_chain_dimensions(dim_pts_y, origin_x + len_base + d_off, 0, orientation="vertical")

    return {}






def draw_plan_view_rebar(tool: AcadTool, geo: dict, origin: tuple):
    print("   drawing REBAR Plan View...")
    ox, oy = origin
    L, B = geo['L'], geo['B']
    bar_layer_key="REBAR_D13"
    
    # 1. Background & Standard Dims
    tool.draw_concrete_plan(geo, origin, layer_override="BASE")
    tool.add_plan_dimensions(geo, origin)
    # 2. Annotations
    text_x = ox + L / 2
    text_y = oy + B + 1000
    tool.add_view_label(tool.config['text']['PLAN_VIEW_NOTE'], text_x, text_y, 1.5, justify="middle", underline=True)
    tool.add_view_label(tool.config['text']['DRAWING_NAME_REBAR'], text_x+2500, text_y+500, 2, justify="middle", underline=True)

    # ---------------------------------------------------------
    # PART A: VERTICAL BARS (Distribution)
    # ---------------------------------------------------------    
    cover = tool.config['rebar']['COVER_BASE']
    max_spacing = tool.config['rebar']['MAX_REBAR_SPACING']
    
    # 1. Calculate Positions
    start_val = ox + cover
    end_val = ox + L - cover
    bar_x_positions = calculate_rebar_positions(start_val, end_val, max_spacing)
    
    # 2. Draw Batch (One Line!)
    # Vertical bars go from Y=oy+cover to Y=oy+B-cover
    tool.place_linear_bars(bar_x_positions, oy+cover, oy+B-cover, bar_layer_key, "vertical")
    
    # 3. Dimension Chain
    # We copy the list so we don't mess up the original drawing data
    dim_x_points = bar_x_positions[:]
    dim_x_points.insert(0, ox)
    dim_x_points.append(ox + L)
    
    d_off = tool.config['dim']['DimOffset']
    tool.add_grouped_chain_dimensions(dim_x_points, oy, oy-d_off, orientation="horizontal")
    
    # ---------------------------------------------------------
    # PART B: HORIZONTAL BARS (Main Bars with Gaps)
    # ---------------------------------------------------------    
    start_y = oy + cover
    x1 = ox + cover
    x2 = ox + L - cover
    
    bar_y_positions_cum = [oy] # For dimensions
    
    # Loop through Geta Beams
    for pos in geo['pos']:
        # Define Geta Y-Zone
        geta_start_y = oy + pos
        geta_end_y = geta_start_y + geo['Bg']
        
        y1 = geta_start_y + cover
        y2 = geta_end_y - cover # Assuming bars stop at cover inside geta?
        
        # 1. Draw the U-Bars (Polylines) - Keep this explicit as it is special geometry
        # pl1 = [(x1, y1), (x1, y2), (x2, y2), (x2, y1)]
        # pl2 = [(x1, y2), (x1, y1), (x2, y1), (x2, y2)]
        # tool.draw_multiple_polylines([pl1, pl2], 'REBAR_D13', close=False)
        tool.draw_rebar_double_u_cage(x1,y1,x2,y2,bar_layer_key)
        
        # 2. Draw Straight Bars in the Gap (Before this Geta)
        # Calculate spacing for the gap region
        gap_bars = calculate_rebar_positions(start_y, y1, max_spacing)
        # Draw them (Horizontal)
        tool.place_linear_bars(gap_bars, x1, x2, bar_layer_key, "horizontal")
        # Collect for dimensions
        bar_y_positions_cum.extend(gap_bars)
        # Update start point for next loop
        start_y = y2
        
    # Last Section (After last Geta to End)
    last_gap_bars = calculate_rebar_positions(start_y, oy+B-cover, max_spacing)
    tool.place_linear_bars(last_gap_bars, x1, x2, bar_layer_key, "horizontal")
    bar_y_positions_cum.extend(last_gap_bars)
    
    # ---------------------------------------------------------
    # PART C: VERTICAL DIMENSION CHAIN
    # --------------------------------------------------------- 
    bar_y_positions_cum.append(oy + B)
    bar_y_positions_cum.sort()
    
    # Remove duplicates if any (set -> list -> sort)
    unique_y_dims = sorted(list(set(bar_y_positions_cum)))
    
    dim_location_x = ox + L
    tool.add_chain_dimensions(unique_y_dims, dim_location_x, dim_location_x+d_off, orientation="vertical")
                
    return {}



def draw_front_view_rebar(tool: AcadTool, geo:dict, origin:tuple):
    print("   drawing REBAR Front View...")
    bar_layer_key="REBAR_D13"
    ox, oy = origin
    L,B = geo['L'],geo['B']
    d_off = tool.config['dim']['DimOffset']
    dx = ox - d_off       
    y_stone = oy
    y_lev = y_stone + geo['stone_thk']
    y_base = y_lev + geo['level_thk']
    y_base_top = y_base + geo['T']
    y_geta_top=y_base_top+geo['Hg']
    
    # Annotations
    text_x = ox + L / 2
    text_y = y_geta_top + 1000
    tool.add_view_label(tool.config['text']['FRONT_VIEW_NOTE'], text_x, text_y, 1.5, justify="middle", underline=True)
    
    # 1. Background & Standard Dims(No Subbase!)
    tool.draw_concrete_front(geo, origin, layer_override="BASE")
    #Vertical dimension   
    tool.add_vertical_stack_dims(geo, origin, include_subbase=False)
    # Horizontal Overall
    d_off = tool.config['dim']['DimOffset']
    tool.add_dim_rotated((ox, y_base), (ox+L, y_base), (ox + L/2, y_base -2* d_off))
    
    # ---------------------------------------------------------
    # PART A: VERTICAL BARS (Distribution)
    # ---------------------------------------------------------    
    cover = tool.config['rebar']['COVER_BASE']
    max_spacing = tool.config['rebar']['MAX_REBAR_SPACING']
    
    # 1. Calculate Positions
    start_val = ox + cover
    end_val = ox + L - cover
    bar_x_positions = calculate_rebar_positions(start_val, end_val, max_spacing)
    
    # 2. Draw Batch (One Line!)
    # Vertical bars go from Y=oy+cover to Y=oy+B-cover
    y_start=y_base+cover
    y_end=y_geta_top-cover
    
    tool.place_linear_bars(bar_x_positions, y_start, y_end, bar_layer_key, "vertical")
    
    # 3. Dimension Chain
    # We copy the list so we don't mess up the original drawing data
    dim_x_points = bar_x_positions[:]
    dim_x_points.insert(0, ox)
    dim_x_points.append(ox + L)
    
    d_off = tool.config['dim']['DimOffset']
    # tool.add_chain_dimensions(dim_x_points, y_base, y_base-d_off, orientation="horizontal")
    tool.add_grouped_chain_dimensions(dim_x_points, y_base, y_base-d_off, orientation="horizontal")
    
    # ---------------------------------------------------------
    # PART B: HORIZONTAL BARS (Distribution)
    # ---------------------------------------------------------    
    start_y = y_base + cover
    x1 = ox + cover
    x2 = ox + L - cover
    
    bar_y_positions_cum = [y_base] # For dimensions
    # 1. Draw the U-Bars (Polylines) - Keep this explicit as it is special geometry.main bars S1D13
    y1 = start_y
    y2 = y_base_top-cover
    # pl1 = [(x1, y1), (x1, y2), (x2, y2), (x2, y1)]
    # pl2 = [(x1, y2), (x1, y1), (x2, y1), (x2, y2)]
    # tool.draw_multiple_polylines([pl1, pl2], 'REBAR_D13', close=False)
    tool.draw_rebar_double_u_cage(x1,y1,x2,y2,bar_layer_key)
    #2.1 bars between top and bottom reinformcement of base slab
    gap_bars = calculate_rebar_positions(y1,y2, max_spacing)
    tool.place_linear_bars(gap_bars, x1, x2, bar_layer_key, "horizontal")
    bar_y_positions_cum.extend(gap_bars)
    
    #3. geta horizontal bars
    gap_bars = calculate_rebar_positions(y2,y_geta_top-cover, max_spacing)
    tool.place_linear_bars(gap_bars, x1, x2, bar_layer_key, "horizontal")
    bar_y_positions_cum.extend(gap_bars)
    
    #3. vertical chain bars

    # bar_y_positions_cum.append(y_geta_top)
    # bar_y_positions_cum.sort()
    
    # # Remove duplicates if any (set -> list -> sort)
    # unique_y_dims = sorted(list(set(bar_y_positions_cum)))
    
    dim_location_x = ox + L
    # tool.add_chain_dimensions(bar_y_positions_cum, dim_location_x,dim_location_x+ d_off, orientation="vertical")
    tool.add_grouped_chain_dimensions(bar_y_positions_cum, dim_location_x,dim_location_x+ d_off, orientation="vertical")
        
    return {}

def draw_side_view_rebar(tool:AcadTool, geo:dict, origin:tuple):
    print("   drawing REBAR Side View...")
    ox, oy = origin
    L,B = geo['L'],geo['B']
    d_off = tool.config['dim']['DimOffset']
    dx = ox - d_off       
    y_stone = oy
    y_lev = y_stone + geo['stone_thk']
    y_base = y_lev + geo['level_thk']
    y_base_top = y_base + geo['T']
    y_geta_top=y_base_top+geo['Hg']
    bar_larer_key="REBAR_D13"
      
    # 1. Background Geometry
    tool.draw_concrete_side(geo, origin, layer_override="BASE")   
    # 2. Dimensions (Concrete Only)
    tool.add_vertical_stack_dims(geo, origin, include_subbase=False)
    # Horizontal Overall
    d_off = tool.config['dim']['DimOffset']
    tool.add_dim_rotated((ox, y_base), (ox+B, y_base), (ox + B/2, y_base -2* d_off))
    
    cover = tool.config['rebar']['COVER_BASE']
    max_spacing = tool.config['rebar']['MAX_REBAR_SPACING']
    
     # Annotations
    text_x = ox + B / 2
    text_y = y_geta_top + 1000
    tool.add_view_label(tool.config['text']['SIDE_VIEW_NOTE'], text_x, text_y, 1.5, justify="middle", underline=True)
    
    
     # ---------------------------------------------------------
    # PART B: HORIZONTAL BARS (Distribution)
    # ---------------------------------------------------------    
    start_y = y_base + cover
    x1 = ox + cover
    x2 = ox + B - cover
    
    bar_y_positions_cum = [y_base] # For dimensions
    # 1. Draw the U-Bars (Polylines) - Keep this explicit as it is special geometry.main bars S2D13
    y1 = start_y
    y2 = y_base_top-cover
    y3=y_geta_top-cover
    # pl1 = [(x1, y1), (x1, y2), (x2, y2), (x2, y1)]
    # pl2 = [(x1, y2), (x1, y1), (x2, y1), (x2, y2)]
    # tool.draw_multiple_polylines([pl1, pl2], 'REBAR_D13', close=False)
    tool.draw_rebar_double_u_cage(x1,y1,x2,y2,bar_larer_key)
     
    #2.1 bars between top and bottom reinformcement of base slab
    gap_bars = calculate_rebar_positions(y1,y2, max_spacing)
    for pos in geo['pos']:
        # Define Geta Y-Zone
        geta_start_x = ox + pos
        geta_end_x = geta_start_x + geo['Bg']
        
        x1 = geta_start_x + cover
        x2 = geta_end_x - cover
        tool.place_linear_bars(gap_bars, x1, x2, bar_larer_key, "horizontal")
    bar_y_positions_cum.extend(gap_bars)
    geo_hor_dim=[ox]
    #3. geta horizontal bars
    gap_bars = calculate_rebar_positions(y2,y_geta_top-cover, max_spacing)
    for pos in geo['pos']:
        # Define Geta Y-Zone
        geta_start_x = ox + pos
        geta_end_x = geta_start_x + geo['Bg']
        geta_bar_dim=[geta_start_x]
        
        x1 = geta_start_x + cover
        x2 = geta_end_x - cover
        
        geo_hor_dim.append(geta_start_x)
        geo_hor_dim.append(geta_end_x)
        
        geta_bar_dim.append(x1)
        geta_bar_dim.append(x2)
        geta_bar_dim.append(geta_end_x)
        
        tool.place_linear_bars(gap_bars, x1, x2, bar_larer_key, "horizontal")
        dim_location_y = y_geta_top
        tool.add_chain_dimensions(geta_bar_dim, dim_location_y, dim_location_y+d_off, orientation="horizontal")
        # tool.add_grouped_chain_dimensions(geta_bar_dim, dim_location_y, dim_location_y+d_off, orientation="horizontal")
        
    tool.place_linear_bars(gap_bars, x1, x2, bar_larer_key, "horizontal")
    bar_y_positions_cum.extend(gap_bars)
    
    geo_hor_dim.append(ox+B)
    tool.add_chain_dimensions(geo_hor_dim, dim_location_y, dim_location_y+2*d_off, orientation="horizontal")
    
    #3. vertical chain bars

    bar_y_positions_cum.append(y_geta_top)
     
    dim_location_x = ox + B
    tool.add_chain_dimensions(bar_y_positions_cum, dim_location_x, dim_location_x+d_off, orientation="vertical")
    
    #geta inverted U bars
    start_x = ox + cover
        
    bar_x_positions_cum = [ox] # For dimensions
    bend_length=200
    # Loop through Geta Beams
    for pos in geo['pos']:
        # Define Geta Y-Zone
        geta_start_x = ox + pos
        geta_end_x = geta_start_x + geo['Bg']
        
        x1 = geta_start_x + cover
        x2 = geta_end_x - cover # Assuming bars stop at cover inside geta?
                
        # # 1. Draw the U-Bars (Polylines) - Keep this explicit as it is special geometry
        # pl1 = [(x1-bend_length, y1),(x1, y1), (x1, y3), (x2, y3), (x2, y1),(x2+bend_length, y1)]
        # tool.draw_polyline(pl1, 'REBAR_D13', close=False)
        
        tool.draw_rebar_stirrup_with_feet(x1,y1,x2,y3,200,bar_larer_key)
        
        # 2. Draw Straight Bars in the Gap (Before this Geta)
        # Calculate spacing for the gap region
        gap_bars = calculate_rebar_positions(start_x, x1, max_spacing)
        
        # Draw them (Horizontal)
        tool.place_linear_bars(gap_bars, y1, y2, bar_larer_key, "vertical")
        
        # Collect for dimensions
        bar_x_positions_cum.extend(gap_bars)
        
        # Update start point for next loop
        start_x = x2
        
    # Last Section (After last Geta to End)
    last_gap_bars = calculate_rebar_positions(start_x, ox+B-cover, max_spacing)
    tool.place_linear_bars(last_gap_bars, y1, y2, bar_larer_key, "vertical")
    bar_x_positions_cum.extend(last_gap_bars)
    
    # ---------------------------------------------------------
    # PART C: Horizontal DIMENSION CHAIN
    # --------------------------------------------------------- 
    bar_x_positions_cum.append(ox + B)
        
    dim_location_y = y_base
    # tool.add_chain_dimensions(bar_x_positions_cum, dim_location_y,dim_location_y -d_off, orientation="horizontal")
    tool.add_grouped_chain_dimensions(bar_x_positions_cum, dim_location_y,dim_location_y -d_off, orientation="horizontal")
        
    return {}

def draw_beam_stirrups(tool, geo, origin):
    ox, oy = origin
    bar_layer_key="REBAR_D13"
    
    # 1. Calculate positions (e.g., spacing along the beam length)
    x_positions = calculate_rebar_positions(ox, ox+geo['L'], max_spacing=200)
    
    # 2. Define the shape of ONE stirrup relative to a center point
    # Let's say a stirrup is 300mm wide x 500mm high
    w, h = 300, 500
    
    # 3. Build the list of data
    all_stirrups_data = []
    
    for x in x_positions:
        # Calculate the 4 corners for THIS specific stirrup
        # (Assuming 'x' is the center)
        p1 = (x - w/2, oy)
        p2 = (x + w/2, oy)
        p3 = (x + w/2, oy + h)
        p4 = (x - w/2, oy + h)
        
        # Add this shape to the list
        all_stirrups_data.append([p1, p2, p3, p4])
        
    # 4. DRAW EVERYTHING IN ONE LINE
    # This is clean, readable, and handles layer/closing automatically.
    tool.draw_multiple_polylines(all_stirrups_data, "REBAR_STIRRUP", close=True)