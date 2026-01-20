"""
Floor Framing Plan Generator

Generates DXF drawings for floor joist and deck framing layout.
"""

from dataclasses import dataclass, field
from typing import List, Tuple
from pathlib import Path
import math

from ..config import TeaHouseConfig, get_actual_dimensions
from ..drawing import DXFEngine


@dataclass
class Joist:
    """Represents a floor joist."""

    x: float  # X position of joist centerline
    y_start: float
    y_end: float
    size: str  # Nominal size (e.g., "2x8")
    label: str = ""


@dataclass
class FloorFramingPlan:
    """Generator for floor framing plan drawings."""

    config: TeaHouseConfig
    joists: List[Joist] = field(default_factory=list)
    rim_joists: List[dict] = field(default_factory=list)
    blocking: List[dict] = field(default_factory=list)

    def __post_init__(self):
        """Calculate framing layout based on configuration."""
        self._calculate_framing()

    def _calculate_framing(self) -> None:
        """Calculate floor framing layout."""
        width = self.config.width  # 120" (10')
        depth = self.config.depth  # 144" (12')
        spacing = self.config.framing.joist_spacing
        joist_size = self.config.framing.joist_size
        rim_size = self.config.framing.rim_joist_size

        # Get actual lumber dimensions
        joist_thickness, joist_depth = get_actual_dimensions(joist_size)
        rim_thickness, rim_depth = get_actual_dimensions(rim_size)

        # Rim joists (band joists around perimeter)
        self.rim_joists = [
            # Front rim joist (along width, at y=0)
            {"x": 0, "y": 0, "length": width, "orientation": "horizontal", "size": rim_size},
            # Back rim joist (along width, at y=depth)
            {
                "x": 0,
                "y": depth - rim_thickness,
                "length": width,
                "orientation": "horizontal",
                "size": rim_size,
            },
            # Left rim joist (along depth)
            {"x": 0, "y": rim_thickness, "length": depth - 2 * rim_thickness, "orientation": "vertical", "size": rim_size},
            # Right rim joist (along depth)
            {
                "x": width - rim_thickness,
                "y": rim_thickness,
                "length": depth - 2 * rim_thickness,
                "orientation": "vertical",
                "size": rim_size,
            },
        ]

        # Floor joists - run parallel to the short dimension (10') for shorter spans
        # Joists span from left rim to right rim
        joist_span = width - 2 * rim_thickness  # Inside dimension

        # Calculate joist positions
        self.joists = []
        # Start first joist after front rim joist
        y_start = rim_thickness
        y_end = depth - rim_thickness

        # First joist at y = rim_thickness + joist_thickness/2
        y = rim_thickness + joist_thickness / 2
        joist_num = 1

        while y < y_end - joist_thickness / 2:
            self.joists.append(
                Joist(
                    x=rim_thickness,  # Start after left rim joist
                    y_start=y - joist_thickness / 2,
                    y_end=y + joist_thickness / 2,
                    size=joist_size,
                    label=f"J{joist_num}",
                )
            )
            y += spacing
            joist_num += 1

        # Blocking at midspan (center of joist span)
        mid_x = width / 2
        self.blocking = []
        for i, joist in enumerate(self.joists[:-1]):
            next_joist = self.joists[i + 1]
            self.blocking.append(
                {
                    "x": mid_x - joist_thickness / 2,
                    "y": joist.y_end,
                    "width": joist_thickness,
                    "height": next_joist.y_start - joist.y_end,
                    "size": joist_size,
                }
            )

    def generate(self, output_path: Path) -> dict:
        """
        Generate the floor framing plan DXF file.

        Returns:
            dict: BOM items for floor framing
        """
        engine = DXFEngine(title="Floor Framing Plan")

        # Draw rim joists
        self._draw_rim_joists(engine)

        # Draw floor joists
        self._draw_joists(engine)

        # Draw blocking
        self._draw_blocking(engine)

        # Draw pier locations (dashed - below framing)
        self._draw_pier_locations(engine)

        # Add dimensions
        self._add_dimensions(engine)

        # Add notes and legend
        self._add_notes(engine)

        # Add title block
        engine.add_title_block(
            title="FLOOR FRAMING PLAN - TEA HOUSE",
            sheet="2 of 8",
            scale='1/4" = 1\'-0"',
        )

        # Add north arrow
        engine.add_north_arrow((self.config.width + 24, self.config.depth - 24))

        # Save
        engine.save(output_path)

        return self._get_bom()

    def _draw_rim_joists(self, engine: DXFEngine) -> None:
        """Draw rim/band joists."""
        rim_thickness, rim_depth = get_actual_dimensions(self.config.framing.rim_joist_size)

        for rim in self.rim_joists:
            if rim["orientation"] == "horizontal":
                engine.add_rectangle(
                    rim["x"],
                    rim["y"],
                    rim["length"],
                    rim_thickness,
                    layer="FLOOR_FRAMING",
                )
            else:  # vertical
                engine.add_rectangle(
                    rim["x"],
                    rim["y"],
                    rim_thickness,
                    rim["length"],
                    layer="FLOOR_FRAMING",
                )

    def _draw_joists(self, engine: DXFEngine) -> None:
        """Draw floor joists."""
        joist_thickness, joist_depth = get_actual_dimensions(self.config.framing.joist_size)
        rim_thickness, _ = get_actual_dimensions(self.config.framing.rim_joist_size)
        width = self.config.width

        for joist in self.joists:
            # Draw joist rectangle (plan view - showing thickness)
            engine.add_rectangle(
                rim_thickness,  # Start after left rim
                joist.y_start,
                width - 2 * rim_thickness,  # Span to right rim
                joist_thickness,
                layer="FLOOR_FRAMING",
            )

            # Add X marks at joist ends to show connection to rim
            # Left end
            self._draw_joist_hanger_symbol(
                engine, rim_thickness, (joist.y_start + joist.y_end) / 2, joist_thickness
            )
            # Right end
            self._draw_joist_hanger_symbol(
                engine,
                width - rim_thickness,
                (joist.y_start + joist.y_end) / 2,
                joist_thickness,
            )

    def _draw_joist_hanger_symbol(
        self, engine: DXFEngine, x: float, y: float, size: float
    ) -> None:
        """Draw a symbol indicating joist hanger location."""
        half = size / 2 * 0.7
        engine.add_line((x - half, y - half), (x + half, y + half), layer="SYMBOLS")
        engine.add_line((x - half, y + half), (x + half, y - half), layer="SYMBOLS")

    def _draw_blocking(self, engine: DXFEngine) -> None:
        """Draw blocking between joists."""
        for block in self.blocking:
            engine.add_rectangle(
                block["x"],
                block["y"],
                block["width"],
                block["height"],
                layer="FLOOR_FRAMING",
            )

    def _draw_pier_locations(self, engine: DXFEngine) -> None:
        """Draw pier locations (from foundation) as reference."""
        # Import pier locations from foundation plan logic
        inset = 6.0
        diameter = self.config.foundation.pier_diameter
        width = self.config.width
        depth = self.config.depth

        pier_locations = [
            (inset, inset),
            (width - inset, inset),
            (width - inset, depth - inset),
            (inset, depth - inset),
            (inset, depth / 2),
            (width - inset, depth / 2),
        ]

        for px, py in pier_locations:
            # Draw dashed circle for pier
            engine.add_circle((px, py), diameter / 2, layer="FOUNDATION")

    def _add_dimensions(self, engine: DXFEngine) -> None:
        """Add dimension lines."""
        width = self.config.width
        depth = self.config.depth
        spacing = self.config.framing.joist_spacing

        # Overall dimensions
        engine.add_linear_dimension(
            (0, 0),
            (width, 0),
            distance=-18,
            angle=0,
            text_override=f'{width / 12:.0f}\'-0"',
        )

        engine.add_linear_dimension(
            (0, 0),
            (0, depth),
            distance=-18,
            angle=90,
            text_override=f'{depth / 12:.0f}\'-0"',
        )

        # Joist spacing dimension (show typical spacing)
        if len(self.joists) >= 2:
            j1 = self.joists[0]
            j2 = self.joists[1]
            engine.add_linear_dimension(
                (width + 6, (j1.y_start + j1.y_end) / 2),
                (width + 6, (j2.y_start + j2.y_end) / 2),
                distance=12,
                angle=90,
                text_override=f'{spacing}" O.C. TYP.',
            )

    def _add_notes(self, engine: DXFEngine) -> None:
        """Add construction notes."""
        notes_x = self.config.width + 36
        notes_y = self.config.depth - 12

        joist_size = self.config.framing.joist_size
        rim_size = self.config.framing.rim_joist_size
        spacing = self.config.framing.joist_spacing

        notes = [
            "FLOOR FRAMING NOTES:",
            "",
            f"1. RIM JOISTS: {rim_size} PRESSURE TREATED",
            f"2. FLOOR JOISTS: {joist_size} PRESSURE TREATED @ {spacing}\" O.C.",
            f"3. BLOCKING: {joist_size} PT AT MID-SPAN",
            "4. ALL LUMBER TO BE #2 OR BETTER",
            "5. JOIST HANGERS: SIMPSON LUS28 (OR EQUIV.)",
            "6. FASTEN RIM TO POST BASE WITH (4) 10d NAILS",
            "7. CROWN ALL JOISTS UP",
            "",
            "LEGEND:",
            "  [X] = JOIST HANGER LOCATION",
            "  (O) = PIER LOCATION (BELOW)",
        ]

        for i, note in enumerate(notes):
            engine.add_text(
                note,
                (notes_x, notes_y - i * 6),
                height=3.0,
                layer="TEXT",
            )

    def _get_bom(self) -> dict:
        """Return bill of materials for floor framing."""
        joist_size = self.config.framing.joist_size
        rim_size = self.config.framing.rim_joist_size
        width = self.config.width
        depth = self.config.depth

        # Count joists
        joist_count = len(self.joists)

        # Calculate lengths
        joist_length_ft = math.ceil((width - 3) / 12)  # Round up to nearest foot
        rim_length_long = math.ceil(depth / 12)  # 12' sides
        rim_length_short = math.ceil(width / 12)  # 10' sides

        # Blocking count (one per bay at midspan)
        blocking_count = len(self.blocking)
        blocking_length = 16  # inches (spacing minus joist thickness)

        return {
            "category": "FLOOR FRAMING",
            "items": [
                {
                    "qty": 2,
                    "description": f"{rim_size} PT rim joist",
                    "length": f"{rim_length_short}'",
                },
                {
                    "qty": 2,
                    "description": f"{rim_size} PT rim joist",
                    "length": f"{rim_length_long}'",
                },
                {
                    "qty": joist_count,
                    "description": f"{joist_size} PT floor joist",
                    "length": f"{joist_length_ft}'",
                },
                {
                    "qty": blocking_count,
                    "description": f"{joist_size} PT blocking",
                    "length": f'{blocking_length}"',
                },
                {
                    "qty": joist_count * 2,
                    "description": "Simpson LUS28 joist hanger",
                    "length": "",
                },
                {
                    "qty": 1,
                    "description": "Joist hanger nails (10d x 1.5\")",
                    "length": "5 lb box",
                },
                {
                    "qty": 1,
                    "description": "16d galvanized nails",
                    "length": "5 lb box",
                },
            ],
        }
