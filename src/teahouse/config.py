"""
Configuration management for tea house blueprint generator.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import yaml


@dataclass
class CircularWindowConfig:
    enabled: bool = True
    diameter: float = 36.0  # inches
    wall: str = "east"
    center_x: float = 60.0  # from left edge of wall
    center_height: float = 54.0  # from floor


@dataclass
class RectangularWindowConfig:
    enabled: bool = True
    width: float = 36.0
    height: float = 24.0
    wall: str = "east"
    center_x: float = 60.0
    sill_height: float = 78.0


@dataclass
class EntryDoorConfig:
    enabled: bool = True
    width: float = 72.0  # inches (double shoji)
    height: float = 80.0
    wall: str = "south"
    center_x: float = 72.0  # from left edge of wall


@dataclass
class ElectricalConduitConfig:
    enabled: bool = True
    entry_wall: str = "north"
    entry_height: float = 12.0


@dataclass
class FoundationConfig:
    type: str = "piers"  # piers, skids, or slab
    pier_diameter: float = 12.0
    pier_depth: float = 18.0


@dataclass
class FramingConfig:
    stud_spacing: float = 16.0  # inches on center
    joist_spacing: float = 16.0
    rafter_spacing: float = 16.0
    stud_size: str = "2x4"
    joist_size: str = "2x8"
    rim_joist_size: str = "2x10"
    rafter_size: str = "2x8"
    hip_rafter_size: str = "2x10"
    ridge_size: str = "2x10"
    header_size: str = "2x12"


@dataclass
class DrawingConfig:
    scale: float = 1.0  # 1 unit = 1 inch
    dimension_text_height: float = 3.0
    annotation_text_height: float = 4.0
    title_text_height: float = 8.0


@dataclass
class TeaHouseConfig:
    """Main configuration for tea house blueprint generation."""

    # Overall dimensions (in inches)
    width: float = 120.0  # 10 feet
    depth: float = 144.0  # 12 feet
    wall_height: float = 96.0  # 8 feet
    roof_pitch: float = 4.0  # rise per 12" run
    overhang: float = 12.0  # roof overhang

    # Sub-configurations
    foundation: FoundationConfig = field(default_factory=FoundationConfig)
    framing: FramingConfig = field(default_factory=FramingConfig)
    circular_window: CircularWindowConfig = field(default_factory=CircularWindowConfig)
    rectangular_window: RectangularWindowConfig = field(default_factory=RectangularWindowConfig)
    entry_door: EntryDoorConfig = field(default_factory=EntryDoorConfig)
    electrical_conduit: ElectricalConduitConfig = field(default_factory=ElectricalConduitConfig)
    drawing: DrawingConfig = field(default_factory=DrawingConfig)

    @classmethod
    def from_yaml(cls, path: Path) -> "TeaHouseConfig":
        """Load configuration from a YAML file."""
        with open(path, "r") as f:
            data = yaml.safe_load(f)

        config = cls()

        # Load dimensions
        if "dimensions" in data:
            dims = data["dimensions"]
            config.width = dims.get("width", config.width)
            config.depth = dims.get("depth", config.depth)
            config.wall_height = dims.get("wall_height", config.wall_height)
            config.roof_pitch = dims.get("roof_pitch", config.roof_pitch)
            config.overhang = dims.get("overhang", config.overhang)

        # Load foundation config
        if "foundation" in data:
            fnd = data["foundation"]
            config.foundation = FoundationConfig(
                type=fnd.get("type", "piers"),
                pier_diameter=fnd.get("pier_diameter", 12.0),
                pier_depth=fnd.get("pier_depth", 18.0),
            )

        # Load framing config
        if "framing" in data:
            frm = data["framing"]
            config.framing = FramingConfig(
                stud_spacing=frm.get("stud_spacing", 16.0),
                joist_spacing=frm.get("joist_spacing", 16.0),
                rafter_spacing=frm.get("rafter_spacing", 16.0),
                stud_size=frm.get("stud_size", "2x4"),
                joist_size=frm.get("joist_size", "2x8"),
                rim_joist_size=frm.get("rim_joist_size", "2x10"),
                rafter_size=frm.get("rafter_size", "2x8"),
                hip_rafter_size=frm.get("hip_rafter_size", "2x10"),
                ridge_size=frm.get("ridge_size", "2x10"),
                header_size=frm.get("header_size", "2x12"),
            )

        # Load feature configs
        if "features" in data:
            features = data["features"]

            if "circular_window" in features:
                cw = features["circular_window"]
                config.circular_window = CircularWindowConfig(
                    enabled=cw.get("enabled", True),
                    diameter=cw.get("diameter", 36.0),
                    wall=cw.get("wall", "east"),
                    center_x=cw.get("center_x", 60.0),
                    center_height=cw.get("center_height", 54.0),
                )

            if "rectangular_window" in features:
                rw = features["rectangular_window"]
                config.rectangular_window = RectangularWindowConfig(
                    enabled=rw.get("enabled", True),
                    width=rw.get("width", 36.0),
                    height=rw.get("height", 24.0),
                    wall=rw.get("wall", "east"),
                    center_x=rw.get("center_x", 60.0),
                    sill_height=rw.get("sill_height", 78.0),
                )

            if "entry_door" in features:
                ed = features["entry_door"]
                config.entry_door = EntryDoorConfig(
                    enabled=ed.get("enabled", True),
                    width=ed.get("width", 72.0),
                    height=ed.get("height", 80.0),
                    wall=ed.get("wall", "south"),
                    center_x=ed.get("center_x", 72.0),
                )

            if "electrical_conduit" in features:
                ec = features["electrical_conduit"]
                config.electrical_conduit = ElectricalConduitConfig(
                    enabled=ec.get("enabled", True),
                    entry_wall=ec.get("entry_wall", "north"),
                    entry_height=ec.get("entry_height", 12.0),
                )

        # Load drawing config
        if "drawing" in data:
            drw = data["drawing"]
            config.drawing = DrawingConfig(
                scale=drw.get("scale", 1.0),
                dimension_text_height=drw.get("dimension_text_height", 3.0),
                annotation_text_height=drw.get("annotation_text_height", 4.0),
                title_text_height=drw.get("title_text_height", 8.0),
            )

        return config

    def get_width_feet(self) -> float:
        """Return width in feet."""
        return self.width / 12.0

    def get_depth_feet(self) -> float:
        """Return depth in feet."""
        return self.depth / 12.0

    def get_wall_height_feet(self) -> float:
        """Return wall height in feet."""
        return self.wall_height / 12.0


# Lumber actual dimensions (nominal -> actual in inches)
LUMBER_ACTUAL_DIMENSIONS = {
    "2x4": (1.5, 3.5),
    "2x6": (1.5, 5.5),
    "2x8": (1.5, 7.25),
    "2x10": (1.5, 9.25),
    "2x12": (1.5, 11.25),
    "4x4": (3.5, 3.5),
    "4x6": (3.5, 5.5),
    "6x6": (5.5, 5.5),
}


def get_actual_dimensions(nominal: str) -> tuple[float, float]:
    """Get actual lumber dimensions from nominal size."""
    return LUMBER_ACTUAL_DIMENSIONS.get(nominal, (0, 0))
