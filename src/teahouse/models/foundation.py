"""
Foundation Plan Generator

Generates DXF drawings for concrete pier foundation layout.
"""

from dataclasses import dataclass, field
from typing import List, Tuple
from pathlib import Path

from ..config import TeaHouseConfig
from ..drawing import DXFEngine


@dataclass
class PierLocation:
    """Represents a single foundation pier."""

    x: float  # Center X coordinate (inches)
    y: float  # Center Y coordinate (inches)
    diameter: float  # Pier diameter (inches)
    label: str  # Pier identifier (P1, P2, etc.)


@dataclass
class FoundationPlan:
    """Generator for foundation plan drawings."""

    config: TeaHouseConfig
    piers: List[PierLocation] = field(default_factory=list)

    def __post_init__(self):
        """Calculate pier locations based on configuration."""
        self._calculate_piers()

    def _calculate_piers(self) -> None:
        """
        Calculate pier locations.

        For a 10'x12' structure, we use 6 piers:
        - 4 at corners
        - 2 at midpoints of the long (12') sides
        """
        width = self.config.width  # 120" (10')
        depth = self.config.depth  # 144" (12')
        diameter = self.config.foundation.pier_diameter

        # Inset piers from edge to center under rim joists
        # Typically 3.5" inset (half of a 2x beam width) + adjustment
        inset = 6.0  # inches from outer edge to pier center

        self.piers = [
            # Corner piers
            PierLocation(inset, inset, diameter, "P1"),
            PierLocation(width - inset, inset, diameter, "P2"),
            PierLocation(width - inset, depth - inset, diameter, "P3"),
            PierLocation(inset, depth - inset, diameter, "P4"),
            # Mid-span piers on long sides (for 12' span)
            PierLocation(inset, depth / 2, diameter, "P5"),
            PierLocation(width - inset, depth / 2, diameter, "P6"),
        ]

    def generate(self, output_path: Path) -> dict:
        """
        Generate the foundation plan DXF file.

        Returns:
            dict: BOM items for foundation
        """
        engine = DXFEngine(title="Foundation Plan")

        # Draw building outline (dashed - above foundation)
        self._draw_building_outline(engine)

        # Draw piers
        self._draw_piers(engine)

        # Add dimensions
        self._add_dimensions(engine)

        # Add notes
        self._add_notes(engine)

        # Add title block
        engine.add_title_block(
            title="FOUNDATION PLAN - TEA HOUSE",
            sheet="1 of 8",
            scale='1/4" = 1\'-0"',
        )

        # Add north arrow
        engine.add_north_arrow((self.config.width + 24, self.config.depth - 24))

        # Save
        engine.save(output_path)

        return self._get_bom()

    def _draw_building_outline(self, engine: DXFEngine) -> None:
        """Draw the building footprint outline."""
        width = self.config.width
        depth = self.config.depth

        # Building outline (dashed to show it's above)
        engine.add_rectangle(0, 0, width, depth, layer="WALLS_HIDDEN")

        # Add centerlines
        engine.add_line(
            (width / 2, -12),
            (width / 2, depth + 12),
            layer="CENTERLINE",
        )
        engine.add_line(
            (-12, depth / 2),
            (width + 12, depth / 2),
            layer="CENTERLINE",
        )

    def _draw_piers(self, engine: DXFEngine) -> None:
        """Draw all foundation piers."""
        for pier in self.piers:
            # Pier circle
            engine.add_circle(
                (pier.x, pier.y),
                pier.diameter / 2,
                layer="FOUNDATION",
            )

            # Pier centerlines (small cross)
            cross_size = pier.diameter * 0.4
            engine.add_line(
                (pier.x - cross_size, pier.y),
                (pier.x + cross_size, pier.y),
                layer="CENTERLINE",
            )
            engine.add_line(
                (pier.x, pier.y - cross_size),
                (pier.x, pier.y + cross_size),
                layer="CENTERLINE",
            )

            # Pier label
            engine.add_text(
                pier.label,
                (pier.x + pier.diameter / 2 + 3, pier.y + pier.diameter / 2 + 3),
                height=4.0,
                layer="TEXT",
            )

    def _add_dimensions(self, engine: DXFEngine) -> None:
        """Add dimension lines to the drawing."""
        width = self.config.width
        depth = self.config.depth
        inset = 6.0

        # Overall dimensions (outside)
        # Width dimension (bottom)
        engine.add_linear_dimension(
            (0, 0),
            (width, 0),
            distance=-18,
            angle=0,
            text_override=f'{width / 12:.0f}\'-0"',
        )

        # Depth dimension (left side)
        engine.add_linear_dimension(
            (0, 0),
            (0, depth),
            distance=-18,
            angle=90,
            text_override=f'{depth / 12:.0f}\'-0"',
        )

        # Pier spacing dimensions
        # Horizontal spacing (top, between P4 and P3)
        engine.add_linear_dimension(
            (inset, depth + 6),
            (width - inset, depth + 6),
            distance=12,
            angle=0,
            text_override=f'{(width - 2 * inset) / 12:.1f}\'',
        )

        # Vertical spacing (right side, P2 to P6 to P3)
        engine.add_linear_dimension(
            (width + 6, inset),
            (width + 6, depth / 2),
            distance=12,
            angle=90,
        )
        engine.add_linear_dimension(
            (width + 6, depth / 2),
            (width + 6, depth - inset),
            distance=12,
            angle=90,
        )

        # Pier inset dimensions
        engine.add_linear_dimension(
            (0, inset),
            (inset, inset),
            distance=-6,
            angle=0,
            text_override='6"',
        )

    def _add_notes(self, engine: DXFEngine) -> None:
        """Add construction notes."""
        notes_x = self.config.width + 36
        notes_y = self.config.depth - 12

        notes = [
            "FOUNDATION NOTES:",
            "",
            f"1. (6) CONCRETE PIERS - {self.config.foundation.pier_diameter}\" DIA. SONOTUBE",
            f"2. PIER DEPTH: {self.config.foundation.pier_depth}\" MIN. BELOW GRADE",
            "3. CONCRETE: 3000 PSI MIN.",
            "4. INSTALL SIMPSON ABU66 POST BASE IN WET CONCRETE",
            "5. PIERS TO BE PLUMB AND LEVEL TO 1/8\"",
            "6. VERIFY SETBACKS PER LOCAL REQUIREMENTS",
            "   - 3' MIN FROM PROPERTY LINE",
            "   - 6' MIN FROM OTHER STRUCTURES",
        ]

        for i, note in enumerate(notes):
            engine.add_text(
                note,
                (notes_x, notes_y - i * 6),
                height=3.0,
                layer="TEXT",
            )

    def _get_bom(self) -> dict:
        """Return bill of materials for foundation."""
        pier_count = len(self.piers)
        diameter = self.config.foundation.pier_diameter
        depth = self.config.foundation.pier_depth

        # Calculate concrete volume (cubic yards)
        import math

        pier_volume_cf = math.pi * (diameter / 2 / 12) ** 2 * (depth / 12)  # cubic feet per pier
        total_volume_cy = (pier_volume_cf * pier_count) / 27  # convert to cubic yards

        return {
            "category": "FOUNDATION",
            "items": [
                {
                    "qty": pier_count,
                    "description": f'{diameter}" Sonotube forms',
                    "length": f'{depth}"',
                },
                {
                    "qty": pier_count,
                    "description": "Simpson ABU66 post base",
                    "length": "",
                },
                {
                    "qty": pier_count,
                    "description": "1/2\" x 10\" J-bolt",
                    "length": "",
                },
                {
                    "qty": 1,
                    "description": f"Concrete (3000 psi)",
                    "length": f"{total_volume_cy:.2f} cu yd",
                },
            ],
        }
