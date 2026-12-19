import argparse
def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract all non-empty cells from a VTB IFRS Excel workbook."
    )
    parser.add_argument("input", help="Path to the downloaded .xlsx file")
    parser.add_argument(
        "--output",
        default="output/vtb_financial_raw.json",
        help="Output JSON path (default: output/vtb_financial_raw.json)",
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
        print("WARNING: missing expected sheets:")
        for name in payload["missing_expected_sheets"]:
            print(f"- {name}")
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
