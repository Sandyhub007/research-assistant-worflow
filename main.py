from __future__ import annotations

import argparse

from diagram_generator import generate_research_diagrams
from html_preview import export_html_preview
from pdf_exporter import export_research_pdf
from research_assistant import run_workflow


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a simple research assistant agentic workflow.")
    parser.add_argument("topic", help="Research topic to investigate")
    parser.add_argument(
        "--source-mode",
        choices=["auto", "apify", "demo"],
        default="auto",
        help="Use Apify, demo sources, or Apify with demo fallback",
    )
    parser.add_argument(
        "--max-sources",
        type=int,
        default=5,
        help="Maximum number of source URLs or demo notes to use",
    )
    parser.add_argument(
        "--output",
        default="research_output.pdf",
        help="PDF file path for the saved research summary",
    )
    args = parser.parse_args()

    result = run_workflow(args.topic, source_mode=args.source_mode, max_sources=args.max_sources)
    generate_research_diagrams(result)
    pdf_path = export_research_pdf(result, args.output)
    preview_path = export_html_preview(result, "outputs/report_preview.html")

    print(result.final_answer)
    print(f"\nSaved PDF to: {pdf_path}")
    print(f"Saved browser preview to: {preview_path}")
    if result.diagram_paths:
        print("Generated diagrams:")
        for diagram_path in result.diagram_paths:
            print(f"- {diagram_path}")


if __name__ == "__main__":
    main()
