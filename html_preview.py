from __future__ import annotations

import base64
from pathlib import Path

from research_assistant import ResearchState


def export_html_preview(state: ResearchState, output_path: str | Path) -> Path:
    """Create a browser-friendly preview of the report and diagrams."""

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    sections = []
    for section in state.report_sections:
        bullets = "".join(f"<li>{_escape(item)}</li>" for item in section.bullets)
        paragraphs = "".join(f"<p>{_escape(item)}</p>" for item in section.paragraphs)
        sections.append(f"<section><h2>{_escape(section.title)}</h2>{paragraphs}<ul>{bullets}</ul></section>")

    diagrams = []
    for diagram_path in state.diagram_paths:
        path_obj = Path(diagram_path)
        if not path_obj.exists():
            continue
        encoded = base64.b64encode(path_obj.read_bytes()).decode("ascii")
        diagrams.append(
            f"<figure><img src=\"data:image/png;base64,{encoded}\" alt=\"{_escape(path_obj.stem)}\"><figcaption>{_escape(path_obj.stem.replace('_', ' ').title())}</figcaption></figure>"
        )

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Detailed Research Report: {_escape(state.topic)}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 40px auto; max-width: 980px; line-height: 1.55; color: #1f2933; }}
    h1 {{ font-size: 34px; margin-bottom: 8px; }}
    h2 {{ border-top: 1px solid #d7dde5; padding-top: 20px; margin-top: 28px; }}
    .status {{ color: #52616b; }}
    figure {{ margin: 24px 0; padding: 14px; border: 1px solid #d7dde5; }}
    img {{ max-width: 100%; height: auto; display: block; margin: 0 auto; }}
    figcaption {{ text-align: center; color: #52616b; margin-top: 8px; }}
  </style>
</head>
<body>
  <h1>Detailed Research Report: {_escape(state.topic)}</h1>
  <p class="status">Source status: {_escape(state.source_status)}</p>
  <h2>Diagram Gallery</h2>
  {''.join(diagrams)}
  {''.join(sections)}
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")
    return path


def _escape(value: str) -> str:
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )

