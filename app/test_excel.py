from pathlib import Path
from urllib.parse import urlparse
import requests
from openpyxl import load_workbook

URL = (
    "https://www.vtb.com/media-files/vtb.com/sitepages/ir/"
    "financial-results/ifrs-financial-results/"
    "eng-vtb-group-ifrs-as-of-31-october-2026.xlsx"
    "?utm_source=chatgpt.com"
)

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)

FILE_PATH = OUTPUT_DIR / "vtb_test.xlsx"

def main():
    print("Скачиваем Excel ВТБ...")

    response = requests.get(
        URL,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=60,
    )
    response.raise_for_status()

    if not response.content.startswith(b"PK"):
        raise RuntimeError("Полученный файл не похож на Excel XLSX")

    FILE_PATH.write_bytes(response.content)
    print(f"Файл скачан: {FILE_PATH}")
    print(f"Размер: {len(response.content)} байт")

    workbook = load_workbook(
        FILE_PATH,
        read_only=True,
        data_only=True,
    )

    print("\nЛисты Excel:")

    for sheet in workbook.worksheets:
        print(
            f"- {sheet.title}: "
            f"{sheet.max_row} строк, "
            f"{sheet.max_column} столбцов"
        )

    workbook.close()


if __name__ == "__main__":
    main()
