import math
from typing import List, Tuple, Dict
from structural_components import ConcreteRect # Type hinting

def calculate_rebar_spacing(start_val: float, end_val: float, max_spacing: float, 
                            offset_start=0, offset_end=0, snap_module=50) -> Tuple[List[float], Dict]:
    """
    Calculates symmetric rebar coordinates with FIXED covers.
    Returns: 
        1. List of positions (floats)
        2. Metadata dictionary (for labeling later)
    """
    # 1. Normalize
    if start_val > end_val:
        start_val, end_val = end_val, start_val
        
    effective_start = start_val + offset_start
    effective_end = end_val - offset_end
    effective_span = effective_end - effective_start
    
    if effective_span <= 0: return [], {}
    
    # 2. Determine Minimum Bars
    min_gaps = math.ceil(effective_span / max_spacing)
    if min_gaps == 0: min_gaps = 1
    
    # 3. Determine Standard Spacing (Rounded down to snap_module)
    theoretical = effective_span / min_gaps   
    standard_spacing = math.floor(theoretical / snap_module) * snap_module
    
    if standard_spacing <= 0:
        standard_spacing = math.floor(theoretical / 10) * 10 
    if standard_spacing <= 0:
        standard_spacing = theoretical
        
    # 4. Iteratively find balanced layout
    final_gaps = min_gaps
    edge_gap = 0
    
    while True:
        middle_gaps = final_gaps - 2
        if middle_gaps < 0: middle_gaps = 0
        
        occupied_length = middle_gaps * standard_spacing
        remainder = effective_span - occupied_length
        edge_gap = remainder / 2.0
        
        # Valid if edge gap is positive and <= max_spacing
        if 0 < edge_gap <= max_spacing:
            break 
        else:
            final_gaps += 1
            if final_gaps > 1000: # Safety break
                standard_spacing = effective_span/min_gaps
                edge_gap = standard_spacing
                break

    # 5. Generate Coordinates
    positions = []
    # First Bar
    positions.append(round(effective_start, 3))
    
    current_pos = effective_start
    for i in range(final_gaps):
        if i == 0: step = edge_gap
        elif i == final_gaps - 1: step = edge_gap
        else: step = standard_spacing
            
        current_pos += step
        positions.append(round(current_pos, 3))
        
    metadata = {
        "count": len(positions),
        "spacing": standard_spacing,
        "edge_gap": round(edge_gap, 1)
    }
    return positions, metadata

def calculate_linear_zones(total_start: float, total_end: float, 
                           obstructions: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    """
    Calculates valid 'Safe Zones' between obstructions.
    Used for placing rebar between Geta Beams.
    
    Args:
        total_start: Start of the slab (e.g., 0)
        total_end: End of the slab (e.g., 7000)
        obstructions: List of (start, end) tuples for beams.
        
    Returns:
        List of (zone_start, zone_end) tuples.
    """
    # Sort obstructions by position
    sorted_obs = sorted(obstructions, key=lambda x: x[0])
    
    zones = []
    current_pointer = total_start
    
    for obs_start, obs_end in sorted_obs:
        # Check if there is space before this obstruction
        if obs_start > current_pointer:
            zones.append((current_pointer, obs_start))
        
        # Move pointer to end of obstruction
        current_pointer = max(current_pointer, obs_end)
        
    # Check space after last obstruction
    if current_pointer < total_end:
        zones.append((current_pointer, total_end))
        
    return zones