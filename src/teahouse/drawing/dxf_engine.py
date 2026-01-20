"""
DXF Drawing Engine - Core wrapper around ezdxf for construction drawings.
"""

import math
from pathlib import Path
from typing import Optional, Sequence

import ezdxf
from ezdxf import units
from ezdxf.document import Drawing
from ezdxf.layouts import Modelspace
from ezdxf.math import Vec2

from .layers import LAYERS, LayerConfig


class DXFEngine:
    """
    Wrapper around ezdxf for generating construction drawings.

    All coordinates are in inches (1 unit = 1 inch).
    """

    def __init__(self, title: str = "Tea House Drawing"):
        """Initialize a new DXF drawing."""
        self.doc: Drawing = ezdxf.new("R2018")
        self.doc.units = units.IN  # Set units to inches
        self.msp: Modelspace = self.doc.modelspace()
        self.title = title

        # Set up layers
        self._setup_layers()

        # Set up dimension style
        self._setup_dimension_style()

        # Set up text styles
        self._setup_text_styles()

    def _setup_layers(self) -> None:
        """Create all standard layers."""
        for key, layer_config in LAYERS.items():
            try:
                self.doc.layers.add(
                    name=layer_config.name,
                    color=layer_config.color,
                    linetype=layer_config.linetype,
                    lineweight=layer_config.lineweight,
                )
            except ezdxf.DXFTableEntryError:
                # Layer already exists
                pass

        # Ensure linetypes exist
        self._setup_linetypes()

    def _setup_linetypes(self) -> None:
        """Set up standard linetypes."""
        linetypes = self.doc.linetypes

        # Hidden linetype
        if "HIDDEN" not in linetypes:
            linetypes.add(
                "HIDDEN",
                pattern=[0.25, -0.125],
                description="Hidden line __ __ __",
            )

        # Center linetype
        if "CENTER" not in linetypes:
            linetypes.add(
                "CENTER",
                pattern=[1.25, -0.25, 0.25, -0.25],
                description="Center line ____ _ ____ _",
            )

        # Dashed linetype
        if "DASHED" not in linetypes:
            linetypes.add(
                "DASHED",
                pattern=[0.5, -0.25],
                description="Dashed line _ _ _ _",
            )

    def _setup_dimension_style(self) -> None:
        """Set up dimension style for construction drawings."""
        dimstyle = self.doc.dimstyles.new("CONSTRUCTION")

        # Text settings
        dimstyle.dxf.dimtxt = 3.0  # Text height
        dimstyle.dxf.dimtxsty = "STANDARD"  # Text style

        # Arrow settings
        dimstyle.dxf.dimasz = 3.0  # Arrow size
        dimstyle.dxf.dimtsz = 0  # Use arrows, not ticks

        # Line settings
        dimstyle.dxf.dimexo = 1.0  # Extension line offset
        dimstyle.dxf.dimexe = 2.0  # Extension line extension
        dimstyle.dxf.dimdli = 6.0  # Dimension line increment for baseline

        # Units
        dimstyle.dxf.dimlunit = 2  # Decimal
        dimstyle.dxf.dimlfac = 1.0  # Linear scale factor
        dimstyle.dxf.dimrnd = 0.0625  # Round to 1/16"
        dimstyle.dxf.dimdec = 2  # Decimal places

        # Fit
        dimstyle.dxf.dimtoh = 0  # Text outside horizontal
        dimstyle.dxf.dimtih = 0  # Text inside horizontal
        dimstyle.dxf.dimtad = 1  # Text above dimension line

    def _setup_text_styles(self) -> None:
        """Set up text styles."""
        # Standard style already exists, just verify
        pass

    def get_layer_name(self, layer_key: str) -> str:
        """Get the DXF layer name from a layer key."""
        layer_config = LAYERS.get(layer_key)
        if layer_config:
            return layer_config.name
        return "0"  # Default layer

    def add_line(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        layer: str = "WALLS",
    ) -> None:
        """Add a line to the drawing."""
        self.msp.add_line(start, end, dxfattribs={"layer": self.get_layer_name(layer)})

    def add_polyline(
        self,
        points: Sequence[tuple[float, float]],
        layer: str = "WALLS",
        close: bool = False,
    ) -> None:
        """Add a polyline (multiple connected lines) to the drawing."""
        self.msp.add_lwpolyline(
            points,
            close=close,
            dxfattribs={"layer": self.get_layer_name(layer)},
        )

    def add_rectangle(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        layer: str = "WALLS",
    ) -> None:
        """Add a rectangle to the drawing."""
        points = [
            (x, y),
            (x + width, y),
            (x + width, y + height),
            (x, y + height),
        ]
        self.add_polyline(points, layer=layer, close=True)

    def add_circle(
        self,
        center: tuple[float, float],
        radius: float,
        layer: str = "WALLS",
    ) -> None:
        """Add a circle to the drawing."""
        self.msp.add_circle(center, radius, dxfattribs={"layer": self.get_layer_name(layer)})

    def add_arc(
        self,
        center: tuple[float, float],
        radius: float,
        start_angle: float,
        end_angle: float,
        layer: str = "WALLS",
    ) -> None:
        """Add an arc to the drawing (angles in degrees)."""
        self.msp.add_arc(
            center,
            radius,
            start_angle,
            end_angle,
            dxfattribs={"layer": self.get_layer_name(layer)},
        )

    def add_text(
        self,
        text: str,
        position: tuple[float, float],
        height: float = 4.0,
        layer: str = "TEXT",
        rotation: float = 0,
        halign: str = "LEFT",
        valign: str = "BOTTOM",
    ) -> None:
        """Add text to the drawing."""
        # Map alignment strings to ezdxf constants
        h_align_map = {"LEFT": 0, "CENTER": 1, "RIGHT": 2}
        v_align_map = {"BOTTOM": 0, "MIDDLE": 1, "TOP": 2}

        h = h_align_map.get(halign.upper(), 0)
        v = v_align_map.get(valign.upper(), 0)

        # For centered text, we need to use MIDDLE alignment
        if h == 1 or v != 0:  # CENTER horizontally or any non-BOTTOM vertical
            self.msp.add_text(
                text,
                height=height,
                rotation=rotation,
                dxfattribs={
                    "layer": self.get_layer_name(layer),
                    "halign": h,
                    "valign": v,
                },
            ).set_placement(position, align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER if (h == 1 and v == 1) else None)
        else:
            self.msp.add_text(
                text,
                height=height,
                rotation=rotation,
                dxfattribs={
                    "layer": self.get_layer_name(layer),
                    "insert": position,
                },
            )

    def add_mtext(
        self,
        text: str,
        position: tuple[float, float],
        height: float = 4.0,
        width: float = 100.0,
        layer: str = "TEXT",
    ) -> None:
        """Add multi-line text to the drawing."""
        self.msp.add_mtext(
            text,
            dxfattribs={
                "layer": self.get_layer_name(layer),
                "char_height": height,
                "width": width,
                "insert": position,
            },
        )

    def add_linear_dimension(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        distance: float = 12.0,
        layer: str = "DIMENSIONS",
        angle: float = 0,
        text_override: Optional[str] = None,
    ) -> None:
        """
        Add a linear dimension.

        Args:
            start: Start point of dimensioned feature
            end: End point of dimensioned feature
            distance: Distance from feature to dimension line
            layer: Layer for dimension
            angle: Rotation angle for dimension line (0=horizontal, 90=vertical)
            text_override: Optional text to override measured value
        """
        # Calculate dimension line location
        if angle == 0:  # Horizontal dimension
            dim_y = max(start[1], end[1]) + distance
            dim_location = ((start[0] + end[0]) / 2, dim_y)
        elif angle == 90:  # Vertical dimension
            dim_x = max(start[0], end[0]) + distance
            dim_location = (dim_x, (start[1] + end[1]) / 2)
        else:
            # General case - offset perpendicular to dimension line
            dx = end[0] - start[0]
            dy = end[1] - start[1]
            length = math.sqrt(dx * dx + dy * dy)
            if length > 0:
                # Perpendicular unit vector
                nx = -dy / length
                ny = dx / length
                mid_x = (start[0] + end[0]) / 2 + nx * distance
                mid_y = (start[1] + end[1]) / 2 + ny * distance
                dim_location = (mid_x, mid_y)
            else:
                dim_location = start

        dim = self.msp.add_linear_dim(
            base=dim_location,
            p1=start,
            p2=end,
            angle=angle,
            dimstyle="CONSTRUCTION",
            override={"dimtxt": 3.0},
            dxfattribs={"layer": self.get_layer_name(layer)},
        )

        if text_override:
            dim.dimension.dxf.text = text_override

        dim.render()

    def add_aligned_dimension(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        distance: float = 12.0,
        layer: str = "DIMENSIONS",
        text_override: Optional[str] = None,
    ) -> None:
        """Add an aligned dimension (follows the angle of the measured line)."""
        # Calculate perpendicular offset for dimension line
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        length = math.sqrt(dx * dx + dy * dy)

        if length > 0:
            # Perpendicular unit vector
            nx = -dy / length
            ny = dx / length
            mid_x = (start[0] + end[0]) / 2 + nx * distance
            mid_y = (start[1] + end[1]) / 2 + ny * distance
            dim_location = (mid_x, mid_y)
        else:
            dim_location = start

        dim = self.msp.add_aligned_dim(
            p1=start,
            p2=end,
            distance=distance,
            dimstyle="CONSTRUCTION",
            dxfattribs={"layer": self.get_layer_name(layer)},
        )

        if text_override:
            dim.dimension.dxf.text = text_override

        dim.render()

    def add_diameter_dimension(
        self,
        center: tuple[float, float],
        radius: float,
        angle: float = 45,
        layer: str = "DIMENSIONS",
    ) -> None:
        """Add a diameter dimension for a circle."""
        # Calculate point on circle
        rad = math.radians(angle)
        point_on_circle = (
            center[0] + radius * math.cos(rad),
            center[1] + radius * math.sin(rad),
        )

        dim = self.msp.add_diameter_dim(
            center=center,
            mpoint=point_on_circle,
            dimstyle="CONSTRUCTION",
            dxfattribs={"layer": self.get_layer_name(layer)},
        )
        dim.render()

    def add_leader(
        self,
        points: Sequence[tuple[float, float]],
        text: str,
        layer: str = "SYMBOLS",
    ) -> None:
        """Add a leader (arrow with text annotation)."""
        # Draw leader line
        self.add_polyline(points, layer=layer)

        # Add arrowhead at start
        if len(points) >= 2:
            self._add_arrowhead(points[0], points[1], layer=layer)

        # Add text at end
        if len(points) >= 1:
            last_point = points[-1]
            self.add_text(text, (last_point[0] + 2, last_point[1]), height=3.0, layer=layer)

    def _add_arrowhead(
        self,
        tip: tuple[float, float],
        tail: tuple[float, float],
        size: float = 3.0,
        layer: str = "SYMBOLS",
    ) -> None:
        """Add an arrowhead pointing from tail to tip."""
        dx = tip[0] - tail[0]
        dy = tip[1] - tail[1]
        length = math.sqrt(dx * dx + dy * dy)

        if length == 0:
            return

        # Unit vector
        ux = dx / length
        uy = dy / length

        # Perpendicular
        px = -uy
        py = ux

        # Arrow points
        back = (tip[0] - ux * size, tip[1] - uy * size)
        left = (back[0] + px * size * 0.3, back[1] + py * size * 0.3)
        right = (back[0] - px * size * 0.3, back[1] - py * size * 0.3)

        # Draw filled triangle
        self.add_polyline([tip, left, right], layer=layer, close=True)

    def add_hatch(
        self,
        boundary_points: Sequence[tuple[float, float]],
        pattern: str = "ANSI31",
        scale: float = 1.0,
        layer: str = "HATCH",
    ) -> None:
        """Add a hatch pattern within a boundary."""
        hatch = self.msp.add_hatch(dxfattribs={"layer": self.get_layer_name(layer)})
        hatch.set_pattern_fill(pattern, scale=scale)
        hatch.paths.add_polyline_path(boundary_points, is_closed=True)

    def add_title_block(
        self,
        title: str,
        sheet: str = "1 of 1",
        scale: str = '1" = 1"',
        position: tuple[float, float] = (0, -24),
    ) -> None:
        """Add a simple title block."""
        x, y = position

        # Title block outline
        self.add_rectangle(x, y, 200, 20, layer="TITLE")

        # Divider lines
        self.add_line((x + 120, y), (x + 120, y + 20), layer="TITLE")
        self.add_line((x + 160, y), (x + 160, y + 20), layer="TITLE")

        # Title text
        self.add_text(title, (x + 5, y + 12), height=6.0, layer="TITLE")
        self.add_text("SHEET:", (x + 125, y + 12), height=3.0, layer="TITLE")
        self.add_text(sheet, (x + 125, y + 5), height=4.0, layer="TITLE")
        self.add_text("SCALE:", (x + 165, y + 12), height=3.0, layer="TITLE")
        self.add_text(scale, (x + 165, y + 5), height=4.0, layer="TITLE")

    def add_north_arrow(
        self,
        position: tuple[float, float],
        size: float = 12.0,
        layer: str = "SYMBOLS",
    ) -> None:
        """Add a north arrow symbol."""
        x, y = position

        # Arrow shaft
        self.add_line((x, y), (x, y + size), layer=layer)

        # Arrowhead
        self.add_polyline(
            [(x, y + size), (x - size * 0.2, y + size * 0.7), (x + size * 0.2, y + size * 0.7)],
            layer=layer,
            close=True,
        )

        # N label
        self.add_text("N", (x, y + size + 3), height=4.0, layer=layer, halign="CENTER")

    def save(self, filepath: Path) -> None:
        """Save the drawing to a DXF file."""
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        self.doc.saveas(filepath)

    def save_pdf(self, filepath: Path) -> None:
        """Export the drawing to PDF using matplotlib backend."""
        try:
            from ezdxf.addons.drawing import Frontend, RenderContext
            from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
            import matplotlib.pyplot as plt

            fig = plt.figure()
            ax = fig.add_axes([0, 0, 1, 1])
            ctx = RenderContext(self.doc)
            out = MatplotlibBackend(ax)
            Frontend(ctx, out).draw_layout(self.msp)

            fig.savefig(filepath, dpi=300)
            plt.close(fig)
        except ImportError:
            print("PDF export requires matplotlib. Install with: pip install matplotlib")
