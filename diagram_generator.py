from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from research_assistant import ResearchState


def generate_research_diagrams(state: ResearchState, output_dir: str | Path = "outputs/diagrams") -> list[Path]:
    """Generate PNG diagrams that explain the report and workflow."""

    if not shutil.which("dot"):
        return []

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    diagrams = {
        "workflow_architecture": _workflow_dot(state.topic),
        "topic_hierarchy": _topic_hierarchy_dot(state.topic),
        "evidence_map": _evidence_map_dot(state),
    }

    paths: list[Path] = []
    for name, dot_source in diagrams.items():
        dot_path = directory / f"{name}.dot"
        png_path = directory / f"{name}.png"
        dot_path.write_text(dot_source, encoding="utf-8")
        subprocess.run(
            ["dot", "-Tpng", str(dot_path), "-o", str(png_path)],
            check=True,
            capture_output=True,
            text=True,
        )
        paths.append(png_path)

    state.diagram_paths = [str(path) for path in paths]
    return paths


def _workflow_dot(topic: str) -> str:
    return f"""
digraph G {{
  graph [rankdir=LR, bgcolor="white", pad="0.3"];
  node [shape=box, style="rounded,filled", fillcolor="#EEF5FF", color="#3B6EA8", fontname="Helvetica"];
  edge [color="#3B6EA8", fontname="Helvetica"];
  topic [label="Research Topic\\n{_escape(topic)}"];
  plan [label="Detailed Plan"];
  search [label="Search Queries"];
  scrape [label="Apify Scrape\\nor Demo Notes"];
  synthesize [label="Rule-Based\\nSynthesis"];
  critique [label="Reliability\\nCritique"];
  pdf [label="Diagram-Rich\\nPDF Report"];
  topic -> plan -> search -> scrape -> synthesize -> critique -> pdf;
}}
""".strip()


def _topic_hierarchy_dot(topic: str) -> str:
    return f"""
digraph G {{
  graph [rankdir=TB, bgcolor="white", pad="0.3"];
  node [shape=box, style="rounded,filled", fillcolor="#F7F4EA", color="#9A6B2F", fontname="Helvetica"];
  edge [color="#9A6B2F"];
  topic [label="{_escape(topic)}", fillcolor="#F0E2C0"];
  meaning [label="Meaning and\\nDefinitions"];
  context [label="Context and\\nStakeholders"];
  examples [label="Examples and\\nUse Cases"];
  risks [label="Risks and\\nLimitations"];
  research [label="Research\\nOpportunities"];
  evidence [label="Evidence and\\nSources"];
  topic -> meaning;
  topic -> context;
  topic -> examples;
  topic -> risks;
  topic -> research;
  topic -> evidence;
}}
""".strip()


def _evidence_map_dot(state: ResearchState) -> str:
    source_nodes = []
    source_edges = []
    for index, note in enumerate(state.notes[:5], start=1):
        node_id = f"s{index}"
        source_nodes.append(
            f'{node_id} [label="{_escape(note.title)}\\nReliability {note.reliability}/5", fillcolor="#EAF7EF", color="#3D8B57"];'
        )
        source_edges.append(f"{node_id} -> findings;")

    return f"""
digraph G {{
  graph [rankdir=LR, bgcolor="white", pad="0.3"];
  node [shape=box, style="rounded,filled", fontname="Helvetica"];
  edge [color="#52616B"];
  {chr(10).join(source_nodes)}
  findings [label="Key Findings", fillcolor="#EEF5FF", color="#3B6EA8"];
  critique [label="Reliability\\nCritique", fillcolor="#FFF4E6", color="#C77600"];
  report [label="Final Report", fillcolor="#F3E8FF", color="#7E4BB5"];
  {chr(10).join(source_edges)}
  findings -> critique -> report;
}}
""".strip()


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")

