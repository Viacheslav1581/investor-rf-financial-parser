from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

USER_AGENT = "InvestorRF-FinancialParser/0.1 (+https://github.com/Viacheslav1581/investor-rf-financial-parser)"
TIMEOUT_SECONDS = 30


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def discover_latest_ifrs_report(issuer: dict) -> dict:
    """
    Находит последнюю строку с консолидированной отчётностью МСФО
    на странице эмитента Интерфакса. На этом этапе файл не скачивается
    и финансовые показатели не извлекаются.
    """
    page_url = issuer["source_url"]
    response = requests.get(
        page_url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
        },
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()

    # requests/BeautifulSoup определяют кодировку страницы по заголовкам и HTML.
    if not response.encoding or response.encoding.lower() == "iso-8859-1":
        response.encoding = response.apparent_encoding or "utf-8"

    soup = BeautifulSoup(response.text, "html.parser")
    candidates = []

    for row in soup.find_all("tr"):
        row_text = _clean(row.get_text(" ", strip=True))
        normalized = row_text.lower()

        if "консолидированная финансовая отчетность" not in normalized:
            continue
        if "мсфо" not in normalized and "международно признанным стандартам" not in normalized:
            continue

        file_link = None
        for anchor in row.find_all("a", href=True):
            href = anchor["href"].strip()
            label = _clean(anchor.get_text(" ", strip=True)).lower()
            if "fileload.ashx" in href.lower() or "zip" in label:
                file_link = urljoin(page_url, href)
                break

        if not file_link:
            continue

        cells = [_clean(cell.get_text(" ", strip=True)) for cell in row.find_all(["td", "th"])]
        candidates.append({
            "row_text": row_text,
            "cells": cells,
            "document_url": file_link,
        })

    if not candidates:
        raise RuntimeError(
            "На странице не найдена строка консолидированной отчётности МСФО "
            "с ZIP-ссылкой. Возможно, изменилась структура сайта."
        )

    # На страницах Интерфакса записи обычно идут от новых к старым.
    # Возвращаем первую подходящую запись, но сохраняем всю строку для проверки.
    latest = candidates[0]

    return {
        "ticker": issuer["ticker"],
        "issuer_name": issuer["name"],
        "sector": issuer["sector"],
        "standard": issuer["standard"],
        "source_name": issuer["source"],
        "source_page": page_url,
        "document_url": latest["document_url"],
        "table_cells": latest["cells"],
        "row_text": latest["row_text"],
        "discovered_at": datetime.now(timezone.utc).isoformat(),
        "discovery_status": "document_link_found",
        "downloaded": False,
        "extraction_status": "not_started",
    }
