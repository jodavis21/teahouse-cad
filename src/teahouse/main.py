"""
Teahouse CAD - Main Entry Point

Command-line interface for generating tea house construction drawings.
"""

import argparse
import sys
from pathlib import Path

from .config import TeaHouseConfig
from .models import (
    FoundationPlan,
    FloorFramingPlan,
    WallFramingPlan,
    HipRoofPlan,
    ElevationView,
)
from .bom import BOMCalculator


def main():
    """Main entry point for the teahouse CLI."""
    parser = argparse.ArgumentParser(
        description="Generate CAD construction drawings for a Japanese-style tea house.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  teahouse                    # Generate all drawings with defaults
  teahouse -c custom.yaml     # Use custom configuration
  teahouse -o ./my_drawings   # Specify output directory
  teahouse --foundation-only  # Generate only foundation plan
        """,
    )

    parser.add_argument(
        "-c", "--config",
        type=Path,
        help="Path to YAML configuration file",
    )

    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=Path("./output"),
        help="Output directory for DXF files (default: ./output)",
    )

    parser.add_argument(
        "--foundation-only",
        action="store_true",
        help="Generate only foundation plan",
    )

    parser.add_argument(
        "--floor-only",
        action="store_true",
        help="Generate only floor framing plan",
    )

    parser.add_argument(
        "--walls-only",
        action="store_true",
        help="Generate only wall framing plans",
    )

    parser.add_argument(
        "--roof-only",
        action="store_true",
        help="Generate only roof framing plan",
    )

    parser.add_argument(
        "--elevations-only",
        action="store_true",
        help="Generate only elevation views",
    )

    parser.add_argument(
        "--bom-only",
        action="store_true",
        help="Generate only bill of materials (requires all plans)",
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Verbose output",
    )

    args = parser.parse_args()

    # Load configuration
    if args.config and args.config.exists():
        print(f"Loading configuration from: {args.config}")
        config = TeaHouseConfig.from_yaml(args.config)
    else:
        print("Using default configuration (10' x 12' tea house)")
        config = TeaHouseConfig()

    # Create output directory
    output_dir = args.output
    output_dir.mkdir(parents=True, exist_ok=True)

    # Determine which drawings to generate
    generate_all = not any([
        args.foundation_only,
        args.floor_only,
        args.walls_only,
        args.roof_only,
        args.elevations_only,
        args.bom_only,
    ])

    # Initialize BOM calculator
    bom = BOMCalculator()

    # Generate drawings
    try:
        if generate_all or args.foundation_only or args.bom_only:
            print("Generating foundation plan...")
            foundation = FoundationPlan(config)
            foundation_bom = foundation.generate(output_dir / "foundation_plan.dxf")
            bom.add_category(foundation_bom)
            if args.verbose:
                print(f"  - Created: foundation_plan.dxf")
                print(f"  - Piers: {len(foundation.piers)}")

        if generate_all or args.floor_only or args.bom_only:
            print("Generating floor framing plan...")
            floor = FloorFramingPlan(config)
            floor_bom = floor.generate(output_dir / "floor_framing_plan.dxf")
            bom.add_category(floor_bom)
            if args.verbose:
                print(f"  - Created: floor_framing_plan.dxf")
                print(f"  - Joists: {len(floor.joists)}")

        if generate_all or args.walls_only or args.bom_only:
            print("Generating wall framing plans...")
            walls = WallFramingPlan(config)
            wall_bom = walls.generate(output_dir)
            bom.add_category(wall_bom)
            if args.verbose:
                for wall in walls.walls:
                    print(f"  - Created: wall_framing_{wall.wall_name}.dxf")
                    print(f"    Studs: {len(wall.studs)}, Openings: {len(wall.openings)}")

        if generate_all or args.roof_only or args.bom_only:
            print("Generating roof framing plan...")
            roof = HipRoofPlan(config)
            roof_bom = roof.generate(output_dir / "roof_framing_plan.dxf")
            bom.add_category(roof_bom)
            if args.verbose:
                print(f"  - Created: roof_framing_plan.dxf")
                print(f"  - Common rafters: {len(roof.common_rafters)}")
                print(f"  - Hip rafters: {len(roof.hip_rafters)}")
                print(f"  - Jack rafters: {len(roof.jack_rafters)}")

        if generate_all or args.elevations_only:
            print("Generating elevation views...")
            elevations = ElevationView(config)
            elevations.generate(output_dir)
            if args.verbose:
                print("  - Created: elevation_south.dxf")
                print("  - Created: elevation_north.dxf")
                print("  - Created: elevation_east.dxf")
                print("  - Created: elevation_west.dxf")

        # Generate BOM
        if generate_all or args.bom_only:
            print("Generating bill of materials...")
            bom.consolidate()
            bom.save(output_dir, formats=["txt", "csv", "json"])
            if args.verbose:
                summary = bom.get_summary()
                print(f"  - Categories: {summary['total_categories']}")
                print(f"  - Line items: {summary['total_line_items']}")
                print(f"  - Total pieces: {summary['total_quantity']}")

        print(f"\nDrawings saved to: {output_dir.absolute()}")
        print("\nGenerated files:")
        for f in sorted(output_dir.glob("*")):
            print(f"  - {f.name}")

        print("\nTo view DXF files, use:")
        print("  - LibreCAD (free): https://librecad.org/")
        print("  - DWG TrueView (free): https://www.autodesk.com/products/dwg")
        print("  - Any CAD software that supports DXF format")

    except Exception as e:
        print(f"Error generating drawings: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
