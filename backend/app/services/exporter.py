"""Export saved records to JSON, CSV, XML, Markdown and PDF.

Design decision: every format is built from the same plain-dict snapshot
(`record_to_dict`), so the five exporters can't drift apart. CSV is
"one row per day" (flattened, spreadsheet-friendly); the others are nested
(record -> daily rows).
"""
import csv
import io
import json
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from ..models import WeatherRecord

FORMATS = {
    "json": ("application/json", "json"),
    "csv": ("text/csv", "csv"),
    "xml": ("application/xml", "xml"),
    "md": ("text/markdown", "md"),
    "markdown": ("text/markdown", "md"),
    "pdf": ("application/pdf", "pdf"),
}

RECORD_FIELDS = ["id", "query", "input_type", "location_name", "display_name", "latitude", "longitude", "country", "timezone", "start_date", "end_date", "note", "created_at", "updated_at"]
DAILY_FIELDS = ["date", "temp_max", "temp_min", "precipitation_sum", "weather_code", "description"]


def _fmt(v):
    if v is None:
        return ""
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return v


def record_to_dict(r: WeatherRecord) -> dict:
    d = {f: _fmt(getattr(r, f)) for f in RECORD_FIELDS}
    d["daily"] = [{f: _fmt(getattr(day, f)) for f in DAILY_FIELDS} for day in r.daily]
    return d


def to_json(records: list[WeatherRecord]) -> bytes:
    payload = {"exported_at": datetime.now(timezone.utc).isoformat(), "units": {"temperature": "°C", "precipitation": "mm"}, "count": len(records), "records": [record_to_dict(r) for r in records]}
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")


def to_csv(records: list[WeatherRecord]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["record_" + f if f == "id" else f for f in RECORD_FIELDS] + DAILY_FIELDS)
    for r in records:
        base = [_fmt(getattr(r, f)) for f in RECORD_FIELDS]
        if not r.daily:
            w.writerow(base + [""] * len(DAILY_FIELDS))
        for day in r.daily:
            w.writerow(base + [_fmt(getattr(day, f)) for f in DAILY_FIELDS])
    # BOM so Excel opens accented place names (e.g. "Zürich") correctly.
    return ("\ufeff" + buf.getvalue()).encode("utf-8")


def to_xml(records: list[WeatherRecord]) -> bytes:
    root = ET.Element("weather_records", exported_at=datetime.now(timezone.utc).isoformat(), temperature_unit="C", precipitation_unit="mm")
    for r in records:
        d = record_to_dict(r)
        rec = ET.SubElement(root, "record", id=str(d["id"]))
        for f in RECORD_FIELDS[1:]:
            ET.SubElement(rec, f).text = str(d[f])
        daily = ET.SubElement(rec, "daily")
        for day in d["daily"]:
            el = ET.SubElement(daily, "day", date=str(day["date"]))
            for f in DAILY_FIELDS[1:]:
                ET.SubElement(el, f).text = str(day[f])
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _md_escape(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def to_markdown(records: list[WeatherRecord]) -> bytes:
    lines = ["# Weather Records Export", "", f"_Exported {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}. Temperatures in °C, precipitation in mm._", ""]
    for r in records:
        lines += [
            f"## #{r.id}: {_md_escape(r.location_name)}",
            "",
            f"- **Query:** {_md_escape(r.query)} ({r.input_type})",
            f"- **Resolved to:** {_md_escape(r.display_name)} ({r.latitude:.4f}, {r.longitude:.4f})",
            f"- **Dates:** {r.start_date} to {r.end_date}",
        ]
        if r.note:
            lines.append(f"- **Note:** {_md_escape(r.note)}")
        lines += ["", "| Date | Max °C | Min °C | Precip mm | Conditions |", "|---|---:|---:|---:|---|"]
        for d in r.daily:
            lines.append(f"| {d.date} | {_fmt(d.temp_max)} | {_fmt(d.temp_min)} | {_fmt(d.precipitation_sum)} | {_md_escape(d.description or '')} |")
        lines.append("")
    return "\n".join(lines).encode("utf-8")


def _latin1(s) -> str:
    """fpdf2's built-in fonts only cover Latin-1; replace anything else (e.g. CJK) with '?'."""
    return str(s).encode("latin-1", "replace").decode("latin-1")


def to_pdf(records: list[WeatherRecord]) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Weather Records Export", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 6, _latin1(f"Exported {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} - {len(records)} record(s) - °C / mm"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(3)

    widths = [28, 22, 22, 26, 92]
    headers = ["Date", "Max °C", "Min °C", "Precip mm", "Conditions"]
    for r in records:
        pdf.set_font("Helvetica", "B", 12)
        pdf.multi_cell(0, 7, _latin1(f"#{r.id}  {r.location_name}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("Helvetica", "", 9)
        meta = f"{r.display_name}  ({r.latitude:.4f}, {r.longitude:.4f})\nQuery: {r.query} [{r.input_type}]   Dates: {r.start_date} to {r.end_date}"
        if r.note:
            meta += f"\nNote: {r.note}"
        pdf.multi_cell(0, 5, _latin1(meta), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(1)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(230, 236, 245)
        for w, h in zip(widths, headers):
            pdf.cell(w, 6, _latin1(h), border=1, fill=True)
        pdf.ln()
        pdf.set_font("Helvetica", "", 9)
        for d in r.daily:
            vals = [d.date, _fmt(d.temp_max), _fmt(d.temp_min), _fmt(d.precipitation_sum), d.description or ""]
            for w, v in zip(widths, vals):
                pdf.cell(w, 6, _latin1(v), border=1)
            pdf.ln()
        pdf.ln(5)
    return bytes(pdf.output())


EXPORTERS = {"json": to_json, "csv": to_csv, "xml": to_xml, "md": to_markdown, "markdown": to_markdown, "pdf": to_pdf}
