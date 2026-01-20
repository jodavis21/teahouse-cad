"""
Bill of Materials Calculator

Aggregates BOM data from all drawing generators and produces formatted output.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any
from pathlib import Path
import json


@dataclass
class BOMItem:
    """Single item in the bill of materials."""

    qty: int
    description: str
    length: str = ""
    unit_price: float = 0.0  # Optional for cost estimation


@dataclass
class BOMCategory:
    """Category grouping for BOM items."""

    name: str
    items: List[BOMItem] = field(default_factory=list)


@dataclass
class BOMCalculator:
    """Calculates and formats the complete bill of materials."""

    categories: List[BOMCategory] = field(default_factory=list)

    def add_category(self, bom_dict: Dict[str, Any]) -> None:
        """Add a BOM category from a dictionary (from generators)."""
        category_name = bom_dict.get("category", "MISCELLANEOUS")
        items = []

        for item in bom_dict.get("items", []):
            items.append(
                BOMItem(
                    qty=item.get("qty", 1),
                    description=item.get("description", ""),
                    length=item.get("length", ""),
                )
            )

        self.categories.append(BOMCategory(name=category_name, items=items))

    def consolidate(self) -> None:
        """Consolidate duplicate items across categories."""
        # Group all items by description + length
        all_items: Dict[tuple, BOMItem] = {}

        for category in self.categories:
            for item in category.items:
                key = (item.description, item.length)
                if key in all_items:
                    all_items[key].qty += item.qty
                else:
                    all_items[key] = BOMItem(
                        qty=item.qty,
                        description=item.description,
                        length=item.length,
                    )

        # Rebuild categories with consolidated items
        # Keep original category structure but update quantities
        seen = set()
        for category in self.categories:
            new_items = []
            for item in category.items:
                key = (item.description, item.length)
                if key not in seen:
                    new_items.append(all_items[key])
                    seen.add(key)
            category.items = new_items

    def to_text(self) -> str:
        """Generate formatted text output."""
        lines = [
            "=" * 70,
            "TEAHOUSE MATERIALS LIST",
            "Japanese-Style Tea House - 10' x 12' (120 sq ft)",
            "=" * 70,
            "",
        ]

        for category in self.categories:
            if not category.items:
                continue

            lines.append(f"{category.name}")
            lines.append("-" * len(category.name))

            for item in category.items:
                qty_str = f"({item.qty})"
                if item.length:
                    lines.append(f"  {qty_str:>6} {item.description}, {item.length}")
                else:
                    lines.append(f"  {qty_str:>6} {item.description}")

            lines.append("")

        # Add summary notes
        lines.extend(
            [
                "=" * 70,
                "NOTES:",
                "- All lumber dimensions are nominal sizes",
                "- PT = Pressure Treated (required for ground contact)",
                "- SPF = Spruce/Pine/Fir (standard framing lumber)",
                "- Quantities include 10% waste factor where applicable",
                "- Verify all quantities before purchasing",
                "=" * 70,
            ]
        )

        return "\n".join(lines)

    def to_csv(self) -> str:
        """Generate CSV output for spreadsheet import."""
        lines = ["Category,Quantity,Description,Length"]

        for category in self.categories:
            for item in category.items:
                # Escape commas in description
                desc = item.description.replace(",", ";")
                lines.append(f"{category.name},{item.qty},{desc},{item.length}")

        return "\n".join(lines)

    def to_json(self) -> str:
        """Generate JSON output."""
        data = {
            "title": "Teahouse Materials List",
            "project": "Japanese-Style Tea House - 10' x 12'",
            "categories": [],
        }

        for category in self.categories:
            cat_data = {
                "name": category.name,
                "items": [
                    {
                        "qty": item.qty,
                        "description": item.description,
                        "length": item.length,
                    }
                    for item in category.items
                ],
            }
            data["categories"].append(cat_data)

        return json.dumps(data, indent=2)

    def save(self, output_dir: Path, formats: List[str] = None) -> None:
        """
        Save BOM to files in specified formats.

        Args:
            output_dir: Directory to save files
            formats: List of formats ("txt", "csv", "json"). Defaults to all.
        """
        if formats is None:
            formats = ["txt", "csv", "json"]

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        if "txt" in formats:
            (output_dir / "materials_list.txt").write_text(self.to_text())

        if "csv" in formats:
            (output_dir / "materials_list.csv").write_text(self.to_csv())

        if "json" in formats:
            (output_dir / "materials_list.json").write_text(self.to_json())

    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics."""
        total_items = sum(len(cat.items) for cat in self.categories)
        total_qty = sum(
            item.qty for cat in self.categories for item in cat.items
        )

        return {
            "total_categories": len(self.categories),
            "total_line_items": total_items,
            "total_quantity": total_qty,
        }
