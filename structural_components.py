from dataclasses import dataclass
from typing import List, Tuple, Optional

# A generic Point type alias
Point2D = Tuple[float, float]

@dataclass
class DrawingEntity:
    """
    Base class for anything that can be drawn.
    We keep this empty of fields to avoid dataclass inheritance conflicts.
    It serves as a Type identification for the backend.
    """
    pass

@dataclass
class GenericLine(DrawingEntity):
    start: Point2D
    end: Point2D
    layer_key: str

@dataclass
class ConcreteRect(DrawingEntity):
    """Represents a rectangular concrete element (Pad, Beam, Stone, etc)."""
    origin: Point2D
    width: float
    height: float
    layer_key: str                  # Mandatory
    hatch_key: Optional[str] = None # Optional (Has Default, so must be at end)
    
    def get_corners(self) -> List[Point2D]:
        """Returns the 4 corners for a polyline: BL, BR, TR, TL."""
        x, y = self.origin
        w, h = self.width, self.height
        return [
            (x, y),         # Bottom-Left
            (x + w, y),     # Bottom-Right
            (x + w, y + h), # Top-Right
            (x, y + h)      # Top-Left
        ]
    
    def get_center_top(self) -> Point2D:
        """Helper for placing text or dimensions."""
        x, y = self.origin
        return (x + self.width / 2, y + self.height)

@dataclass
class RebarLine(DrawingEntity):
    """Represents a straight rebar (Plan view distribution or Section view)."""
    start: Point2D
    end: Point2D
    layer_key: str                  # Mandatory
    hatch_key: Optional[str] = None # Optional
    
    def get_geometry(self) -> List[Point2D]:
        return [self.start, self.end]

@dataclass
class RebarUBar(DrawingEntity):
    """Represents a U-Shaped Bar (e.g., Main Cage)."""
    x_min: float
    y_min: float
    x_max: float
    y_max: float
    layer_key: str                  # Mandatory
    orientation: str = "up"         # Default (Has Default)
    hatch_key: Optional[str] = None # Optional (Has Default)
    bend_length: Optional[float] = None
    
    def get_polylines(self) -> List[List[Point2D]]:
        """
        Returns list of polylines. 
        If orientation is 'double', returns [bottom_u, top_u].
        """
       
        
        # Logic for Double U Cage
        if self.orientation == "double":
            # Default: Full height (if bend_length is None)
            full_height = self.y_max - self.y_min
            # Use specific length if provided, otherwise use full height
            leg_h = self.bend_length if self.bend_length else full_height            
            # Safety: Leg cannot exceed full height
            leg_h = min(leg_h, full_height)
             # Bottom U (Sits on Floor, legs go UP)
            pl_bot = [
                (self.x_min, self.y_min + leg_h), # Top of Left Leg
                (self.x_min, self.y_min),         # Bottom Left
                (self.x_max, self.y_min),         # Bottom Right
                (self.x_max, self.y_min + leg_h)  # Top of Right Leg
            ]
            
            # Top U (Hangs from Ceiling, legs go DOWN)
            pl_top = [
                (self.x_min, self.y_max - leg_h), # Bottom of Left Leg
                (self.x_min, self.y_max),         # Top Left
                (self.x_max, self.y_max),         # Top Right
                (self.x_max, self.y_max - leg_h)  # Bottom of Right Leg
            ]
            # # Bottom U (Floor)
            # pl_bot = [
            #     (self.x_min, self.y_max),
            #     (self.x_min, self.y_min),
            #     (self.x_max, self.y_min),
            #     (self.x_max, self.y_max)
            # ]
            # # Top U (Ceiling)
            # pl_top = [
            #     (self.x_min, self.y_min),
            #     (self.x_min, self.y_max),
            #     (self.x_max, self.y_max),
            #     (self.x_max, self.y_min)
            # ]
            return [pl_bot, pl_top]
        
        # Standard U (Side view / Stirrup Logic)
        if self.orientation == "down":
             # Inverted U with feet (Geta Stirrup style)
             # x_min/max are the vertical legs
             foot = 200 # Standard foot length
             foot = self.bend_length if self.bend_length else 200
             return [[
                 (self.x_min - foot, self.y_min), # Left Foot
                 (self.x_min, self.y_min),        # Left Heel
                 (self.x_min, self.y_max),        # Top Left
                 (self.x_max, self.y_max),        # Top Right
                 (self.x_max, self.y_min),        # Right Heel
                 (self.x_max + foot, self.y_min)  # Right Foot
             ]]
             
        return []