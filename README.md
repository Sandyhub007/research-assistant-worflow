# Detailed Research Assistant Agentic Workflow

This project is a beginner-friendly research assistant that demonstrates an agentic workflow:

1. Accept a research topic.
2. Generate a detailed research plan.
3. Gather source notes with Apify when configured, or demo notes when offline.
4. Organize findings into a detailed report.
5. Critique reliability.
6. Generate topic/workflow/evidence diagrams.
7. Export a diagram-rich PDF.

## Setup

```bash
pip install -r requirements.txt
```

Graphviz is also required for diagrams. This machine already has the `dot` command available.

To use live Apify scraping, set an API token:

```bash
export APIFY_TOKEN="your_token_here"
```

Without `APIFY_TOKEN`, `--source-mode auto` uses demo fallback sources so the workflow still runs.

## Run It

Demo/fallback report:

```bash
python3 main.py "impact of AI on education" --source-mode demo --output outputs/demo_report.pdf
```

Apify when available, demo fallback otherwise:

```bash
python3 main.py "impact of AI on education" --output outputs/ai_education_report.pdf
```

Require Apify:

```bash
python3 main.py "impact of AI on education" --source-mode apify --max-sources 5 --output outputs/live_report.pdf
```

## Run Tests

```bash
python3 -m unittest
```

## Architecture

The workflow stays small enough to learn from:

- `create_research_plan` creates detailed sub-questions and search queries.
- `gather_source_notes` uses Apify search/crawl when possible and demo notes otherwise.
- `summarize_findings` builds structured report sections from source notes.
- `critique_summary` checks weak evidence, missing sources, and report completeness.
- `generate_research_diagrams` creates Graphviz PNG diagrams.
- `export_research_pdf` creates the final PDF with sections and diagrams.

The important agentic idea is shared state. Each step receives a `ResearchState`, adds useful information, and passes it forward.

## What This Teaches

- Planning before acting gives the agent a research strategy.
- Source gathering should be separate from writing.
- Fallback modes make tools easier to learn and test.
- Diagrams help explain both the research topic and the agent workflow.
- A critique step makes uncertainty visible.
- Tests verify the workflow end to end instead of only checking one function.

