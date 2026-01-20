"""
Wall Framing Plan Generator

Generates DXF drawings for wall framing with openings for doors and windows.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from pathlib import Path
import math

from ..config import TeaHouseConfig, get_actual_dimensions
from ..drawing import DXFEngine


@dataclass
class Stud:
    """Represents a wall stud."""

    x: float  # X position of stud centerline
    height: float  # Stud height
    size: str
    stud_type: str = "common"  # common, king, trimmer, cripple


@dataclass
class Opening:
    """Represents a door or window opening."""

    center_x: float
    width: float
    height: float
    sill_height: float  # 0 for doors
    opening_type: str  # "door", "window", "circular_window"
    wall: str  # Which wall this opening is on


@dataclass
class WallFraming:
    """Framing for a single wall."""

    wall_name: str  # "north", "south", "east", "west"
    length: float
    height: float
    studs: List[Stud] = field(default_factory=list)
    openings: List[Opening] = field(default_factory=list)
    headers: List[dict] = field(default_factory=list)
    sills: List[dict] = field(default_factory=list)
    cripples: List[Stud] = field(default_factory=list)


@dataclass
class WallFramingPlan:
    """Generator for wall framing plan drawings."""

    config: TeaHouseConfig
    walls: List[WallFraming] = field(default_factory=list)

    def __post_init__(self):
        """Calculate wall framing based on configuration."""
        self._calculate_all_walls()

    def _calculate_all_walls(self) -> None:
        """Calculate framing for all four walls."""
        width = self.config.width  # 10' (short sides - east/west)
        depth = self.config.depth  # 12' (long sides - north/south)
        height = self.config.wall_height

        # Create wall objects
        self.walls = [
            WallFraming("north", depth, height),
            WallFraming("south", depth, height),
            WallFraming("east", width, height),
            WallFraming("west", width, height),
        ]

        # Add openings based on configuration
        self._add_openings()

        # Calculate studs for each wall
        for wall in self.walls:
            self._calculate_wall_studs(wall)

    def _add_openings(self) -> None:
        """Add configured openings to appropriate walls."""
        # Entry door (south wall)
        if self.config.entry_door.enabled:
            door_wall = self._get_wall(self.config.entry_door.wall)
            if door_wall:
                door_wall.openings.append(
                    Opening(
                        center_x=self.config.entry_door.center_x,
                        width=self.config.entry_door.width,
                        height=self.config.entry_door.height,
                        sill_height=0,
                        opening_type="door",
                        wall=self.config.entry_door.wall,
                    )
                )

        # Circular window (east wall)
        if self.config.circular_window.enabled:
            window_wall = self._get_wall(self.config.circular_window.wall)
            if window_wall:
                diameter = self.config.circular_window.diameter
                window_wall.openings.append(
                    Opening(
                        center_x=self.config.circular_window.center_x,
                        width=diameter + 6,  # Rough opening slightly larger
                        height=diameter + 6,
                        sill_height=self.config.circular_window.center_height - diameter / 2 - 3,
                        opening_type="circular_window",
                        wall=self.config.circular_window.wall,
                    )
                )

        # Rectangular window (east wall, above circular)
        if self.config.rectangular_window.enabled:
            window_wall = self._get_wall(self.config.rectangular_window.wall)
            if window_wall:
                window_wall.openings.append(
                    Opening(
                        center_x=self.config.rectangular_window.center_x,
                        width=self.config.rectangular_window.width + 3,  # Rough opening
                        height=self.config.rectangular_window.height + 3,
                        sill_height=self.config.rectangular_window.sill_height,
                        opening_type="window",
                        wall=self.config.rectangular_window.wall,
                    )
                )

    def _get_wall(self, wall_name: str) -> Optional[WallFraming]:
        """Get wall by name."""
        for wall in self.walls:
            if wall.wall_name == wall_name:
                return wall
        return None

    def _calculate_wall_studs(self, wall: WallFraming) -> None:
        """Calculate stud layout for a wall including openings."""
        spacing = self.config.framing.stud_spacing
        stud_size = self.config.framing.stud_size
        stud_thickness, stud_width = get_actual_dimensions(stud_size)

        # Plate thickness (same as stud thickness)
        plate_thickness = stud_thickness

        # Actual stud height (wall height minus 3 plates: 1 bottom, 2 top)
        stud_height = wall.height - 3 * plate_thickness

        wall.studs = []
        wall.headers = []
        wall.sills = []
        wall.cripples = []

        # Generate regular stud positions
        x = stud_thickness / 2  # First stud at wall start
        stud_positions = []

        while x < wall.length - stud_thickness / 2:
            stud_positions.append(x)
            x += spacing

        # Add end stud if not already there
        end_pos = wall.length - stud_thickness / 2
        if not stud_positions or stud_positions[-1] < end_pos - 1:
            stud_positions.append(end_pos)

        # Process each opening
        for opening in wall.openings:
            left_edge = opening.center_x - opening.width / 2
            right_edge = opening.center_x + opening.width / 2

            # Add king studs (full height, on each side of opening)
            king_left = left_edge - stud_thickness / 2
            king_right = right_edge + stud_thickness / 2

            wall.studs.append(
                Stud(king_left, stud_height, stud_size, "king")
            )
            wall.studs.append(
                Stud(king_right, stud_height, stud_size, "king")
            )

            # Add trimmer studs (from bottom plate to bottom of header)
            trimmer_left = king_left + stud_thickness
            trimmer_right = king_right - stud_thickness
            header_height = opening.sill_height + opening.height

            # Trimmer height
            trimmer_height = header_height - plate_thickness

            wall.studs.append(
                Stud(trimmer_left, trimmer_height, stud_size, "trimmer")
            )
            wall.studs.append(
                Stud(trimmer_right, trimmer_height, stud_size, "trimmer")
            )

            # Add header
            header_size = self.config.framing.header_size
            _, header_depth = get_actual_dimensions(header_size)
            wall.headers.append(
                {
                    "x": trimmer_left - stud_thickness / 2,
                    "y": header_height,
                    "width": right_edge - left_edge + stud_thickness,
                    "height": header_depth,
                    "size": header_size,
                }
            )

            # Add cripple studs above header (if header doesn't reach top plate)
            cripple_bottom = header_height + header_depth
            cripple_height = wall.height - plate_thickness - cripple_bottom - 2 * plate_thickness

            if cripple_height > 6:  # Only add if there's meaningful space
                # Add cripples at regular spacing within opening width
                cripple_x = left_edge + spacing / 2
                while cripple_x < right_edge - spacing / 2:
                    wall.cripples.append(
                        Stud(cripple_x, cripple_height, stud_size, "cripple_top")
                    )
                    cripple_x += spacing

            # For windows (not doors), add sill and cripples below
            if opening.sill_height > 0:
                # Sill
                wall.sills.append(
                    {
                        "x": trimmer_left - stud_thickness / 2,
                        "y": opening.sill_height,
                        "width": right_edge - left_edge + stud_thickness,
                        "height": stud_thickness,
                        "size": stud_size,
                    }
                )

                # Cripple studs below sill
                cripple_height_below = opening.sill_height - plate_thickness - stud_thickness
                if cripple_height_below > 6:
                    cripple_x = left_edge + spacing / 2
                    while cripple_x < right_edge - spacing / 2:
                        wall.cripples.append(
                            Stud(cripple_x, cripple_height_below, stud_size, "cripple_bottom")
                        )
                        cripple_x += spacing

            # Remove regular studs that fall within opening
            stud_positions = [
                p for p in stud_positions
                if p < left_edge - stud_thickness or p > right_edge + stud_thickness
            ]

        # Add remaining common studs
        for pos in stud_positions:
            # Check if this position is too close to any king stud
            too_close = False
            for stud in wall.studs:
                if stud.stud_type == "king" and abs(stud.x - pos) < spacing / 2:
                    too_close = True
                    break

            if not too_close:
                wall.studs.append(
                    Stud(pos, stud_height, stud_size, "common")
                )

    def generate(self, output_dir: Path) -> dict:
        """
        Generate wall framing DXF files for all walls.

        Args:
            output_dir: Directory to save DXF files

        Returns:
            dict: Combined BOM items for all walls
        """
        all_bom = {"category": "WALL FRAMING", "items": []}

        for i, wall in enumerate(self.walls):
            output_path = output_dir / f"wall_framing_{wall.wall_name}.dxf"
            bom = self._generate_wall_drawing(wall, output_path, sheet_num=3 + i)
            all_bom["items"].extend(bom["items"])

        # Consolidate BOM items
        return self._consolidate_bom(all_bom)

    def _generate_wall_drawing(
        self, wall: WallFraming, output_path: Path, sheet_num: int
    ) -> dict:
        """Generate a single wall framing drawing."""
        engine = DXFEngine(title=f"{wall.wall_name.upper()} Wall Framing")

        stud_size = self.config.framing.stud_size
        stud_thickness, stud_width = get_actual_dimensions(stud_size)
        plate_thickness = stud_thickness

        # Draw bottom plate
        engine.add_rectangle(0, 0, wall.length, plate_thickness, layer="WALL_FRAMING")

        # Draw top plates (double)
        top_plate_y = wall.height - 2 * plate_thickness
        engine.add_rectangle(0, top_plate_y, wall.length, plate_thickness, layer="WALL_FRAMING")
        engine.add_rectangle(
            0, top_plate_y + plate_thickness, wall.length, plate_thickness, layer="WALL_FRAMING"
        )

        # Draw studs
        for stud in wall.studs:
            x = stud.x - stud_thickness / 2
            y = plate_thickness  # Start above bottom plate

            # Different colors/patterns for different stud types
            layer = "WALL_FRAMING"

            engine.add_rectangle(x, y, stud_thickness, stud.height, layer=layer)

            # Mark king and trimmer studs
            if stud.stud_type == "king":
                # Add "K" label
                engine.add_text(
                    "K", (stud.x, y + stud.height / 2), height=2.5, layer="SYMBOLS", halign="CENTER"
                )
            elif stud.stud_type == "trimmer":
                engine.add_text(
                    "T", (stud.x, y + stud.height / 2), height=2.5, layer="SYMBOLS", halign="CENTER"
                )

        # Draw cripple studs
        for cripple in wall.cripples:
            x = cripple.x - stud_thickness / 2
            if cripple.stud_type == "cripple_bottom":
                y = plate_thickness
            else:  # cripple_top
                # Find the header above this cripple
                y = wall.height - 2 * plate_thickness - cripple.height

            engine.add_rectangle(x, y, stud_thickness, cripple.height, layer="WALL_FRAMING")

        # Draw headers
        for header in wall.headers:
            engine.add_rectangle(
                header["x"], header["y"], header["width"], header["height"], layer="WALL_FRAMING"
            )
            # Add hatch pattern to indicate header
            # engine.add_hatch(...)  # Could add diagonal lines

        # Draw sills
        for sill in wall.sills:
            engine.add_rectangle(
                sill["x"], sill["y"], sill["width"], sill["height"], layer="WALL_FRAMING"
            )

        # Draw opening outlines (dashed)
        for opening in wall.openings:
            left = opening.center_x - opening.width / 2
            right = opening.center_x + opening.width / 2
            bottom = opening.sill_height + plate_thickness if opening.sill_height > 0 else plate_thickness
            top = opening.sill_height + opening.height

            if opening.opening_type == "circular_window":
                # Draw circular opening
                center_y = opening.sill_height + opening.height / 2 + plate_thickness
                radius = (opening.width - 6) / 2  # Actual window size
                engine.add_circle(
                    (opening.center_x, center_y), radius, layer="WINDOWS"
                )
            else:
                # Rectangular opening
                engine.add_rectangle(
                    left, bottom, opening.width, opening.height, layer="DOORS" if opening.opening_type == "door" else "WINDOWS"
                )

        # Add dimensions
        self._add_wall_dimensions(engine, wall)

        # Add notes
        self._add_wall_notes(engine, wall)

        # Add title block
        engine.add_title_block(
            title=f"{wall.wall_name.upper()} WALL FRAMING - TEA HOUSE",
            sheet=f"{sheet_num} of 8",
            scale='1/2" = 1\'-0"',
            position=(0, -30),
        )

        # Save
        engine.save(output_path)

        return self._get_wall_bom(wall)

    def _add_wall_dimensions(self, engine: DXFEngine, wall: WallFraming) -> None:
        """Add dimensions to wall drawing."""
        # Overall dimensions
        engine.add_linear_dimension(
            (0, 0),
            (wall.length, 0),
            distance=-12,
            angle=0,
            text_override=f'{wall.length / 12:.0f}\'-0"',
        )

        engine.add_linear_dimension(
            (0, 0),
            (0, wall.height),
            distance=-12,
            angle=90,
            text_override=f'{wall.height / 12:.0f}\'-0"',
        )

        # Opening dimensions
        for opening in wall.openings:
            # Width
            left = opening.center_x - opening.width / 2
            right = opening.center_x + opening.width / 2
            bottom = opening.sill_height if opening.sill_height > 0 else 0

            engine.add_linear_dimension(
                (left, bottom + opening.height + 6),
                (right, bottom + opening.height + 6),
                distance=6,
                angle=0,
            )

            # Height
            engine.add_linear_dimension(
                (right + 6, bottom),
                (right + 6, bottom + opening.height),
                distance=6,
                angle=90,
            )

    def _add_wall_notes(self, engine: DXFEngine, wall: WallFraming) -> None:
        """Add construction notes."""
        notes_x = wall.length + 24
        notes_y = wall.height - 6

        stud_size = self.config.framing.stud_size
        header_size = self.config.framing.header_size
        spacing = self.config.framing.stud_spacing

        notes = [
            f"{wall.wall_name.upper()} WALL FRAMING NOTES:",
            "",
            f"STUDS: {stud_size} SPF @ {spacing}\" O.C.",
            f"PLATES: {stud_size} SPF (DBL TOP PLATE)",
            f"HEADERS: {header_size} (BUILT-UP)",
            "",
            "LEGEND:",
            "  K = KING STUD",
            "  T = TRIMMER STUD",
        ]

        for i, note in enumerate(notes):
            engine.add_text(
                note,
                (notes_x, notes_y - i * 5),
                height=2.5,
                layer="TEXT",
            )

    def _get_wall_bom(self, wall: WallFraming) -> dict:
        """Get BOM for a single wall."""
        stud_size = self.config.framing.stud_size
        header_size = self.config.framing.header_size

        # Count studs by type
        common_count = sum(1 for s in wall.studs if s.stud_type == "common")
        king_count = sum(1 for s in wall.studs if s.stud_type == "king")
        trimmer_count = sum(1 for s in wall.studs if s.stud_type == "trimmer")
        cripple_count = len(wall.cripples)

        # Calculate plate lengths
        plate_length_ft = math.ceil(wall.length / 12)

        items = [
            {"qty": common_count, "description": f"{stud_size} stud (common)", "length": "8'"},
            {"qty": king_count, "description": f"{stud_size} king stud", "length": "8'"},
            {"qty": trimmer_count, "description": f"{stud_size} trimmer stud", "length": "varies"},
        ]

        if cripple_count > 0:
            items.append(
                {"qty": cripple_count, "description": f"{stud_size} cripple stud", "length": "varies"}
            )

        # Plates (3 per wall - 1 bottom, 2 top)
        items.append(
            {"qty": 3, "description": f"{stud_size} plate ({wall.wall_name})", "length": f"{plate_length_ft}'"}
        )

        # Headers
        for header in wall.headers:
            header_length = math.ceil(header["width"] / 12)
            items.append(
                {"qty": 2, "description": f"{header_size} header", "length": f"{header_length}'"}
            )

        return {"category": f"WALL FRAMING - {wall.wall_name.upper()}", "items": items}

    def _consolidate_bom(self, bom: dict) -> dict:
        """Consolidate duplicate BOM items."""
        consolidated = {}

        for item in bom["items"]:
            key = (item["description"], item["length"])
            if key in consolidated:
                consolidated[key]["qty"] += item["qty"]
            else:
                consolidated[key] = item.copy()

        return {
            "category": "WALL FRAMING (ALL WALLS)",
            "items": list(consolidated.values()),
        }
