"""First look at a customer's CSV export, before anything is built on it."""

import csv
import re
from collections import Counter
from pathlib import Path

PERSONAL = {
    "email": re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"),
    "phone": re.compile(r"\+?\d[\d ()-]{7,}\d"),
    "iban": re.compile(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}"),
}
DATE = re.compile(r"\d{4}-\d{2}-\d{2}([T ].*)?|\d{1,2}/\d{1,2}/\d{2,4}")
NUMBER = re.compile(r"-?\d+([.,]\d+)?")


def kind(value: str) -> str:
    if DATE.fullmatch(value):
        return "date"
    if NUMBER.fullmatch(value):
        return "number"
    for name, pattern in PERSONAL.items():
        if pattern.fullmatch(value):
            return name
    return "text"


def profile(path: Path) -> dict:
    """Per column: share of empty values, distinct count, types seen and warnings."""
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        names = reader.fieldnames or []
    columns = []
    for name in names:
        values = [(row.get(name) or "").strip() for row in rows]
        filled = [v for v in values if v]
        kinds = Counter(kind(v) for v in filled)
        warnings = [f"personal data ({k})" for k in PERSONAL if kinds[k]]
        if len(kinds) > 1:
            warnings.append("mixed types")
        if rows and len(filled) / len(rows) < 0.8:
            warnings.append("often empty")
        columns.append(
            {
                "name": name,
                "empty": round(1 - len(filled) / len(rows), 3) if rows else 0.0,
                "distinct": len(set(filled)),
                "types": dict(kinds.most_common()),
                "warnings": warnings,
            }
        )
    duplicates = len(rows) - len({tuple(row.items()) for row in rows})
    return {"rows": len(rows), "duplicate_rows": duplicates, "columns": columns}


def to_markdown(name: str, data: dict) -> str:
    lines = [
        f"# Data profile: {name}",
        "",
        f"{data['rows']} rows, {data['duplicate_rows']} duplicates.",
        "",
        "| Column | Empty | Distinct | Types | Warnings |",
        "| --- | --- | --- | --- | --- |",
    ]
    for c in data["columns"]:
        types = ", ".join(c["types"]) or "none"
        lines.append(
            f"| {c['name']} | {c['empty']:.0%} | {c['distinct']} | {types} "
            f"| {'; '.join(c['warnings'])} |"
        )
    return "\n".join(lines) + "\n"
