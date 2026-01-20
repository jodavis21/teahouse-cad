"""
Basic tests for teahouse CAD generation.
"""

import pytest
from pathlib import Path
import tempfile

from teahouse.config import TeaHouseConfig, get_actual_dimensions
from teahouse.models import (
    FoundationPlan,
    FloorFramingPlan,
    WallFramingPlan,
    HipRoofPlan,
    ElevationView,
)
from teahouse.bom import BOMCalculator


class TestConfig:
    """Test configuration loading and defaults."""

    def test_default_config(self):
        config = TeaHouseConfig()
        assert config.width == 120.0  # 10 feet
        assert config.depth == 144.0  # 12 feet
        assert config.wall_height == 96.0  # 8 feet

    def test_dimensions_in_feet(self):
        config = TeaHouseConfig()
        assert config.get_width_feet() == 10.0
        assert config.get_depth_feet() == 12.0
        assert config.get_wall_height_feet() == 8.0

    def test_actual_lumber_dimensions(self):
        assert get_actual_dimensions("2x4") == (1.5, 3.5)
        assert get_actual_dimensions("2x8") == (1.5, 7.25)
        assert get_actual_dimensions("6x6") == (5.5, 5.5)


class TestFoundationPlan:
    """Test foundation plan generation."""

    def test_pier_count(self):
        config = TeaHouseConfig()
        foundation = FoundationPlan(config)
        assert len(foundation.piers) == 6

    def test_pier_positions(self):
        config = TeaHouseConfig()
        foundation = FoundationPlan(config)

        # Check that piers are at corners and midpoints
        pier_positions = [(p.x, p.y) for p in foundation.piers]

        # Corner piers should be near corners (inset by 6")
        inset = 6.0
        expected_corners = [
            (inset, inset),
            (config.width - inset, inset),
            (config.width - inset, config.depth - inset),
            (inset, config.depth - inset),
        ]

        for expected in expected_corners:
            assert any(
                abs(p[0] - expected[0]) < 1 and abs(p[1] - expected[1]) < 1
                for p in pier_positions
            ), f"Missing pier near {expected}"

    def test_generate_dxf(self):
        config = TeaHouseConfig()
        foundation = FoundationPlan(config)

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "foundation.dxf"
            bom = foundation.generate(output_path)

            assert output_path.exists()
            assert output_path.stat().st_size > 0
            assert "category" in bom
            assert "items" in bom


class TestFloorFramingPlan:
    """Test floor framing plan generation."""

    def test_joist_layout(self):
        config = TeaHouseConfig()
        floor = FloorFramingPlan(config)

        # Should have multiple joists at 16" OC
        assert len(floor.joists) > 5

    def test_rim_joists(self):
        config = TeaHouseConfig()
        floor = FloorFramingPlan(config)

        # Should have 4 rim joists (perimeter)
        assert len(floor.rim_joists) == 4

    def test_generate_dxf(self):
        config = TeaHouseConfig()
        floor = FloorFramingPlan(config)

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "floor_framing.dxf"
            bom = floor.generate(output_path)

            assert output_path.exists()
            assert "items" in bom


class TestWallFramingPlan:
    """Test wall framing plan generation."""

    def test_wall_count(self):
        config = TeaHouseConfig()
        walls = WallFramingPlan(config)
        assert len(walls.walls) == 4

    def test_openings_assigned(self):
        config = TeaHouseConfig()
        walls = WallFramingPlan(config)

        # South wall should have door opening
        south_wall = next(w for w in walls.walls if w.wall_name == "south")
        door_openings = [o for o in south_wall.openings if o.opening_type == "door"]
        assert len(door_openings) == 1

        # East wall should have circular window
        east_wall = next(w for w in walls.walls if w.wall_name == "east")
        circular_openings = [o for o in east_wall.openings if o.opening_type == "circular_window"]
        assert len(circular_openings) == 1

    def test_generate_dxf(self):
        config = TeaHouseConfig()
        walls = WallFramingPlan(config)

        with tempfile.TemporaryDirectory() as tmpdir:
            bom = walls.generate(Path(tmpdir))

            # Should create 4 wall files
            wall_files = list(Path(tmpdir).glob("wall_framing_*.dxf"))
            assert len(wall_files) == 4


class TestHipRoofPlan:
    """Test hip roof framing plan generation."""

    def test_hip_rafter_count(self):
        config = TeaHouseConfig()
        roof = HipRoofPlan(config)
        assert len(roof.hip_rafters) == 4  # One per corner

    def test_ridge_exists(self):
        config = TeaHouseConfig()
        roof = HipRoofPlan(config)
        assert roof.ridge["length"] > 0

    def test_common_rafters(self):
        config = TeaHouseConfig()
        roof = HipRoofPlan(config)
        # Should have rafters on both sides of ridge
        assert len(roof.common_rafters) > 4

    def test_generate_dxf(self):
        config = TeaHouseConfig()
        roof = HipRoofPlan(config)

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "roof_framing.dxf"
            bom = roof.generate(output_path)

            assert output_path.exists()
            assert "items" in bom


class TestElevationView:
    """Test elevation view generation."""

    def test_generate_all_elevations(self):
        config = TeaHouseConfig()
        elevations = ElevationView(config)

        with tempfile.TemporaryDirectory() as tmpdir:
            elevations.generate(Path(tmpdir))

            # Should create 4 elevation files
            elevation_files = list(Path(tmpdir).glob("elevation_*.dxf"))
            assert len(elevation_files) == 4


class TestBOMCalculator:
    """Test bill of materials calculator."""

    def test_add_category(self):
        bom = BOMCalculator()
        bom.add_category({
            "category": "TEST",
            "items": [
                {"qty": 10, "description": "Test item", "length": "8'"},
            ]
        })

        assert len(bom.categories) == 1
        assert bom.categories[0].name == "TEST"
        assert len(bom.categories[0].items) == 1

    def test_consolidate(self):
        bom = BOMCalculator()
        bom.add_category({
            "category": "CAT1",
            "items": [
                {"qty": 5, "description": "2x4 stud", "length": "8'"},
            ]
        })
        bom.add_category({
            "category": "CAT2",
            "items": [
                {"qty": 3, "description": "2x4 stud", "length": "8'"},
            ]
        })

        bom.consolidate()

        # After consolidation, same item should appear once with combined qty
        all_items = [item for cat in bom.categories for item in cat.items]
        stud_items = [i for i in all_items if "2x4 stud" in i.description]
        assert len(stud_items) == 1
        assert stud_items[0].qty == 8

    def test_output_formats(self):
        bom = BOMCalculator()
        bom.add_category({
            "category": "TEST",
            "items": [
                {"qty": 10, "description": "Test item", "length": "8'"},
            ]
        })

        # Test text output
        text = bom.to_text()
        assert "TEST" in text
        assert "Test item" in text

        # Test CSV output
        csv = bom.to_csv()
        assert "Category,Quantity,Description,Length" in csv

        # Test JSON output
        json_str = bom.to_json()
        assert '"name": "TEST"' in json_str


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
