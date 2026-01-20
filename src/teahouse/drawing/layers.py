"""
Layer definitions for construction drawings.

Standard CAD layer organization for architectural drawings.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class LayerConfig:
    """Configuration for a DXF layer."""

    name: str
    color: int  # AutoCAD color index (ACI)
    linetype: str = "CONTINUOUS"
    lineweight: int = 25  # 0.25mm default
    description: str = ""


# Standard layer definitions for construction drawings
LAYERS = {
    # Structural layers
    "FOUNDATION": LayerConfig(
        name="A-FNDN",
        color=8,  # Gray
        lineweight=35,
        description="Foundation elements",
    ),
    "FLOOR_FRAMING": LayerConfig(
        name="S-FRAM-FLOR",
        color=3,  # Green
        lineweight=25,
        description="Floor joists and framing",
    ),
    "WALL_FRAMING": LayerConfig(
        name="S-FRAM-WALL",
        color=5,  # Blue
        lineweight=25,
        description="Wall studs and framing",
    ),
    "ROOF_FRAMING": LayerConfig(
        name="S-FRAM-ROOF",
        color=1,  # Red
        lineweight=25,
        description="Roof rafters and framing",
    ),
    # Architectural layers
    "WALLS": LayerConfig(
        name="A-WALL",
        color=7,  # White/Black
        lineweight=50,
        description="Wall outlines",
    ),
    "WALLS_HIDDEN": LayerConfig(
        name="A-WALL-HIDN",
        color=8,  # Gray
        linetype="HIDDEN",
        lineweight=18,
        description="Hidden wall lines",
    ),
    "DOORS": LayerConfig(
        name="A-DOOR",
        color=4,  # Cyan
        lineweight=25,
        description="Door openings and swings",
    ),
    "WINDOWS": LayerConfig(
        name="A-GLAZ",
        color=4,  # Cyan
        lineweight=25,
        description="Windows and glazing",
    ),
    # Annotation layers
    "DIMENSIONS": LayerConfig(
        name="A-ANNO-DIMS",
        color=2,  # Yellow
        lineweight=18,
        description="Dimension lines and text",
    ),
    "TEXT": LayerConfig(
        name="A-ANNO-TEXT",
        color=7,  # White/Black
        lineweight=18,
        description="General text and notes",
    ),
    "TITLE": LayerConfig(
        name="A-ANNO-TTLB",
        color=7,  # White/Black
        lineweight=35,
        description="Title block",
    ),
    "SYMBOLS": LayerConfig(
        name="A-ANNO-SYMB",
        color=6,  # Magenta
        lineweight=18,
        description="Drawing symbols and callouts",
    ),
    # Utility layers
    "CENTERLINE": LayerConfig(
        name="A-ANNO-CNTR",
        color=1,  # Red
        linetype="CENTER",
        lineweight=13,
        description="Centerlines",
    ),
    "ELECTRICAL": LayerConfig(
        name="E-COND",
        color=1,  # Red
        linetype="DASHED",
        lineweight=18,
        description="Electrical conduit (future)",
    ),
    "HATCH": LayerConfig(
        name="A-AREA-PATT",
        color=8,  # Gray
        lineweight=13,
        description="Hatch patterns",
    ),
    "DEFPOINTS": LayerConfig(
        name="DEFPOINTS",
        color=7,
        lineweight=0,
        description="Non-printing definition points",
    ),
}


def get_layer(key: str) -> LayerConfig:
    """Get layer configuration by key."""
    return LAYERS.get(key, LAYERS["TEXT"])
