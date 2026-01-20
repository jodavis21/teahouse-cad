"""
Elevation View Generator

Generates DXF drawings for exterior elevation views (North, South, East, West).
"""

from dataclasses import dataclass
from typing import List, Tuple
from pathlib import Path
import math

from ..config import TeaHouseConfig, get_actual_dimensions
from ..drawing import DXFEngine


@dataclass
class ElevationView:
    """Generator for elevation view drawings."""

    config: TeaHouseConfig

    def generate(self, output_dir: Path) -> None:
        """Generate all four elevation views."""
        self._generate_south_elevation(output_dir / "elevation_south.dxf")
        self._generate_north_elevation(output_dir / "elevation_north.dxf")
        self._generate_east_elevation(output_dir / "elevation_east.dxf")
        self._generate_west_elevation(output_dir / "elevation_west.dxf")

    def _generate_south_elevation(self, output_path: Path) -> None:
        """Generate south elevation (entry side with door)."""
        engine = DXFEngine(title="South Elevation")

        width = self.config.depth  # Looking at south, we see the 12' dimension
        height = self.config.wall_height
        pitch = self.config.roof_pitch
        overhang = self.config.overhang

        # Ground line
        self._draw_ground_line(engine, -overhang, width + overhang)

        # Foundation (shown below grade line)
        self._draw_foundation_line(engine, 0, width, -6)

        # Wall outline
        engine.add_rectangle(0, 0, width, height, layer="WALLS")

        # Roof profile (hip end - triangular)
        roof_rise = (self.config.width / 2) * (pitch / 12)
        peak_x = width / 2

        # Left roof slope
        engine.add_line((0 - overhang, height), (peak_x, height + roof_rise), layer="WALLS")
        # Right roof slope
        engine.add_line((width + overhang, height), (peak_x, height + roof_rise), layer="WALLS")
        # Eave lines (overhang)
        engine.add_line((0 - overhang, height), (0, height), layer="WALLS")
        engine.add_line((width + overhang, height), (width, height), layer="WALLS")

        # Entry door (double shoji)
        if self.config.entry_door.enabled and self.config.entry_door.wall == "south":
            door_width = self.config.entry_door.width
            door_height = self.config.entry_door.height
            door_center = self.config.entry_door.center_x
            door_left = door_center - door_width / 2

            # Door opening
            engine.add_rectangle(door_left, 0, door_width, door_height, layer="DOORS")

            # Shoji grid pattern (simplified)
            self._draw_shoji_pattern(engine, door_left, 0, door_width, door_height)

        # Decorative timber posts at corners
        self._draw_corner_posts(engine, 0, width, height)

        # Add dimensions
        self._add_elevation_dimensions(engine, width, height, roof_rise, "south")

        # Title block
        engine.add_title_block(
            title="SOUTH ELEVATION - TEA HOUSE",
            sheet="S1",
            scale='1/4" = 1\'-0"',
            position=(0, -36),
        )

        engine.save(output_path)

    def _generate_north_elevation(self, output_path: Path) -> None:
        """Generate north elevation (back side)."""
        engine = DXFEngine(title="North Elevation")

        width = self.config.depth  # 12' side
        height = self.config.wall_height
        pitch = self.config.roof_pitch
        overhang = self.config.overhang

        # Ground line
        self._draw_ground_line(engine, -overhang, width + overhang)

        # Foundation
        self._draw_foundation_line(engine, 0, width, -6)

        # Wall outline
        engine.add_rectangle(0, 0, width, height, layer="WALLS")

        # Roof profile (hip end - triangular)
        roof_rise = (self.config.width / 2) * (pitch / 12)
        peak_x = width / 2

        engine.add_line((0 - overhang, height), (peak_x, height + roof_rise), layer="WALLS")
        engine.add_line((width + overhang, height), (peak_x, height + roof_rise), layer="WALLS")
        engine.add_line((0 - overhang, height), (0, height), layer="WALLS")
        engine.add_line((width + overhang, height), (width, height), layer="WALLS")

        # Electrical conduit entry point (if enabled)
        if self.config.electrical_conduit.enabled and self.config.electrical_conduit.entry_wall == "north":
            conduit_y = self.config.electrical_conduit.entry_height
            conduit_x = width / 2
            engine.add_circle((conduit_x, conduit_y), 2, layer="ELECTRICAL")
            engine.add_text("CONDUIT ENTRY", (conduit_x + 6, conduit_y), height=2.5, layer="TEXT")

        # Decorative posts
        self._draw_corner_posts(engine, 0, width, height)

        # Dimensions
        self._add_elevation_dimensions(engine, width, height, roof_rise, "north")

        # Title block
        engine.add_title_block(
            title="NORTH ELEVATION - TEA HOUSE",
            sheet="S2",
            scale='1/4" = 1\'-0"',
            position=(0, -36),
        )

        engine.save(output_path)

    def _generate_east_elevation(self, output_path: Path) -> None:
        """Generate east elevation (side with circular window)."""
        engine = DXFEngine(title="East Elevation")

        width = self.config.width  # 10' side
        depth = self.config.depth  # Need for roof calculation
        height = self.config.wall_height
        pitch = self.config.roof_pitch
        overhang = self.config.overhang

        # Ground line
        self._draw_ground_line(engine, -overhang, width + overhang)

        # Foundation
        self._draw_foundation_line(engine, 0, width, -6)

        # Wall outline
        engine.add_rectangle(0, 0, width, height, layer="WALLS")

        # Roof profile (long side - trapezoidal hip)
        # The ridge runs parallel to this view
        roof_rise = (width / 2) * (pitch / 12)
        hip_setback = width / 2  # Hip starts this far in from each end

        # Eave line
        engine.add_line((-overhang, height), (width + overhang, height), layer="WALLS")

        # Left hip slope
        engine.add_line((-overhang, height), (hip_setback, height + roof_rise), layer="WALLS")
        # Ridge line
        engine.add_line(
            (hip_setback, height + roof_rise),
            (width - hip_setback, height + roof_rise),
            layer="WALLS",
        )
        # Right hip slope
        engine.add_line((width + overhang, height), (width - hip_setback, height + roof_rise), layer="WALLS")

        # Circular window (maru-mado)
        if self.config.circular_window.enabled and self.config.circular_window.wall == "east":
            cw = self.config.circular_window
            center_x = cw.center_x
            center_y = cw.center_height
            radius = cw.diameter / 2

            # Window circle
            engine.add_circle((center_x, center_y), radius, layer="WINDOWS")

            # Kumiko grid pattern (simplified radial)
            self._draw_circular_window_detail(engine, center_x, center_y, radius)

        # Rectangular window above
        if self.config.rectangular_window.enabled and self.config.rectangular_window.wall == "east":
            rw = self.config.rectangular_window
            win_left = rw.center_x - rw.width / 2
            win_bottom = rw.sill_height

            engine.add_rectangle(win_left, win_bottom, rw.width, rw.height, layer="WINDOWS")

            # Shoji grid
            self._draw_window_grid(engine, win_left, win_bottom, rw.width, rw.height)

        # Decorative posts
        self._draw_corner_posts(engine, 0, width, height)

        # Dimensions
        self._add_elevation_dimensions(engine, width, height, roof_rise, "east")

        # Title block
        engine.add_title_block(
            title="EAST ELEVATION - TEA HOUSE",
            sheet="S3",
            scale='1/4" = 1\'-0"',
            position=(0, -36),
        )

        engine.save(output_path)

    def _generate_west_elevation(self, output_path: Path) -> None:
        """Generate west elevation (opposite side from circular window)."""
        engine = DXFEngine(title="West Elevation")

        width = self.config.width  # 10' side
        height = self.config.wall_height
        pitch = self.config.roof_pitch
        overhang = self.config.overhang

        # Ground line
        self._draw_ground_line(engine, -overhang, width + overhang)

        # Foundation
        self._draw_foundation_line(engine, 0, width, -6)

        # Wall outline
        engine.add_rectangle(0, 0, width, height, layer="WALLS")

        # Roof profile (same as east)
        roof_rise = (width / 2) * (pitch / 12)
        hip_setback = width / 2

        engine.add_line((-overhang, height), (width + overhang, height), layer="WALLS")
        engine.add_line((-overhang, height), (hip_setback, height + roof_rise), layer="WALLS")
        engine.add_line(
            (hip_setback, height + roof_rise),
            (width - hip_setback, height + roof_rise),
            layer="WALLS",
        )
        engine.add_line((width + overhang, height), (width - hip_setback, height + roof_rise), layer="WALLS")

        # Decorative posts
        self._draw_corner_posts(engine, 0, width, height)

        # Dimensions
        self._add_elevation_dimensions(engine, width, height, roof_rise, "west")

        # Title block
        engine.add_title_block(
            title="WEST ELEVATION - TEA HOUSE",
            sheet="S4",
            scale='1/4" = 1\'-0"',
            position=(0, -36),
        )

        engine.save(output_path)

    def _draw_ground_line(self, engine: DXFEngine, x_start: float, x_end: float) -> None:
        """Draw the grade/ground line."""
        engine.add_line((x_start, 0), (x_end, 0), layer="FOUNDATION")

        # Ground hatching below
        hatch_y = -3
        x = x_start
        while x < x_end:
            engine.add_line((x, 0), (x - 3, hatch_y), layer="FOUNDATION")
            x += 6

    def _draw_foundation_line(
        self, engine: DXFEngine, x_start: float, x_end: float, y: float
    ) -> None:
        """Draw foundation line below grade."""
        engine.add_line((x_start, y), (x_end, y), layer="FOUNDATION")
        engine.add_line((x_start, 0), (x_start, y), layer="FOUNDATION")
        engine.add_line((x_end, 0), (x_end, y), layer="FOUNDATION")

    def _draw_corner_posts(
        self, engine: DXFEngine, x_left: float, x_right: float, height: float
    ) -> None:
        """Draw decorative corner posts (4x4 or 6x6 appearance)."""
        post_width = 5.5  # 6x6 actual

        # Left post
        engine.add_rectangle(x_left, 0, post_width, height, layer="WALLS")

        # Right post
        engine.add_rectangle(x_right - post_width, 0, post_width, height, layer="WALLS")

    def _draw_shoji_pattern(
        self,
        engine: DXFEngine,
        x: float,
        y: float,
        width: float,
        height: float,
    ) -> None:
        """Draw simplified shoji screen grid pattern."""
        # Horizontal divisions
        num_h = 8
        for i in range(1, num_h):
            y_pos = y + (height / num_h) * i
            engine.add_line((x, y_pos), (x + width, y_pos), layer="DOORS")

        # Vertical divisions (door split)
        mid_x = x + width / 2
        engine.add_line((mid_x, y), (mid_x, y + height), layer="DOORS")

        # Additional verticals
        num_v = 4
        for i in range(1, num_v):
            x_pos = x + (width / num_v) * i
            if abs(x_pos - mid_x) > 3:  # Skip if too close to center
                engine.add_line((x_pos, y), (x_pos, y + height), layer="DOORS")

    def _draw_circular_window_detail(
        self, engine: DXFEngine, cx: float, cy: float, radius: float
    ) -> None:
        """Draw the kumiko pattern for circular window."""
        # Draw crossed muntin bars
        engine.add_line((cx - radius, cy), (cx + radius, cy), layer="WINDOWS")
        engine.add_line((cx, cy - radius), (cx, cy + radius), layer="WINDOWS")

        # Inner circle
        engine.add_circle((cx, cy), radius * 0.6, layer="WINDOWS")

    def _draw_window_grid(
        self,
        engine: DXFEngine,
        x: float,
        y: float,
        width: float,
        height: float,
    ) -> None:
        """Draw window muntin grid."""
        # 3 vertical divisions
        for i in range(1, 3):
            x_pos = x + (width / 3) * i
            engine.add_line((x_pos, y), (x_pos, y + height), layer="WINDOWS")

        # 2 horizontal divisions
        for i in range(1, 2):
            y_pos = y + (height / 2) * i
            engine.add_line((x, y_pos), (x + width, y_pos), layer="WINDOWS")

    def _add_elevation_dimensions(
        self,
        engine: DXFEngine,
        width: float,
        height: float,
        roof_rise: float,
        elevation: str,
    ) -> None:
        """Add dimension lines to elevation."""
        # Overall width
        engine.add_linear_dimension(
            (0, -12),
            (width, -12),
            distance=-12,
            angle=0,
            text_override=f'{width / 12:.0f}\'-0"',
        )

        # Wall height
        engine.add_linear_dimension(
            (width + 6, 0),
            (width + 6, height),
            distance=12,
            angle=90,
            text_override=f'{height / 12:.0f}\'-0"',
        )

        # Total height to peak
        total_height = height + roof_rise
        engine.add_linear_dimension(
            (width + 18, 0),
            (width + 18, total_height),
            distance=12,
            angle=90,
            text_override=f'{total_height / 12:.1f}\'',
        )

        # Roof pitch notation
        engine.add_text(
            f"{self.config.roof_pitch}:12 PITCH",
            (width / 2, height + roof_rise / 2 + 6),
            height=3.0,
            layer="TEXT",
        )
