from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from sources import discover_latest_ifrs_report

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "issuers.json"
OUTPUT_DIR = ROOT / "output"
OUTPUT_PATH = OUTPUT_DIR / "reports-discovered.json"


def main() -> int:
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    results = []
    errors = []

    for issuer in config["issuers"]:
        ticker = issuer.get("ticker", "UNKNOWN")
        try:
            result = discover_latest_ifrs_report(issuer)
            results.append(result)
            print(f"[OK] {ticker}: найдена ссылка на документ")
            print(f"     {result['document_url']}")
            print(f"     Строка: {result['row_text']}")
        except Exception as exc:
            errors.append({"ticker": ticker, "error": str(exc)})
            print(f"[ERROR] {ticker}: {exc}", file=sys.stderr)

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "stage": "discovery_only",
        "notice": (
            "Это только поиск ссылок на документы. Файлы ещё не скачиваются, "
            "финансовые показатели не извлекаются и в Worker/KV не записываются."
        ),
        "results": results,
        "errors": errors,
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\nРезультат сохранён: {OUTPUT_PATH}")

    # Если не найден хотя бы один источник, GitHub Actions отметит запуск как ошибочный.
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
