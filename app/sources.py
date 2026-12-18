
from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
import certifi
USER_AGENT = (
    "Mozilla/5.0 (compatible; InvestorRF-FinancialParser/0.2; "
    "+https://github.com/Viacheslav1581/investor-rf-financial-parser)"
)
TIMEOUT_SECONDS = 30

def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _get_page(url: str):
    response = requests.get(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
        },
        timeout=TIMEOUT_SECONDS,
        verify=certifi.where(),
    )
    response.raise_for_status()

    if not response.encoding or response.encoding.lower() == "iso-8859-1":
        response.encoding = response.apparent_encoding or "utf-8"

    return BeautifulSoup(response.text, "html.parser")


def _find_interfax(issuer: dict) -> dict:
    page_url = issuer["source_url"]
    soup = _get_page(page_url)
    candidates = []

    for row in soup.find_all("tr"):
        row_text = _clean(row.get_text(" ", strip=True))
        normalized = row_text.lower()

        if "консолидированная финансовая отчетность" not in normalized:
            continue
        if (
            "мсфо" not in normalized
            and "международно признанным стандартам" not in normalized
        ):
            continue

        for anchor in row.find_all("a", href=True):
            href = anchor["href"].strip()
            label = _clean(anchor.get_text(" ", strip=True)).lower()

            if "fileload.ashx" in href.lower() or "zip" in label:
                candidates.append({
                    "document_url": urljoin(page_url, href),
                    "row_text": row_text,
                    "cells": [
                        _clean(cell.get_text(" ", strip=True))
                        for cell in row.find_all(["td", "th"])
                    ],
                })
                break

    if not candidates:
        raise RuntimeError("На странице Интерфакса не найдена ZIP-ссылка на отчет МСФО")

    latest = candidates[0]

    return {
        "document_url": latest["document_url"],
        "row_text": latest["row_text"],
        "table_cells": latest["cells"],
        "source_name": "Интерфакс",
        "source_page": page_url,
    }



def _find_vtb_fallback(issuer: dict) -> dict:
    page_url = issuer["fallback_url"]
    soup = _get_page(page_url)
    candidates = []

    for anchor in soup.find_all("a", href=True):
        label = _clean(anchor.get_text(" ", strip=True))
        normalized = label.lower()

        # Ищем документы по МСФО на английском языке
        if "ifrs" not in normalized:
            continue

        if "result" not in normalized and "financial statement" not in normalized:
            continue

        # Исключаем презентации и пресс-релизы
        excluded = (
            "presentation",
            "press release",
            "webcast",
            "transcript",
        )
        if any(word in normalized for word in excluded):
            continue

        document_url = urljoin(page_url, anchor["href"].strip())

        candidates.append({
            "document_url": document_url,
            "row_text": label,
            "table_cells": [],
        })

    if not candidates:
        raise RuntimeError(
            "На официальной странице ВТБ "
            "не найдена ссылка на финансовую отчетность IFRS"
        )

    latest = candidates[0]

    return {
        "document_url": latest["document_url"],
        "row_text": latest["row_text"],
        "table_cells": latest["table_cells"],
        "source_name": "Официальный сайт ВТБ",
        "source_page": page_url,
    }

def discover_latest_ifrs_report(issuer: dict) -> dict:
    errors = []
    discovered = None

    try:
        discovered = _find_interfax(issuer)
    except Exception as exc:
        errors.append(f"Интерфакс: {exc}")

    if discovered is None and issuer.get("fallback_url"):
        try:
            if issuer["ticker"] == "VTBR":
                discovered = _find_vtb_fallback(issuer)
        except Exception as exc:
            errors.append(f"Резервный источник: {exc}")

    if discovered is None:
        raise RuntimeError("; ".join(errors) or "Документ не найден")

    return {
        "ticker": issuer["ticker"],
        "issuer_name": issuer["name"],
        "sector": issuer["sector"],
        "standard": issuer["standard"],
        "source_name": discovered["source_name"],
        "source_page": discovered["source_page"],
        "document_url": discovered["document_url"],
        "table_cells": discovered["table_cells"],
        "row_text": discovered["row_text"],
        "discovered_at": datetime.now(timezone.utc).isoformat(),
        "discovery_status": "document_link_found",
        "previous_source_errors": errors,
        "downloaded": False,
        "extraction_status": "not_started",
    }
