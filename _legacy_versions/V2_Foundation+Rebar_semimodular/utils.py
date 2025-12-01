#utils.py

import math

def calculate_rebar_positions(start_val, end_val, max_spacing, offset_start=0, offset_end=0, snap_module=50):
    """
    Calculates symmetric rebar coordinates with FIXED covers.   
    Strategy: "Balanced Edges"
    1. Keeps Start and End covers EXACT.
    2. Forces all middle bars to be on a 'snap_module' grid (e.g., 200mm).
    3. Pushes the non-standard remainder symmetrically to the First and Last gap.
    
    Args:
        start_val, end_val: Start and end line position.
        max_spacing: Maximum allowable spacing.
        offset_start, offset_end: offset from start and end if necessary.
        snap_module: The preferred multiple for spacing (e.g., 50 means 150, 200, 250...).
        
    Returns:
        list: Coordinates [x1, x2, ...]
    """
    # 1. Normalize direction
    if start_val > end_val:
        start_val, end_val = end_val, start_val
        
    effective_start = start_val + offset_start
    effective_end = end_val - offset_end
    effective_span = effective_end - effective_start
    
    if effective_span <= 0: return []
    
    # 2. Determine Minimum Bars required
    # (Just to establish the baseline logic)
    min_gaps = math.ceil(effective_span / max_spacing)
    if min_gaps == 0: min_gaps = 1
    
    # 3. Determine the "Standard Spacing" (Middle Spacing)
    # Calculate exact theoretical spacing
    theoretical = effective_span / min_gaps   
    # Round DOWN to the nearest snap_module (e.g., 193.3 -> 150)
    # If we rounded UP, we might exceed max_spacing, so we usually round down or nearest.
    # Let's try rounding down to ensure we represent "major spacing" safely.
    standard_spacing = math.floor(theoretical / snap_module) * snap_module
    
    # If rounding down made it 0 or too small, fallback to a smaller snap (like 10mm) or exact
    if standard_spacing <= 0:
        standard_spacing = math.floor(theoretical / 10) * 10 
    if standard_spacing <= 0:
        standard_spacing = theoretical # Give up and use decimal
        
    # 4. Iteratively find the bar count that satisfies Edge Conditions
    # We increase the number of bars until the Edge Gaps are <= max_spacing
    
    final_gaps = min_gaps
    edge_gap = 0
    middle_gaps = 0
    
    while True:
        # We reserve 2 gaps for the edges (Start Gap and End Gap)
        # The rest are "Standard Middle Gaps"
        middle_gaps = final_gaps - 2
        
        if middle_gaps < 0: middle_gaps = 0
        
        # How much length is taken by the standard middle?
        occupied_length = middle_gaps * standard_spacing
        
        # What is left for the two edges?
        remainder = effective_span - occupied_length
        
        # Split symmetrically
        edge_gap = remainder / 2.0
        
        # Check validity:
        # 1. Edge gap must be positive
        # 2. Edge gap must be <= max_spacing
        if edge_gap > 0 and edge_gap <= max_spacing:
            break # Found a valid layout!
        else:
            # If edge gap is too big (invalid), OR negative (too many middle bars),
            # we need to change strategy. 
            # Usually, if edge > max, we just add another bar (increase gaps)
            final_gaps += 1
            
            # Safety break to prevent infinite loops in weird geometry
            if final_gaps > 1000: 
                # Fallback to simple equal spacing
                return [effective_start + i*(effective_span/min_gaps) for i in range(min_gaps+1)]

    # 5. Generate Coordinates
    positions = []
    
    # First Bar (Fixed at Start Cover)
    positions.append(effective_start)
    
    current_pos = effective_start
    
    for i in range(final_gaps):
        # Determine the spacing for this specific gap
        if i == 0:
            step = edge_gap # First gap
        elif i == final_gaps - 1:
            step = edge_gap # Last gap
        else:
            step = standard_spacing # Middle gaps
            
        current_pos += step
        # Round to 2 decimals to avoid floating point errors (e.g. 300.00000001)
        current_pos = round(current_pos, 3)
        positions.append(current_pos)
        
    return positions

# def calculate_rebar_positions(start_val, end_val, max_spacing, cover_start=40, cover_end=40, round_step=10):
#     """
#     Calculates symmetric, site-friendly rebar coordinates.
    
#     Logic:
#     1. Calculates theoretical spacing (e.g., 193.3mm).
#     2. Rounds DOWN to nearest 'round_step' (e.g., 190mm).
#     3. Centers the array, adding the difference to the start/end covers.
    
#     Args:
#         start_val (float): Start coordinate.
#         end_val (float): End coordinate.
#         max_spacing (float): Max allowed spacing.
#         cover_start (float): Min cover at start.
#         cover_end (float): Min cover at end.
#         round_step (int): Round spacing to nearest (5 or 10).
        
#     Returns:
#         list: Coordinates [x1, x2, ...]
#     """
#     # 1. Normalize direction
#     if start_val > end_val:
#         start_val, end_val = end_val, start_val
        
#     effective_start = start_val + cover_start
#     effective_end = end_val - cover_end
#     effective_span = effective_end - effective_start
    
#     if effective_span <= 0:
#         return []

#     # 2. Calculate required gaps
#     num_gaps = math.ceil(effective_span / max_spacing)
#     if num_gaps == 0: num_gaps = 1

#     # 3. Calculate "Site Friendly" Spacing
#     exact_spacing = effective_span / num_gaps
    
#     # Round DOWN to multiple of round_step (e.g., 193.3 -> 190)
#     # logic: floor(193.3 / 10) * 10 = 19 * 10 = 190
#     friendly_spacing = math.floor(exact_spacing / round_step) * round_step
    
#     # Safety: If rounding makes it 0 (tiny span), fallback to exact
#     if friendly_spacing <= 0:
#         friendly_spacing = exact_spacing

#     # 4. Center the Array (Symmetry)
#     # Total length consumed by our friendly spacing
#     total_occupancy = friendly_spacing * num_gaps
    
#     # The "Leftover" space is split equally to start and end
#     remainder = effective_span - total_occupancy
#     offset = remainder / 2.0
    
#     # 5. Generate Coordinates
#     positions = []
#     actual_start_pos = effective_start + offset
    
#     for i in range(num_gaps + 1):
#         pos = actual_start_pos + (i * friendly_spacing)
#         positions.append(pos)
        
#     return positions

# def calculate_rebar_positions(start_val, end_val, max_spacing, cover_start=40, cover_end=40):
#     """
#     Calculates symmetric rebar coordinates along a line.
    
#     Args:
#         start_val (float): Starting coordinate (e.g., Wall Edge 0).
#         end_val (float): Ending coordinate (e.g., Wall Edge 5000).
#         max_spacing (float): Maximum allowable spacing (e.g., 200).
#         cover_start (float): Concrete cover at start.
#         cover_end (float): Concrete cover at end.
        
#     Returns:
#         list: A list of float coordinates [x1, x2, x3...] for the bars.
#     """
#     # 1. Determine the zone where bars can exist
#     # If drawing left-to-right, we assume end > start
#     if start_val > end_val:
#         start_val, end_val = end_val, start_val # Swap if backwards
        
#     effective_start = start_val + cover_start
#     effective_end = end_val - cover_end
#     effective_span = effective_end - effective_start
    
#     if effective_span <= 0:
#         return [] # No space for bars

#     # 2. Calculate optimal number of gaps
#     # We round UP to ensure we never exceed max_spacing
#     num_gaps = math.ceil(effective_span / max_spacing)
    
#     # Avoid division by zero if single bar
#     if num_gaps == 0: num_gaps = 1

#     # 3. Calculate actual symmetrical spacing
#     actual_spacing = effective_span / num_gaps
    
#     # 4. Generate Coordinates
#     positions = []
#     # Number of bars = number of gaps + 1
#     num_bars = num_gaps + 1
    
#     for i in range(num_bars):
#         pos = effective_start + (i * actual_spacing)
#         positions.append(pos)
        
#     return positions