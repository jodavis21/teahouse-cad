"""
Hip Roof Framing Plan Generator

Generates DXF drawings for hip roof framing layout including:
- Common rafters
- Hip rafters
- Jack rafters
- Ridge board
- Ceiling joists
"""

from dataclasses import dataclass, field
from typing import List, Tuple
from pathlib import Path
import math

from ..config import TeaHouseConfig, get_actual_dimensions
from ..drawing import DXFEngine


@dataclass
class Rafter:
    """Represents a roof rafter."""

    start: Tuple[float, float]  # Start point (at wall plate)
    end: Tuple[float, float]  # End point (at ridge or hip)
    rafter_type: str  # "common", "hip", "jack"
    size: str
    length: float  # Actual length along slope
    label: str = ""


@dataclass
class HipRoofPlan:
    """Generator for hip roof framing plan drawings."""

    config: TeaHouseConfig
    common_rafters: List[Rafter] = field(default_factory=list)
    hip_rafters: List[Rafter] = field(default_factory=list)
    jack_rafters: List[Rafter] = field(default_factory=list)
    ridge: dict = field(default_factory=dict)
    ceiling_joists: List[dict] = field(default_factory=list)

    def __post_init__(self):
        """Calculate roof framing based on configuration."""
        self._calculate_roof_framing()

    def _calculate_roof_framing(self) -> None:
        """Calculate complete roof framing layout."""
        width = self.config.width  # 120" (10')
        depth = self.config.depth  # 144" (12')
        pitch = self.config.roof_pitch  # 4:12
        overhang = self.config.overhang  # 12"
        spacing = self.config.framing.rafter_spacing

        # Calculate roof geometry
        # For a hip roof on a rectangular building:
        # - The ridge runs parallel to the long dimension
        # - Ridge length = depth - width (difference between long and short sides)
        # - Hip rafters run from corners to ridge ends at 45 degrees in plan view

        # Half-width (run for common rafters from plate to ridge)
        half_width = width / 2
        ridge_length = depth - width  # For 10x12: ridge = 24" (2')

        # Ridge position (centered)
        ridge_y_start = width / 2  # Where ridge starts
        ridge_y_end = depth - width / 2  # Where ridge ends
        ridge_x = width / 2  # Centered on width

        # Ridge height above plate
        ridge_height = half_width * (pitch / 12)

        # Store ridge info
        self.ridge = {
            "start": (ridge_x, ridge_y_start),
            "end": (ridge_x, ridge_y_end),
            "length": ridge_length,
            "height": ridge_height,
        }

        # Common rafter calculations
        # Run = half_width, Rise = run * pitch/12
        common_run = half_width
        common_rise = common_run * (pitch / 12)
        common_length = math.sqrt(common_run ** 2 + common_rise ** 2)
        # Add overhang
        common_total_length = common_length + overhang * math.sqrt(1 + (pitch / 12) ** 2)

        # Hip rafter calculations
        # Hip run = half_width * sqrt(2) (diagonal in plan)
        hip_run = half_width * math.sqrt(2)
        hip_rise = common_rise  # Same rise to reach ridge height
        hip_length = math.sqrt(hip_run ** 2 + hip_rise ** 2)
        # Hip overhang is diagonal
        hip_overhang = overhang * math.sqrt(2)
        hip_total_length = hip_length + hip_overhang * math.sqrt(1 + (hip_rise / hip_run) ** 2)

        rafter_size = self.config.framing.rafter_size
        hip_rafter_size = self.config.framing.hip_rafter_size

        # Generate common rafters along ridge
        self.common_rafters = []

        # Rafters on each side of ridge (along the long sides)
        y = ridge_y_start + spacing / 2
        rafter_num = 1

        while y < ridge_y_end - spacing / 2:
            # Left side common rafter
            self.common_rafters.append(
                Rafter(
                    start=(0, y),  # At left plate
                    end=(ridge_x, y),  # At ridge
                    rafter_type="common",
                    size=rafter_size,
                    length=common_total_length,
                    label=f"CR{rafter_num}L",
                )
            )
            # Right side common rafter
            self.common_rafters.append(
                Rafter(
                    start=(width, y),  # At right plate
                    end=(ridge_x, y),  # At ridge
                    rafter_type="common",
                    size=rafter_size,
                    length=common_total_length,
                    label=f"CR{rafter_num}R",
                )
            )
            y += spacing
            rafter_num += 1

        # Hip rafters (4 corners)
        self.hip_rafters = [
            # Front left hip
            Rafter(
                start=(0, 0),
                end=(ridge_x, ridge_y_start),
                rafter_type="hip",
                size=hip_rafter_size,
                length=hip_total_length,
                label="H1",
            ),
            # Front right hip
            Rafter(
                start=(width, 0),
                end=(ridge_x, ridge_y_start),
                rafter_type="hip",
                size=hip_rafter_size,
                length=hip_total_length,
                label="H2",
            ),
            # Back left hip
            Rafter(
                start=(0, depth),
                end=(ridge_x, ridge_y_end),
                rafter_type="hip",
                size=hip_rafter_size,
                length=hip_total_length,
                label="H3",
            ),
            # Back right hip
            Rafter(
                start=(width, depth),
                end=(ridge_x, ridge_y_end),
                rafter_type="hip",
                size=hip_rafter_size,
                length=hip_total_length,
                label="H4",
            ),
        ]

        # Jack rafters (shortened rafters that meet hip rafters)
        self._calculate_jack_rafters(common_run, common_rise, spacing, rafter_size)

        # Ceiling joists (span the short dimension)
        self._calculate_ceiling_joists()

    def _calculate_jack_rafters(
        self, common_run: float, common_rise: float, spacing: float, rafter_size: str
    ) -> None:
        """Calculate jack rafter positions and lengths."""
        width = self.config.width
        depth = self.config.depth
        ridge_y_start = width / 2
        ridge_y_end = depth - width / 2
        pitch = self.config.roof_pitch

        self.jack_rafters = []

        # Jack rafters on front hip section (y < ridge_y_start)
        # These get progressively shorter as they approach the corner

        # Front face jacks (on short end)
        y = spacing
        jack_num = 1
        while y < ridge_y_start - spacing / 2:
            # Distance from corner determines jack length
            dist_from_corner = y
            jack_run = dist_from_corner  # Run gets shorter near corner
            jack_rise = jack_run * (pitch / 12)
            jack_length = math.sqrt(jack_run ** 2 + jack_rise ** 2)

            if jack_length > 12:  # Only add if meaningful length
                # Left side jack
                self.jack_rafters.append(
                    Rafter(
                        start=(0, y),
                        end=(dist_from_corner, y),  # Meets hip at 45 degrees
                        rafter_type="jack",
                        size=rafter_size,
                        length=jack_length,
                        label=f"J{jack_num}FL",
                    )
                )
                # Right side jack
                self.jack_rafters.append(
                    Rafter(
                        start=(width, y),
                        end=(width - dist_from_corner, y),
                        rafter_type="jack",
                        size=rafter_size,
                        length=jack_length,
                        label=f"J{jack_num}FR",
                    )
                )

            y += spacing
            jack_num += 1

        # Back face jacks (on other short end)
        y = depth - spacing
        jack_num = 1
        while y > ridge_y_end + spacing / 2:
            dist_from_corner = depth - y
            jack_run = dist_from_corner
            jack_rise = jack_run * (pitch / 12)
            jack_length = math.sqrt(jack_run ** 2 + jack_rise ** 2)

            if jack_length > 12:
                # Left side jack
                self.jack_rafters.append(
                    Rafter(
                        start=(0, y),
                        end=(dist_from_corner, y),
                        rafter_type="jack",
                        size=rafter_size,
                        length=jack_length,
                        label=f"J{jack_num}BL",
                    )
                )
                # Right side jack
                self.jack_rafters.append(
                    Rafter(
                        start=(width, y),
                        end=(width - dist_from_corner, y),
                        rafter_type="jack",
                        size=rafter_size,
                        length=jack_length,
                        label=f"J{jack_num}BR",
                    )
                )

            y -= spacing
            jack_num += 1

    def _calculate_ceiling_joists(self) -> None:
        """Calculate ceiling joist layout."""
        width = self.config.width
        depth = self.config.depth
        spacing = self.config.framing.joist_spacing
        joist_size = self.config.framing.joist_size

        self.ceiling_joists = []

        # Ceiling joists span the short dimension (width)
        y = spacing / 2
        joist_num = 1

        while y < depth - spacing / 2:
            self.ceiling_joists.append(
                {
                    "start": (0, y),
                    "end": (width, y),
                    "size": joist_size,
                    "label": f"CJ{joist_num}",
                }
            )
            y += spacing
            joist_num += 1

    def generate(self, output_path: Path) -> dict:
        """
        Generate the roof framing plan DXF file.

        Returns:
            dict: BOM items for roof framing
        """
        engine = DXFEngine(title="Roof Framing Plan")

        # Draw wall plate outline (dashed - below roof)
        self._draw_plate_outline(engine)

        # Draw ridge board
        self._draw_ridge(engine)

        # Draw hip rafters
        self._draw_hip_rafters(engine)

        # Draw common rafters
        self._draw_common_rafters(engine)

        # Draw jack rafters
        self._draw_jack_rafters(engine)

        # Draw ceiling joists (dashed - different plane)
        self._draw_ceiling_joists(engine)

        # Add dimensions
        self._add_dimensions(engine)

        # Add notes
        self._add_notes(engine)

        # Add title block
        engine.add_title_block(
            title="ROOF FRAMING PLAN - TEA HOUSE",
            sheet="7 of 8",
            scale='1/4" = 1\'-0"',
        )

        # Add north arrow
        engine.add_north_arrow((self.config.width + 24, self.config.depth - 24))

        # Save
        engine.save(output_path)

        return self._get_bom()

    def _draw_plate_outline(self, engine: DXFEngine) -> None:
        """Draw the top plate outline."""
        width = self.config.width
        depth = self.config.depth

        engine.add_rectangle(0, 0, width, depth, layer="WALL_FRAMING")

    def _draw_ridge(self, engine: DXFEngine) -> None:
        """Draw the ridge board."""
        ridge_size = self.config.framing.ridge_size
        thickness, depth_dim = get_actual_dimensions(ridge_size)

        ridge_x = self.ridge["start"][0]
        ridge_y_start = self.ridge["start"][1]
        ridge_y_end = self.ridge["end"][1]

        # Draw ridge as a thick line (plan view)
        engine.add_rectangle(
            ridge_x - thickness / 2,
            ridge_y_start,
            thickness,
            ridge_y_end - ridge_y_start,
            layer="ROOF_FRAMING",
        )

        # Label
        engine.add_text(
            f"RIDGE {ridge_size}",
            (ridge_x + 6, (ridge_y_start + ridge_y_end) / 2),
            height=3.0,
            layer="TEXT",
            rotation=90,
        )

    def _draw_hip_rafters(self, engine: DXFEngine) -> None:
        """Draw hip rafters."""
        for hip in self.hip_rafters:
            engine.add_line(hip.start, hip.end, layer="ROOF_FRAMING")

            # Add label near start
            label_x = (hip.start[0] + hip.end[0]) / 2
            label_y = (hip.start[1] + hip.end[1]) / 2
            engine.add_text(
                hip.label,
                (label_x + 3, label_y + 3),
                height=2.5,
                layer="SYMBOLS",
            )

    def _draw_common_rafters(self, engine: DXFEngine) -> None:
        """Draw common rafters."""
        for rafter in self.common_rafters:
            engine.add_line(rafter.start, rafter.end, layer="ROOF_FRAMING")

    def _draw_jack_rafters(self, engine: DXFEngine) -> None:
        """Draw jack rafters."""
        for jack in self.jack_rafters:
            engine.add_line(jack.start, jack.end, layer="ROOF_FRAMING")

    def _draw_ceiling_joists(self, engine: DXFEngine) -> None:
        """Draw ceiling joists (shown dashed as they're below rafters)."""
        for joist in self.ceiling_joists:
            # Draw as dashed line
            engine.add_line(joist["start"], joist["end"], layer="WALLS_HIDDEN")

    def _add_dimensions(self, engine: DXFEngine) -> None:
        """Add dimension lines."""
        width = self.config.width
        depth = self.config.depth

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

        # Ridge length
        ridge_y_start = self.ridge["start"][1]
        ridge_y_end = self.ridge["end"][1]
        ridge_x = self.ridge["start"][0]

        engine.add_linear_dimension(
            (ridge_x + 12, ridge_y_start),
            (ridge_x + 12, ridge_y_end),
            distance=12,
            angle=90,
            text_override=f'RIDGE {(ridge_y_end - ridge_y_start) / 12:.0f}\'-0"',
        )

        # Rafter spacing
        if len(self.common_rafters) >= 2:
            spacing = self.config.framing.rafter_spacing
            engine.add_text(
                f"RAFTERS @ {spacing}\" O.C. TYP.",
                (width + 12, depth / 2),
                height=3.0,
                layer="TEXT",
            )

    def _add_notes(self, engine: DXFEngine) -> None:
        """Add construction notes."""
        notes_x = self.config.width + 36
        notes_y = self.config.depth - 12

        pitch = self.config.roof_pitch
        rafter_size = self.config.framing.rafter_size
        hip_size = self.config.framing.hip_rafter_size
        ridge_size = self.config.framing.ridge_size
        spacing = self.config.framing.rafter_spacing
        overhang = self.config.overhang

        notes = [
            "ROOF FRAMING NOTES:",
            "",
            f"1. ROOF PITCH: {pitch}:12",
            f"2. COMMON RAFTERS: {rafter_size} @ {spacing}\" O.C.",
            f"3. HIP RAFTERS: {hip_size}",
            f"4. RIDGE BOARD: {ridge_size}",
            f"5. OVERHANG: {overhang}\"",
            "6. ALL LUMBER #2 OR BETTER SPF",
            "",
            "7. RAFTER CONNECTIONS:",
            "   - SIMPSON H2.5A HURRICANE TIES AT PLATE",
            "   - TOENAIL (3) 10d TO RIDGE",
            "",
            "LEGEND:",
            "  H1-H4 = HIP RAFTERS",
            "  ----- = CEILING JOISTS (BELOW)",
        ]

        for i, note in enumerate(notes):
            engine.add_text(
                note,
                (notes_x, notes_y - i * 5),
                height=2.5,
                layer="TEXT",
            )

    def _get_bom(self) -> dict:
        """Return bill of materials for roof framing."""
        rafter_size = self.config.framing.rafter_size
        hip_size = self.config.framing.hip_rafter_size
        ridge_size = self.config.framing.ridge_size
        joist_size = self.config.framing.joist_size

        # Count rafters
        common_count = len(self.common_rafters)
        hip_count = len(self.hip_rafters)
        jack_count = len(self.jack_rafters)
        ceiling_joist_count = len(self.ceiling_joists)

        # Calculate lengths
        common_length = self.common_rafters[0].length if self.common_rafters else 0
        common_length_ft = math.ceil(common_length / 12)

        hip_length = self.hip_rafters[0].length if self.hip_rafters else 0
        hip_length_ft = math.ceil(hip_length / 12)

        ridge_length = self.ridge.get("length", 0)
        ridge_length_ft = math.ceil(ridge_length / 12)

        ceiling_joist_length_ft = math.ceil(self.config.width / 12)

        return {
            "category": "ROOF FRAMING",
            "items": [
                {
                    "qty": common_count,
                    "description": f"{rafter_size} common rafter",
                    "length": f"{common_length_ft}'",
                },
                {
                    "qty": hip_count,
                    "description": f"{hip_size} hip rafter",
                    "length": f"{hip_length_ft}'",
                },
                {
                    "qty": jack_count,
                    "description": f"{rafter_size} jack rafter",
                    "length": "varies",
                },
                {
                    "qty": 1,
                    "description": f"{ridge_size} ridge board",
                    "length": f"{ridge_length_ft}'",
                },
                {
                    "qty": ceiling_joist_count,
                    "description": f"{joist_size} ceiling joist",
                    "length": f"{ceiling_joist_length_ft}'",
                },
                {
                    "qty": common_count + jack_count,
                    "description": "Simpson H2.5A hurricane tie",
                    "length": "",
                },
                {
                    "qty": 1,
                    "description": "16d common nails",
                    "length": "10 lb box",
                },
            ],
        }
