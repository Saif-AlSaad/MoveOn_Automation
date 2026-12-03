"""Modern, self-contained HTML test execution dashboard generator for MoveOn Automation."""

from __future__ import annotations

import base64
import html
import json
import platform
import re
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from config.settings import settings

TC_ID_PATTERN = re.compile(r"(TC_[A-Z]+_\d+)", re.IGNORECASE)


@dataclass
class TestRecord:
    """Normalized test execution record rendered into the HTML dashboard."""

    tc_id: str
    title: str
    function_name: str
    classname: str
    module: str
    feature: str
    status: str  # passed | failed | error | skipped
    duration: float
    severity: str = "normal"
    tags: list[str] = field(default_factory=list)
    error_message: str = ""
    error_details: str = ""
    log_output: str = ""
    screenshot_data_uri: str = ""
    trace_path: str = ""


def _extract_tc_id(text: str) -> str:
    match = TC_ID_PATTERN.search(text or "")
    if match:
        return match.group(1).upper()
    cleaned = re.sub(r"^test_", "", text or "")
    parts = cleaned.split("_")
    if len(parts) >= 3 and parts[0].lower() == "tc":
        return "_".join(parts[:3]).upper()
    return "TEST"


def _humanize_function_name(func_name: str) -> str:
    stripped = re.sub(r"^test_(tc_[a-z]+_\d+_)?", "", func_name, flags=re.IGNORECASE)
    return stripped.replace("_", " ").strip().capitalize() or func_name


def _module_label(classname: str) -> str:
    """Map dotted test classname to a clean human-readable module name."""
    mapping = {
        "test_home": "Homepage",
        "test_navigation": "Navigation & Footer",
        "test_login": "Sign In & Recovery",
        "test_registration": "Registration",
        "test_products": "Products & Search",
        "test_cost_calculator": "Cost Calculator",
        "test_gated_services": "Gated Services (Ship & RFQ)",
        "test_contact": "Contact & Support",
    }
    for key, label in mapping.items():
        if key in classname:
            return label
    parts = classname.split(".")
    return parts[-1] if parts else "General"


def _encode_png_data_uri(path: Path) -> str:
    if not path.exists():
        return ""
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _load_allure_index(allure_dir: Path) -> dict[str, dict[str, Any]]:
    """Index the latest Allure result JSON per fullName for rich metadata & logs."""
    index: dict[str, dict[str, Any]] = {}
    if not allure_dir.exists():
        return index

    for json_file in sorted(allure_dir.glob("*-result.json"), key=lambda p: p.stat().st_mtime):
        try:
            data = json.loads(json_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        full_name = data.get("fullName")
        if not full_name:
            continue
        existing = index.get(full_name)
        if existing is None or data.get("stop", 0) >= existing.get("stop", 0):
            index[full_name] = data
    return index


def _read_allure_log(allure_dir: Path, allure_item: dict[str, Any]) -> str:
    chunks: list[str] = []
    for attachment in allure_item.get("attachments", []):
        if attachment.get("type") == "text/plain" and attachment.get("source"):
            att_path = allure_dir / attachment["source"]
            if att_path.exists():
                text = att_path.read_text(encoding="utf-8", errors="replace").strip()
                if text:
                    chunks.append(text)
    return "\n".join(chunks)


def _find_latest_screenshot(screenshots_dir: Path, func_name: str) -> str:
    if not screenshots_dir.exists():
        return ""
    matches = sorted(
        screenshots_dir.glob(f"{func_name}_*.png"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return _encode_png_data_uri(matches[0]) if matches else ""


def _build_records_from_artifacts(
    junit_path: Path,
    allure_dir: Path,
    runtime_records: dict[str, dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], list[TestRecord]]:
    """Combine JUnit XML, Allure metadata, and optional runtime session records."""
    tree = ET.parse(junit_path)
    root = tree.getroot()
    found_suite = root.find("testsuite")
    suite = found_suite if found_suite is not None else root

    allure_index = _load_allure_index(allure_dir)
    runtime_by_func: dict[str, dict[str, Any]] = {}
    for nodeid, info in (runtime_records or {}).items():
        func = nodeid.split("::")[-1]
        runtime_by_func[func] = info

    records: list[TestRecord] = []
    for tc in suite.findall("testcase"):
        classname = tc.attrib.get("classname", "")
        func_name = tc.attrib.get("name", "")
        duration = float(tc.attrib.get("time", "0") or 0)

        failure_el = tc.find("failure")
        error_el = tc.find("error")
        skipped_el = tc.find("skipped")
        if failure_el is not None:
            status = "failed"
            err_msg = failure_el.attrib.get("message", "")
            err_detail = failure_el.text or ""
        elif error_el is not None:
            status = "error"
            err_msg = error_el.attrib.get("message", "")
            err_detail = error_el.text or ""
        elif skipped_el is not None:
            status = "skipped"
            err_msg = skipped_el.attrib.get("message", "")
            err_detail = skipped_el.text or ""
        else:
            status = "passed"
            err_msg = ""
            err_detail = ""

        allure_key = f"{classname}#{func_name}"
        allure_item = allure_index.get(allure_key, {})
        rt = runtime_by_func.get(func_name, {})

        labels = allure_item.get("labels", [])
        severity = rt.get("severity") or next(
            (lbl["value"] for lbl in labels if lbl.get("name") == "severity"),
            "normal",
        )
        feature = rt.get("feature") or next(
            (lbl["value"] for lbl in labels if lbl.get("name") == "feature"),
            _module_label(classname),
        )
        tags = rt.get("tags") or [
            lbl["value"] for lbl in labels if lbl.get("name") == "tag" and lbl.get("value")
        ]

        raw_name = rt.get("title") or allure_item.get("name") or ""
        tc_id = _extract_tc_id(raw_name or func_name)
        if raw_name and " - " in raw_name:
            title = raw_name.split(" - ", 1)[1].strip()
        elif raw_name and raw_name.upper() != tc_id:
            title = raw_name
        else:
            title = _humanize_function_name(func_name)

        log_output = rt.get("log_output") or _read_allure_log(allure_dir, allure_item)
        if not log_output:
            sys_err = tc.find("system-err")
            sys_out = tc.find("system-out")
            log_parts = [
                el.text.strip()
                for el in (sys_out, sys_err)
                if el is not None and el.text and el.text.strip()
            ]
            log_output = "\n".join(log_parts)

        screenshot_uri = rt.get("screenshot_data_uri") or ""
        if not screenshot_uri and status in {"failed", "error"}:
            screenshot_uri = _find_latest_screenshot(settings.screenshots_dir, func_name)

        trace_path = rt.get("trace_path") or ""
        if not trace_path and status in {"failed", "error"}:
            candidate_trace = settings.traces_dir / f"{func_name}_trace.zip"
            if candidate_trace.exists():
                trace_path = str(candidate_trace)

        records.append(
            TestRecord(
                tc_id=tc_id,
                title=title,
                function_name=func_name,
                classname=classname,
                module=_module_label(classname),
                feature=feature,
                status=status,
                duration=round(duration, 3),
                severity=severity.lower(),
                tags=sorted(set(tags)),
                error_message=err_msg.strip(),
                error_details=err_detail.strip(),
                log_output=log_output.strip(),
                screenshot_data_uri=screenshot_uri,
                trace_path=trace_path,
            )
        )

    raw_ts = suite.attrib.get("timestamp") or datetime.now().isoformat()
    try:
        formatted_ts = datetime.fromisoformat(raw_ts).strftime("%b %d, %Y • %I:%M:%S %p")
    except ValueError:
        formatted_ts = raw_ts

    meta = {
        "timestamp": formatted_ts,
        "total_duration": round(float(suite.attrib.get("time", "0") or 0), 2),
        "hostname": suite.attrib.get("hostname", platform.node()),
        "target_url": settings.base_url,
        "browser": settings.browser.capitalize(),
        "mode": "Headless" if settings.headless else "Headed",
        "python_version": platform.python_version(),
        "platform": f"{platform.system()} {platform.release()}",
    }
    return meta, records


def generate_html_report(
    output_path: Path | None = None,
    junit_path: Path | None = None,
    allure_dir: Path | None = None,
    runtime_records: dict[str, dict[str, Any]] | None = None,
    runtime_meta: dict[str, str] | None = None,
) -> Path | None:
    """Render a modern self-contained HTML dashboard from the latest test artifacts."""
    junit_file = junit_path or (settings.reports_dir / "junit_results.xml")
    if not junit_file.exists():
        return None

    allure_path = allure_dir or (settings.reports_dir / "allure-results")
    meta, records = _build_records_from_artifacts(
        junit_path=junit_file,
        allure_dir=allure_path,
        runtime_records=runtime_records,
    )
    if not records:
        return None

    if runtime_meta:
        meta.update({k: v for k, v in runtime_meta.items() if v})

    target_file = output_path or (settings.reports_dir / "pytest_report.html")
    target_file.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "meta": meta,
        "records": [asdict(r) for r in records],
    }
    payload_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    rendered = _HTML_TEMPLATE.replace("__REPORT_DATA_JSON__", payload_json)
    rendered = rendered.replace("__PAGE_TITLE__", html.escape("MoveOn Automation — Test Execution Report"))
    target_file.write_text(rendered, encoding="utf-8")
    return target_file


_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>__PAGE_TITLE__</title>
  <style>
    :root {
      --bg: #f4f7f6;
      --surface: #ffffff;
      --surface-alt: #f8faf9;
      --border: #e2e8e5;
      --text: #0f1f18;
      --text-muted: #5a6d64;
      --brand: #058c52;
      --brand-dark: #046c40;
      --brand-soft: #e7f6ee;
      --pass: #10b981;
      --pass-bg: #ecfdf5;
      --pass-text: #047857;
      --fail: #ef4444;
      --fail-bg: #fef2f2;
      --fail-text: #b91c1c;
      --skip: #f59e0b;
      --skip-bg: #fffbeb;
      --skip-text: #b45309;
      --info-bg: #eef2ff;
      --info-text: #3730a3;
      --shadow-sm: 0 1px 2px rgba(15, 31, 24, 0.05);
      --shadow-md: 0 6px 20px rgba(15, 31, 24, 0.06);
      --radius: 14px;
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --sans: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
    }

    [data-theme="dark"] {
      --bg: #0b1411;
      --surface: #111e19;
      --surface-alt: #162620;
      --border: #23382f;
      --text: #ecf3f0;
      --text-muted: #93aba0;
      --brand: #10b981;
      --brand-dark: #059669;
      --brand-soft: rgba(16, 185, 129, 0.14);
      --pass-bg: rgba(16, 185, 129, 0.14);
      --pass-text: #34d399;
      --fail-bg: rgba(239, 68, 68, 0.14);
      --fail-text: #f87171;
      --skip-bg: rgba(245, 158, 11, 0.14);
      --skip-text: #fbbf24;
      --info-bg: rgba(99, 102, 241, 0.16);
      --info-text: #a5b4fc;
      --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.25);
      --shadow-md: 0 8px 24px rgba(0, 0, 0, 0.35);
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: var(--sans);
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }

    .container {
      max-width: 1380px;
      margin: 0 auto;
      padding: 24px 20px 56px;
    }

    /* Top Banner */
    .hero {
      background: linear-gradient(135deg, #065f46 0%, #058c52 55%, #0ea572 100%);
      color: #ffffff;
      border-radius: 18px;
      padding: 24px 28px;
      box-shadow: var(--shadow-md);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 20px;
      margin-bottom: 22px;
    }
    .hero-brand {
      display: flex;
      align-items: center;
      gap: 14px;
    }
    .hero-logo {
      width: 48px;
      height: 48px;
      border-radius: 12px;
      background: rgba(255, 255, 255, 0.18);
      backdrop-filter: blur(8px);
      display: grid;
      place-items: center;
      font-weight: 800;
      font-size: 20px;
      letter-spacing: -0.5px;
      border: 1px solid rgba(255, 255, 255, 0.28);
    }
    .hero h1 {
      margin: 0;
      font-size: 22px;
      font-weight: 700;
      letter-spacing: -0.3px;
    }
    .hero-sub {
      margin: 4px 0 0;
      font-size: 13px;
      opacity: 0.9;
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }
    .hero-pill {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 10px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.16);
      font-size: 12px;
      font-weight: 500;
    }
    .hero-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .btn-ghost {
      border: 1px solid rgba(255, 255, 255, 0.32);
      background: rgba(255, 255, 255, 0.12);
      color: #ffffff;
      padding: 8px 14px;
      border-radius: 10px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: background 0.15s ease, transform 0.1s ease;
    }
    .btn-ghost:hover { background: rgba(255, 255, 255, 0.22); }
    .btn-ghost:active { transform: translateY(1px); }

    /* KPI Grid */
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 14px;
      margin-bottom: 20px;
    }
    @media (max-width: 1024px) { .kpi-grid { grid-template-columns: repeat(3, 1fr); } }
    @media (max-width: 640px) { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }

    .kpi-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 18px;
      box-shadow: var(--shadow-sm);
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      transition: transform 0.15s ease, border-color 0.15s ease;
    }
    .kpi-card.clickable { cursor: pointer; }
    .kpi-card.clickable:hover { transform: translateY(-2px); border-color: var(--brand); }
    .kpi-label {
      font-size: 12px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.5px;
      color: var(--text-muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .kpi-value {
      font-size: 30px;
      font-weight: 800;
      margin: 8px 0 4px;
      letter-spacing: -0.8px;
    }
    .kpi-foot {
      font-size: 12px;
      color: var(--text-muted);
    }
    .val-pass { color: var(--pass-text); }
    .val-fail { color: var(--fail-text); }
    .val-skip { color: var(--skip-text); }

    /* Analytics Row */
    .analytics-grid {
      display: grid;
      grid-template-columns: 320px 1fr;
      gap: 16px;
      margin-bottom: 20px;
    }
    @media (max-width: 960px) { .analytics-grid { grid-template-columns: 1fr; } }

    .panel {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px 20px;
      box-shadow: var(--shadow-sm);
    }
    .panel-title {
      font-size: 14px;
      font-weight: 700;
      margin: 0 0 14px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .panel-subtitle {
      font-size: 12px;
      font-weight: 500;
      color: var(--text-muted);
    }

    /* Donut */
    .donut-wrap {
      display: flex;
      align-items: center;
      gap: 20px;
    }
    .donut-svg-box {
      position: relative;
      width: 132px;
      height: 132px;
      flex-shrink: 0;
    }
    .donut-center {
      position: absolute;
      inset: 0;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
    }
    .donut-pct {
      font-size: 22px;
      font-weight: 800;
      letter-spacing: -0.5px;
    }
    .donut-cap {
      font-size: 11px;
      color: var(--text-muted);
      font-weight: 600;
    }
    .legend {
      display: flex;
      flex-direction: column;
      gap: 8px;
      flex: 1;
      font-size: 13px;
    }
    .legend-item {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .legend-left {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .dot {
      width: 10px;
      height: 10px;
      border-radius: 50%;
    }

    /* Module Grid */
    .module-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
      gap: 10px;
    }
    .mod-card {
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 11px 13px;
      cursor: pointer;
      transition: border-color 0.15s ease, background 0.15s ease;
    }
    .mod-card:hover, .mod-card.active {
      border-color: var(--brand);
      background: var(--brand-soft);
    }
    .mod-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      font-weight: 700;
      margin-bottom: 6px;
    }
    .mod-stats {
      font-size: 12px;
      color: var(--text-muted);
      display: flex;
      justify-content: space-between;
      margin-bottom: 6px;
    }
    .progress-track {
      height: 6px;
      background: var(--border);
      border-radius: 999px;
      overflow: hidden;
      display: flex;
    }
    .bar-pass { background: var(--pass); height: 100%; }
    .bar-fail { background: var(--fail); height: 100%; }
    .bar-skip { background: var(--skip); height: 100%; }

    /* Toolbar */
    .toolbar {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 14px 16px;
      margin-bottom: 14px;
      box-shadow: var(--shadow-sm);
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
      justify-content: space-between;
    }
    .filter-pills {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }
    .pill-btn {
      border: 1px solid var(--border);
      background: var(--surface-alt);
      color: var(--text);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s ease;
    }
    .pill-btn:hover { border-color: var(--brand); }
    .pill-btn.active {
      background: var(--brand);
      border-color: var(--brand);
      color: #ffffff;
    }
    .controls-right {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
      flex: 1;
      justify-content: flex-end;
    }
    .search-box {
      position: relative;
      min-width: 240px;
      flex: 1;
      max-width: 340px;
    }
    .search-box input {
      width: 100%;
      padding: 8px 12px 8px 34px;
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--surface-alt);
      color: var(--text);
      font-size: 13px;
      outline: none;
    }
    .search-box input:focus { border-color: var(--brand); }
    .search-icon {
      position: absolute;
      left: 11px;
      top: 50%;
      transform: translateY(-50%);
      color: var(--text-muted);
      font-size: 13px;
      pointer-events: none;
    }
    select.filter-select {
      padding: 8px 10px;
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--surface-alt);
      color: var(--text);
      font-size: 12.5px;
      font-weight: 500;
      outline: none;
      cursor: pointer;
    }
    .btn-subtle {
      border: 1px solid var(--border);
      background: var(--surface-alt);
      color: var(--text);
      padding: 7px 11px;
      border-radius: 9px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
    }
    .btn-subtle:hover { border-color: var(--brand); color: var(--brand); }

    /* Table */
    .table-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow-sm);
      overflow: hidden;
    }
    .table-meta {
      padding: 11px 16px;
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 12.5px;
      color: var(--text-muted);
      background: var(--surface-alt);
    }
    .table-wrap { overflow-x: auto; }
    table {
      width: 100%;
      border-collapse: collapse;
      text-align: left;
    }
    th {
      padding: 12px 14px;
      font-size: 11.5px;
      text-transform: uppercase;
      letter-spacing: 0.5px;
      color: var(--text-muted);
      border-bottom: 1px solid var(--border);
      background: var(--surface-alt);
      user-select: none;
      white-space: nowrap;
    }
    th.sortable { cursor: pointer; }
    th.sortable:hover { color: var(--brand); }
    td {
      padding: 12px 14px;
      border-bottom: 1px solid var(--border);
      font-size: 13.5px;
      vertical-align: middle;
    }
    tr.test-row {
      cursor: pointer;
      transition: background 0.12s ease;
    }
    tr.test-row:hover { background: var(--surface-alt); }
    tr.detail-row { display: none; background: var(--surface-alt); }
    tr.detail-row.open { display: table-row; }
    tr.detail-row td { padding: 0; }

    .badge {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.3px;
    }
    .badge-passed { background: var(--pass-bg); color: var(--pass-text); }
    .badge-failed, .badge-error { background: var(--fail-bg); color: var(--fail-text); }
    .badge-skipped { background: var(--skip-bg); color: var(--skip-text); }

    .sev-badge {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 6px;
      font-size: 11px;
      font-weight: 700;
      text-transform: capitalize;
    }
    .sev-blocker, .sev-critical { background: var(--fail-bg); color: var(--fail-text); }
    .sev-normal { background: var(--info-bg); color: var(--info-text); }
    .sev-minor { background: var(--surface-alt); color: var(--text-muted); border: 1px solid var(--border); }

    .tc-id {
      font-family: var(--mono);
      font-size: 12px;
      font-weight: 700;
      color: var(--brand);
      background: var(--brand-soft);
      padding: 3px 8px;
      border-radius: 6px;
      white-space: nowrap;
    }
    .test-title-main { font-weight: 600; color: var(--text); }
    .test-func {
      font-family: var(--mono);
      font-size: 11.5px;
      color: var(--text-muted);
      margin-top: 2px;
    }
    .tag-list {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
    }
    .tag {
      font-size: 11px;
      padding: 2px 7px;
      border-radius: 5px;
      background: var(--surface-alt);
      border: 1px solid var(--border);
      color: var(--text-muted);
    }
    .dur-wrap {
      display: flex;
      align-items: center;
      gap: 8px;
      min-width: 95px;
    }
    .dur-bar-bg {
      flex: 1;
      height: 5px;
      background: var(--border);
      border-radius: 999px;
      overflow: hidden;
    }
    .dur-bar-fill {
      height: 100%;
      background: var(--brand);
      border-radius: 999px;
    }
    .dur-text {
      font-family: var(--mono);
      font-size: 12px;
      color: var(--text-muted);
      width: 46px;
      text-align: right;
    }

    /* Drawer */
    .drawer {
      padding: 16px 22px 20px;
      border-top: 1px dashed var(--border);
    }
    .drawer-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
      gap: 16px;
    }
    .drawer-box {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 14px;
    }
    .drawer-box-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
      color: var(--text-muted);
      margin-bottom: 8px;
    }
    pre.log-pre {
      margin: 0;
      font-family: var(--mono);
      font-size: 11.5px;
      line-height: 1.5;
      white-space: pre-wrap;
      word-break: break-word;
      max-height: 260px;
      overflow-y: auto;
      color: var(--text);
    }
    .screenshot-thumb {
      max-width: 100%;
      max-height: 260px;
      border-radius: 8px;
      border: 1px solid var(--border);
      cursor: zoom-in;
      display: block;
    }

    /* Footer */
    .env-footer {
      margin-top: 22px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 20px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 14px;
      font-size: 12.5px;
      color: var(--text-muted);
    }

    /* Modal Lightbox */
    .lightbox {
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.82);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 24px;
      z-index: 9999;
    }
    .lightbox.open { display: flex; }
    .lightbox img {
      max-width: 95vw;
      max-height: 90vh;
      border-radius: 10px;
      box-shadow: 0 12px 40px rgba(0, 0, 0, 0.5);
    }

    .empty-state {
      padding: 40px 20px;
      text-align: center;
      color: var(--text-muted);
      font-size: 14px;
    }

    @media print {
      .hero-actions, .toolbar, .btn-subtle { display: none !important; }
      body { background: #ffffff; color: #000000; }
      .container { padding: 0; max-width: 100%; }
      .panel, .kpi-card, .table-card { box-shadow: none; }
    }
  </style>
</head>
<body>
  <div class="container">
    <header class="hero">
      <div class="hero-brand">
        <div class="hero-logo">M</div>
        <div>
          <h1>MoveOn Global — Automation Test Report</h1>
          <div class="hero-sub" id="heroMeta"></div>
        </div>
      </div>
      <div class="hero-actions">
        <button class="btn-ghost" id="toggleThemeBtn" title="Toggle Dark/Light Theme">Theme</button>
        <button class="btn-ghost" id="expandAllBtn">Expand All</button>
        <button class="btn-ghost" id="exportCsvBtn">Export CSV</button>
        <button class="btn-ghost" onclick="window.print()">Print / PDF</button>
      </div>
    </header>

    <section class="kpi-grid" id="kpiGrid"></section>

    <section class="analytics-grid">
      <div class="panel">
        <div class="panel-title">
          <span>Execution Health</span>
          <span class="panel-subtitle" id="healthSubtitle"></span>
        </div>
        <div class="donut-wrap">
          <div class="donut-svg-box" id="donutBox"></div>
          <div class="legend" id="donutLegend"></div>
        </div>
      </div>
      <div class="panel">
        <div class="panel-title">
          <span>Module Coverage Breakdown</span>
          <span class="panel-subtitle">Click a module to filter tests</span>
        </div>
        <div class="module-grid" id="moduleGrid"></div>
      </div>
    </section>

    <section class="toolbar">
      <div class="filter-pills" id="statusPills"></div>
      <div class="controls-right">
        <div class="search-box">
          <span class="search-icon">&#128269;</span>
          <input type="text" id="searchInput" placeholder="Search TC ID, title, function, log..." />
        </div>
        <select class="filter-select" id="moduleSelect">
          <option value="all">All Modules</option>
        </select>
        <select class="filter-select" id="severitySelect">
          <option value="all">All Severities</option>
          <option value="blocker">Blocker</option>
          <option value="critical">Critical</option>
          <option value="normal">Normal</option>
          <option value="minor">Minor</option>
        </select>
        <select class="filter-select" id="tagSelect">
          <option value="all">All Markers</option>
        </select>
        <button class="btn-subtle" id="resetFiltersBtn">Reset</button>
      </div>
    </section>

    <section class="table-card">
      <div class="table-meta">
        <span id="visibleCountLabel">Showing 0 tests</span>
        <span>Click any row to inspect logs, traces &amp; failure screenshots</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th class="sortable" data-sort="status">Status</th>
              <th class="sortable" data-sort="tc_id">Test Case</th>
              <th class="sortable" data-sort="module">Module</th>
              <th class="sortable" data-sort="severity">Severity</th>
              <th>Markers</th>
              <th class="sortable" data-sort="duration">Duration</th>
            </tr>
          </thead>
          <tbody id="tableBody"></tbody>
        </table>
      </div>
      <div class="empty-state" id="emptyState" style="display:none;">
        No tests match your active filters. Click <strong>Reset</strong> to view all tests.
      </div>
    </section>

    <footer class="env-footer" id="envFooter"></footer>
  </div>

  <div class="lightbox" id="lightbox" onclick="this.classList.remove('open')">
    <img id="lightboxImg" src="" alt="Failure Screenshot" />
  </div>

  <script>
    const REPORT_DATA = __REPORT_DATA_JSON__;
    const { meta, records } = REPORT_DATA;

    const state = {
      status: "all",
      module: "all",
      severity: "all",
      tag: "all",
      search: "",
      sortKey: "tc_id",
      sortDir: "asc",
      expanded: new Set(),
      allExpanded: false,
    };

    const SEV_RANK = { blocker: 0, critical: 1, normal: 2, minor: 3 };

    function escapeHtml(str) {
      return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    // Theme persistence
    const savedTheme = localStorage.getItem("moveon_report_theme");
    if (savedTheme === "dark") document.documentElement.setAttribute("data-theme", "dark");
    document.getElementById("toggleThemeBtn").addEventListener("click", () => {
      const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      localStorage.setItem("moveon_report_theme", next);
    });

    function initSummary() {
      const total = records.length;
      const passed = records.filter(r => r.status === "passed").length;
      const failed = records.filter(r => r.status === "failed" || r.status === "error").length;
      const skipped = records.filter(r => r.status === "skipped").length;
      const passRate = total ? ((passed / total) * 100).toFixed(1) : "0.0";
      const avgDur = total ? (records.reduce((s, r) => s + r.duration, 0) / total).toFixed(2) : "0.00";

      document.getElementById("heroMeta").innerHTML = [
        `<span class="hero-pill">Target: ${escapeHtml(meta.target_url)}</span>`,
        `<span class="hero-pill">${escapeHtml(meta.browser)} (${escapeHtml(meta.mode)})</span>`,
        `<span class="hero-pill">${escapeHtml(meta.timestamp)}</span>`,
      ].join("");

      document.getElementById("kpiGrid").innerHTML = `
        <div class="kpi-card clickable" onclick="setStatusFilter('all')">
          <div class="kpi-label">Total Executed</div>
          <div class="kpi-value">${total}</div>
          <div class="kpi-foot">Across 8 automation suites</div>
        </div>
        <div class="kpi-card clickable" onclick="setStatusFilter('passed')">
          <div class="kpi-label">Passed</div>
          <div class="kpi-value val-pass">${passed}</div>
          <div class="kpi-foot">${passRate}% pass rate</div>
        </div>
        <div class="kpi-card clickable" onclick="setStatusFilter('failed')">
          <div class="kpi-label">Failed / Errors</div>
          <div class="kpi-value val-fail">${failed}</div>
          <div class="kpi-foot">${failed === 0 ? "Zero defects detected" : "Click to inspect failures"}</div>
        </div>
        <div class="kpi-card clickable" onclick="setStatusFilter('skipped')">
          <div class="kpi-label">Skipped</div>
          <div class="kpi-value val-skip">${skipped}</div>
          <div class="kpi-foot">Conditional / deselected</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Total Duration</div>
          <div class="kpi-value">${meta.total_duration}s</div>
          <div class="kpi-foot">Avg ${avgDur}s per test</div>
        </div>
      `;

      // Donut Chart
      const r = 52;
      const circ = 2 * Math.PI * r;
      const pLen = total ? (passed / total) * circ : 0;
      const fLen = total ? (failed / total) * circ : 0;
      const sLen = total ? (skipped / total) * circ : 0;
      document.getElementById("healthSubtitle").textContent = `${passed}/${total} Passing`;
      document.getElementById("donutBox").innerHTML = `
        <svg viewBox="0 0 132 132" width="132" height="132">
          <circle cx="66" cy="66" r="${r}" fill="none" stroke="var(--border)" stroke-width="14" />
          <circle cx="66" cy="66" r="${r}" fill="none" stroke="var(--pass)" stroke-width="14"
            stroke-dasharray="${pLen} ${circ}" transform="rotate(-90 66 66)" />
          <circle cx="66" cy="66" r="${r}" fill="none" stroke="var(--fail)" stroke-width="14"
            stroke-dasharray="${fLen} ${circ}" stroke-dashoffset="-${pLen}" transform="rotate(-90 66 66)" />
          <circle cx="66" cy="66" r="${r}" fill="none" stroke="var(--skip)" stroke-width="14"
            stroke-dasharray="${sLen} ${circ}" stroke-dashoffset="-${pLen + fLen}" transform="rotate(-90 66 66)" />
        </svg>
        <div class="donut-center">
          <div class="donut-pct">${passRate}%</div>
          <div class="donut-cap">PASS RATE</div>
        </div>
      `;
      document.getElementById("donutLegend").innerHTML = `
        <div class="legend-item"><span class="legend-left"><span class="dot" style="background:var(--pass)"></span>Passed</span><strong>${passed}</strong></div>
        <div class="legend-item"><span class="legend-left"><span class="dot" style="background:var(--fail)"></span>Failed</span><strong>${failed}</strong></div>
        <div class="legend-item"><span class="legend-left"><span class="dot" style="background:var(--skip)"></span>Skipped</span><strong>${skipped}</strong></div>
      `;

      // Modules & Dropdowns
      const modulesMap = new Map();
      const allTags = new Set();
      records.forEach(rec => {
        if (!modulesMap.has(rec.module)) {
          modulesMap.set(rec.module, { name: rec.module, total: 0, pass: 0, fail: 0, skip: 0, dur: 0 });
        }
        const m = modulesMap.get(rec.module);
        m.total++;
        m.dur += rec.duration;
        if (rec.status === "passed") m.pass++;
        else if (rec.status === "skipped") m.skip++;
        else m.fail++;
        rec.tags.forEach(t => allTags.add(t));
      });

      const modSelect = document.getElementById("moduleSelect");
      const modGrid = document.getElementById("moduleGrid");
      modGrid.innerHTML = "";
      modulesMap.forEach(m => {
        const opt = document.createElement("option");
        opt.value = m.name;
        opt.textContent = `${m.name} (${m.total})`;
        modSelect.appendChild(opt);

        const pPct = (m.pass / m.total) * 100;
        const fPct = (m.fail / m.total) * 100;
        const sPct = (m.skip / m.total) * 100;
        const card = document.createElement("div");
        card.className = "mod-card";
        card.dataset.module = m.name;
        card.innerHTML = `
          <div class="mod-top">
            <span>${escapeHtml(m.name)}</span>
            <span>${m.pass}/${m.total}</span>
          </div>
          <div class="mod-stats">
            <span>${((m.pass / m.total) * 100).toFixed(0)}% pass</span>
            <span>${m.dur.toFixed(1)}s</span>
          </div>
          <div class="progress-track">
            <div class="bar-pass" style="width:${pPct}%"></div>
            <div class="bar-fail" style="width:${fPct}%"></div>
            <div class="bar-skip" style="width:${sPct}%"></div>
          </div>
        `;
        card.addEventListener("click", () => {
          state.module = state.module === m.name ? "all" : m.name;
          modSelect.value = state.module;
          render();
        });
        modGrid.appendChild(card);
      });

      const tagSelect = document.getElementById("tagSelect");
      Array.from(allTags).sort().forEach(tag => {
        const opt = document.createElement("option");
        opt.value = tag;
        opt.textContent = `@${tag}`;
        tagSelect.appendChild(opt);
      });

      // Status Pills
      document.getElementById("statusPills").innerHTML = [
        ["all", `All (${total})`],
        ["passed", `Passed (${passed})`],
        ["failed", `Failed (${failed})`],
        ["skipped", `Skipped (${skipped})`],
      ].map(([k, lbl]) => `<button class="pill-btn ${state.status === k ? "active" : ""}" data-status="${k}">${lbl}</button>`).join("");

      document.getElementById("statusPills").addEventListener("click", (e) => {
        const btn = e.target.closest("[data-status]");
        if (btn) setStatusFilter(btn.dataset.status);
      });

      document.getElementById("envFooter").innerHTML = `
        <div><strong>Author:</strong> Saif Al Saad • Software Engineering (STQA) • Daffodil International University</div>
        <div><strong>Environment:</strong> Python ${escapeHtml(meta.python_version)} • ${escapeHtml(meta.platform)} • Host ${escapeHtml(meta.hostname)}</div>
      `;
    }

    function setStatusFilter(status) {
      state.status = status;
      render();
    }

    function getFilteredRecords() {
      const q = state.search.trim().toLowerCase();
      return records.filter(r => {
        if (state.status !== "all") {
          if (state.status === "failed" && !(r.status === "failed" || r.status === "error")) return false;
          if (state.status !== "failed" && r.status !== state.status) return false;
        }
        if (state.module !== "all" && r.module !== state.module) return false;
        if (state.severity !== "all" && r.severity !== state.severity) return false;
        if (state.tag !== "all" && !r.tags.includes(state.tag)) return false;
        if (q) {
          const hay = `${r.tc_id} ${r.title} ${r.function_name} ${r.module} ${r.feature} ${r.error_message} ${r.log_output}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      }).sort((a, b) => {
        let cmp = 0;
        if (state.sortKey === "duration") cmp = a.duration - b.duration;
        else if (state.sortKey === "severity") cmp = (SEV_RANK[a.severity] ?? 9) - (SEV_RANK[b.severity] ?? 9);
        else cmp = String(a[state.sortKey]).localeCompare(String(b[state.sortKey]));
        return state.sortDir === "asc" ? cmp : -cmp;
      });
    }

    function render() {
      document.querySelectorAll(".pill-btn").forEach(b => b.classList.toggle("active", b.dataset.status === state.status));
      document.querySelectorAll(".mod-card").forEach(c => c.classList.toggle("active", c.dataset.module === state.module));

      const filtered = getFilteredRecords();
      const maxDur = Math.max(...records.map(r => r.duration), 1);
      document.getElementById("visibleCountLabel").textContent = `Showing ${filtered.length} of ${records.length} test cases`;

      const tbody = document.getElementById("tableBody");
      const emptyEl = document.getElementById("emptyState");
      if (!filtered.length) {
        tbody.innerHTML = "";
        emptyEl.style.display = "block";
        return;
      }
      emptyEl.style.display = "none";

      tbody.innerHTML = filtered.map(r => {
        const isOpen = state.expanded.has(r.function_name);
        const durPct = Math.max(6, Math.min(100, (r.duration / maxDur) * 100));
        const tagsHtml = r.tags.map(t => `<span class="tag">${escapeHtml(t)}</span>`).join("");

        const errorBox = (r.error_message || r.error_details) ? `
          <div class="drawer-box">
            <div class="drawer-box-head">
              <span>Failure Details</span>
              <button class="btn-subtle" onclick="copyText(event, this)">Copy Error</button>
            </div>
            <pre class="log-pre">${escapeHtml(r.error_details || r.error_message)}</pre>
          </div>` : "";

        const logBox = `
          <div class="drawer-box">
            <div class="drawer-box-head">
              <span>Execution Logs</span>
              <button class="btn-subtle" onclick="copyText(event, this)">Copy Logs</button>
            </div>
            <pre class="log-pre">${escapeHtml(r.log_output || "No log output captured for this test.")}</pre>
          </div>`;

        const screenBox = r.screenshot_data_uri ? `
          <div class="drawer-box">
            <div class="drawer-box-head">
              <span>Failure Screenshot (Click to Zoom)</span>
              ${r.trace_path ? `<span style="font-size:11px;font-weight:500;">Trace: ${escapeHtml(r.trace_path.split(/[\\\\/]/).pop())}</span>` : ""}
            </div>
            <img class="screenshot-thumb" src="${r.screenshot_data_uri}" alt="Failure Screenshot"
              onclick="openLightbox(event, '${r.screenshot_data_uri}')" />
          </div>` : "";

        return `
          <tr class="test-row" onclick="toggleRow('${escapeHtml(r.function_name)}')">
            <td><span class="badge badge-${escapeHtml(r.status)}">${escapeHtml(r.status)}</span></td>
            <td>
              <div style="display:flex;align-items:flex-start;gap:10px;">
                <span class="tc-id">${escapeHtml(r.tc_id)}</span>
                <div>
                  <div class="test-title-main">${escapeHtml(r.title)}</div>
                  <div class="test-func">${escapeHtml(r.classname)}.${escapeHtml(r.function_name)}</div>
                </div>
              </div>
            </td>
            <td>${escapeHtml(r.module)}</td>
            <td><span class="sev-badge sev-${escapeHtml(r.severity)}">${escapeHtml(r.severity)}</span></td>
            <td><div class="tag-list">${tagsHtml}</div></td>
            <td>
              <div class="dur-wrap">
                <div class="dur-bar-bg"><div class="dur-bar-fill" style="width:${durPct}%"></div></div>
                <span class="dur-text">${r.duration.toFixed(2)}s</span>
              </div>
            </td>
          </tr>
          <tr class="detail-row ${isOpen ? "open" : ""}" id="detail-${escapeHtml(r.function_name)}">
            <td colspan="6">
              <div class="drawer">
                <div class="drawer-grid">
                  ${errorBox}
                  ${logBox}
                  ${screenBox}
                </div>
              </div>
            </td>
          </tr>
        `;
      }).join("");
    }

    function toggleRow(funcName) {
      if (state.expanded.has(funcName)) state.expanded.delete(funcName);
      else state.expanded.add(funcName);
      render();
    }

    function openLightbox(e, src) {
      e.stopPropagation();
      document.getElementById("lightboxImg").src = src;
      document.getElementById("lightbox").classList.add("open");
    }

    function copyText(e, btn) {
      e.stopPropagation();
      const pre = btn.closest(".drawer-box").querySelector("pre");
      navigator.clipboard.writeText(pre.textContent).then(() => {
        const orig = btn.textContent;
        btn.textContent = "Copied!";
        setTimeout(() => (btn.textContent = orig), 1200);
      });
    }

    // Event bindings
    document.getElementById("searchInput").addEventListener("input", (e) => {
      state.search = e.target.value;
      render();
    });
    document.getElementById("moduleSelect").addEventListener("change", (e) => {
      state.module = e.target.value;
      render();
    });
    document.getElementById("severitySelect").addEventListener("change", (e) => {
      state.severity = e.target.value;
      render();
    });
    document.getElementById("tagSelect").addEventListener("change", (e) => {
      state.tag = e.target.value;
      render();
    });
    document.getElementById("resetFiltersBtn").addEventListener("click", () => {
      state.status = "all";
      state.module = "all";
      state.severity = "all";
      state.tag = "all";
      state.search = "";
      document.getElementById("searchInput").value = "";
      document.getElementById("moduleSelect").value = "all";
      document.getElementById("severitySelect").value = "all";
      document.getElementById("tagSelect").value = "all";
      render();
    });

    document.querySelectorAll("th.sortable").forEach(th => {
      th.addEventListener("click", () => {
        const key = th.dataset.sort;
        if (state.sortKey === key) state.sortDir = state.sortDir === "asc" ? "desc" : "asc";
        else { state.sortKey = key; state.sortDir = "asc"; }
        render();
      });
    });

    document.getElementById("expandAllBtn").addEventListener("click", (e) => {
      const filtered = getFilteredRecords();
      state.allExpanded = !state.allExpanded;
      if (state.allExpanded) filtered.forEach(r => state.expanded.add(r.function_name));
      else state.expanded.clear();
      e.target.textContent = state.allExpanded ? "Collapse All" : "Expand All";
      render();
    });

    document.getElementById("exportCsvBtn").addEventListener("click", () => {
      const rows = getFilteredRecords();
      const headers = ["TC_ID", "Title", "Module", "Status", "Severity", "Duration_s", "Markers", "Function"];
      const csvLines = [headers.join(",")].concat(
        rows.map(r => [
          r.tc_id,
          `"${r.title.replace(/"/g, '""')}"`,
          `"${r.module}"`,
          r.status,
          r.severity,
          r.duration,
          `"${r.tags.join("; ")}"`,
          `${r.classname}.${r.function_name}`,
        ].join(","))
      );
      const blob = new Blob([csvLines.join("\\n")], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "moveon_test_report.csv";
      a.click();
      URL.revokeObjectURL(url);
    });

    initSummary();
    render();
  </script>
</body>
</html>
"""


if __name__ == "__main__":
    out = generate_html_report()
    if out:
        print(f"Generated interactive HTML report: {out}")
    else:
        print("No junit_results.xml found to generate HTML report.")
