
from __future__ import annotations

import argparse
import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


EXPECTED_SHEETS = [
    "P&L Highlights",
    "BS highlights",
    "Segments",
    "Definitions",
]


def to_json_value(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def extract_workbook(input_path: Path) -> dict[str, Any]:
    if not input_path.is_file():
        raise FileNotFoundError(f"Excel file not found: {input_path}")

    workbook = load_workbook(input_path, data_only=False)
    values_workbook = load_workbook(input_path, data_only=True)

    try:
        missing = [
            name for name in EXPECTED_SHEETS
            if name not in workbook.sheetnames
        ]

        result = {
            "schema_version": 1,
            "source_file": input_path.name,
            "extraction_status": "raw_workbook_extraction",
            "notice": (
                "Raw Excel extraction only. Values are not recalculated "
                "or normalized. Check period, units, and definitions."
            ),
            "missing_expected_sheets": missing,
            "sheets": [],
        }

        for sheet in workbook.worksheets:
            values_sheet = values_workbook[sheet.title]
            cells = []

            for row in sheet.iter_rows():
                for cell in row:
                    original = cell.value
                    cached = values_sheet[cell.coordinate].value

                    if original is None and cached is None:
                        continue

                    is_formula = (
                        isinstance(original, str)
                        and original.startswith("=")
                    )

                    item = {
                        "cell": cell.coordinate,
                        "row": cell.row,
                        "column": cell.column,
                        "value": to_json_value(
                            cached if is_formula else original
                        ),
                    }

                    if is_formula:
                        item["formula"] = original
                        item["cached_value"] = to_json_value(cached)

                    if cell.number_format:
                        item["number_format"] = cell.number_format

                    cells.append(item)

            result["sheets"].append({
                "name": sheet.title,
                "max_row": sheet.max_row,
                "max_column": sheet.max_column,
                "cells": cells,
            })

        return result

    finally:
        workbook.close()
        values_workbook.close()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract all non-empty cells from a VTB IFRS Excel workbook."
    )
    parser.add_argument("input", help="Path to the downloaded .xlsx file")
    parser.add_argument(
        "--output",
        default="output/vtb_financial_raw.json",
        help="Output JSON path",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    payload = extract_workbook(input_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"Excel read: {input_path}")
    print(f"JSON saved: {output_path}")
    print(f"Sheets processed: {len(payload['sheets'])}")

    for sheet in payload["sheets"]:
        print(
            f"- {sheet['name']}: {len(sheet['cells'])} non-empty cells "
            f"({sheet['max_row']} rows x {sheet['max_column']} columns)"
        )

    if payload["missing_expected_sheets"]:
        print("ERROR: missing expected sheets:")
        for name in payload["missing_expected_sheets"]:
            print(f"- {name}")
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
