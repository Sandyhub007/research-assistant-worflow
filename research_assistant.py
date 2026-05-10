from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Callable, Literal


SourceMode = Literal["auto", "apify", "demo"]


@dataclass
class SourceNote:
    """A useful source note gathered by the research workflow."""

    title: str
    url: str
    detail: str
    source_type: str
    reliability: int
    extracted_points: list[str] = field(default_factory=list)


@dataclass
class ReportSection:
    """A named section in the final research report."""

    title: str
    paragraphs: list[str] = field(default_factory=list)
    bullets: list[str] = field(default_factory=list)


@dataclass
class ResearchState:
    """Shared memory passed from one workflow step to the next."""

    topic: str
    source_mode: SourceMode = "auto"
    max_sources: int = 5
    search_queries: list[str] = field(default_factory=list)
    source_urls: list[str] = field(default_factory=list)
    plan: list[str] = field(default_factory=list)
    notes: list[SourceNote] = field(default_factory=list)
    report_sections: list[ReportSection] = field(default_factory=list)
    critique: list[str] = field(default_factory=list)
    diagram_paths: list[str] = field(default_factory=list)
    final_answer: str = ""
    source_status: str = "not started"
    draft_summary: str = ""
    final_pdf_path: str = ""


ResearchStep = Callable[[ResearchState], ResearchState]


def create_research_plan(state: ResearchState) -> ResearchState:
    """Agent step 1: turn a topic into a detailed research plan."""

    topic = state.topic
    state.search_queries = [
        f"{topic} overview meaning context",
        f"{topic} examples case studies applications",
        f"{topic} risks limitations challenges",
        f"{topic} future research opportunities investment areas",
        f"{topic} architecture framework ecosystem",
    ]
    state.plan = [
        f"Clarify the research question: what does '{topic}' mean, why does it matter, and who is affected?",
        "Map the topic into sub-questions: definitions, history/context, examples, benefits, risks, open questions, and investment areas.",
        "Gather sources from multiple angles using focused web queries and keep the strongest unique URLs.",
        "Extract reusable source notes: title, URL, description, useful claims, and a simple reliability score.",
        "Organize the evidence into sections so the report is readable instead of being a raw list of links.",
        "Build diagrams that explain the research workflow, the topic hierarchy, and how sources support claims.",
        "Critique the draft for weak evidence, missing perspectives, unsupported claims, and lack of caveats.",
        "Produce a final PDF report with sections, examples, diagrams, source links, and next research directions.",
    ]
    return state


def gather_source_notes(state: ResearchState) -> ResearchState:
    """Agent step 2: gather context from Apify or deterministic demo notes."""

    if state.source_mode not in {"auto", "apify", "demo"}:
        raise ValueError("source_mode must be one of: auto, apify, demo")

    if state.max_sources < 1:
        raise ValueError("max_sources must be at least 1")

    if state.source_mode == "demo":
        return _gather_demo_source_notes(state, "demo mode selected")

    token = os.getenv("APIFY_TOKEN")
    if not token:
        if state.source_mode == "apify":
            raise RuntimeError("APIFY_TOKEN is required when --source-mode apify is used.")
        return _gather_demo_source_notes(state, "APIFY_TOKEN not set; using demo fallback")

    try:
        return _gather_apify_source_notes(state, token)
    except Exception as exc:
        if state.source_mode == "apify":
            raise RuntimeError(f"Apify gathering failed: {exc}") from exc
        return _gather_demo_source_notes(state, f"Apify failed; using demo fallback: {exc}")


def summarize_findings(state: ResearchState) -> ResearchState:
    """Agent step 3: turn notes into structured report sections."""

    topic = state.topic
    examples = _example_bullets(topic)
    investment_areas = _investment_bullets(topic)
    source_bullets = [
        f"{note.title}: {note.detail} Source: {note.url}" for note in state.notes[: state.max_sources]
    ]
    key_points = _collect_key_points(state.notes)

    state.report_sections = [
        ReportSection(
            title="Executive Summary",
            paragraphs=[
                f"This report examines {topic} by combining context, meaning, examples, source-backed findings, risks, and future research opportunities.",
                f"The workflow used {state.source_status}. The result should be read as a structured research brief: useful for orientation, planning deeper research, and deciding where to investigate next.",
            ],
            bullets=[
                f"Main question: What does {topic} mean, how is it used, and where are the strongest research opportunities?",
                "Method: plan the research, gather source notes, organize evidence, critique reliability, then export a diagram-rich PDF.",
                "Reliability posture: separate stronger claims from uncertain areas and preserve source URLs for follow-up.",
            ],
        ),
        ReportSection(
            title="Detailed Research Plan",
            paragraphs=[
                "The research plan is intentionally explicit so a beginner can see the agentic workflow rather than only the final answer.",
                "Each step narrows uncertainty: planning defines the work, gathering brings in context, synthesis organizes it, critique checks reliability, and the final report communicates the result.",
            ],
            bullets=state.plan,
        ),
        ReportSection(
            title="Context and Meaning",
            paragraphs=[
                f"In plain language, {topic} is best approached as a connected set of ideas rather than a single isolated definition.",
                f"A useful contextual reading asks what problem {topic} addresses, which people or systems are involved, what tradeoffs appear, and how the topic is changing over time.",
                "Context matters because a term can mean different things in academic research, industry practice, policy discussions, and everyday use.",
            ],
            bullets=[
                "Define the core term before judging whether a claim is strong.",
                "Identify the stakeholders who benefit from, build, regulate, study, or are affected by the topic.",
                "Separate current practice from long-term speculation.",
            ],
        ),
        ReportSection(
            title="Core Concepts and Definitions",
            paragraphs=[
                f"The core concepts around {topic} can be organized into definitions, mechanisms, applications, constraints, and evaluation criteria.",
                "A good report should define vocabulary early because unclear terms often create exaggerated claims.",
            ],
            bullets=[
                f"Definition: explain what {topic} means in one or two precise sentences.",
                "Mechanism: describe how it works or how it influences the surrounding system.",
                "Application: show where it appears in real situations.",
                "Evaluation: decide what evidence would prove progress or failure.",
            ],
        ),
        ReportSection(
            title="Examples and Use Cases",
            paragraphs=[
                f"Examples make {topic} easier to evaluate because they convert abstract claims into observable situations.",
                "The examples below are templates that should be replaced or enriched with domain-specific examples as more sources are gathered.",
            ],
            bullets=examples,
        ),
        ReportSection(
            title="Key Findings From Sources",
            paragraphs=[
                "The workflow collected and normalized source notes into concise findings. Strong reports should preserve source links so every claim can be checked.",
                "When live Apify scraping is enabled, this section is populated from search results and crawled page text. In demo mode, it uses clearly labeled placeholder-style source notes.",
            ],
            bullets=source_bullets + key_points,
        ),
        ReportSection(
            title="Benefits, Risks, Limitations, and Open Questions",
            paragraphs=[
                f"The value of {topic} depends on the relationship between benefits, constraints, and evidence quality.",
                "A reliable answer should avoid only listing benefits; it should also explain what can go wrong and what remains uncertain.",
            ],
            bullets=[
                f"Potential benefit: {topic} may create new capabilities, efficiencies, explanations, or decision-making frameworks.",
                "Potential risk: weak evidence, overgeneralization, implementation complexity, bias, cost, governance, or measurement problems.",
                "Limitation: source quality varies, and early research may not generalize across contexts.",
                f"Open question: what evidence would show that {topic} produces durable results rather than short-term interest?",
            ],
        ),
        ReportSection(
            title="Areas Worth Investing in for Further Research",
            paragraphs=[
                "Research investment areas are places where additional reading, experiments, interviews, or data collection would most improve confidence.",
                "The strongest opportunities usually combine high uncertainty with high practical value.",
            ],
            bullets=investment_areas,
        ),
        ReportSection(
            title="Reliability Critique",
            paragraphs=[
                "This section is the workflow's self-check. It makes reliability visible instead of hiding uncertainty in polished prose.",
            ],
            bullets=state.critique or ["Reliability critique will be added in the next workflow step."],
        ),
        ReportSection(
            title="Final Synthesis and Next Research Steps",
            paragraphs=[
                f"The best current synthesis is that {topic} should be studied through meaning, context, examples, evidence, risk, and future opportunities together.",
                "The next iteration should strengthen the report with more specific sources, named case studies, quantitative evidence where available, and expert or primary-source perspectives.",
            ],
            bullets=[
                "Validate the most important claims against primary or authoritative sources.",
                "Compare at least two opposing viewpoints before making recommendations.",
                "Turn each investment area into a focused research question with acceptance criteria.",
                "Update the evidence map when better sources replace weaker ones.",
            ],
        ),
        ReportSection(
            title="Source List",
            paragraphs=["These are the source notes used by the report generator."],
            bullets=[f"{note.title} ({note.source_type}, reliability {note.reliability}/5): {note.url}" for note in state.notes],
        ),
    ]

    state.draft_summary = _sections_to_markdown(state)
    return state


def critique_summary(state: ResearchState) -> ResearchState:
    """Agent step 4: check the draft for reliability issues."""

    critique: list[str] = []

    if len(state.notes) < 3:
        critique.append("The report uses too few sources; gather at least three perspectives.")

    live_sources = [note for note in state.notes if note.source_type != "demo"]
    if state.source_mode != "demo" and not live_sources:
        critique.append("No live scraped sources were used; treat conclusions as a demo until Apify is configured.")

    low_reliability = [note.title for note in state.notes if note.reliability < 3]
    if low_reliability:
        critique.append(f"Some notes have weak reliability scores: {', '.join(low_reliability)}.")

    if not state.source_urls:
        critique.append("No source URLs were captured, so claims are harder to verify.")

    required_sections = {
        "Context and Meaning",
        "Examples and Use Cases",
        "Areas Worth Investing in for Further Research",
        "Source List",
    }
    existing_sections = {section.title for section in state.report_sections}
    missing_sections = sorted(required_sections - existing_sections)
    if missing_sections:
        critique.append(f"Missing important report sections: {', '.join(missing_sections)}.")

    if not critique:
        critique.append("No major reliability problems found; still verify important claims with primary sources.")

    state.critique = critique
    _replace_section(
        state,
        ReportSection(
            title="Reliability Critique",
            paragraphs=["This section is the workflow's self-check. It makes reliability visible instead of hiding uncertainty in polished prose."],
            bullets=critique,
        ),
    )
    return state


def produce_final_answer(state: ResearchState) -> ResearchState:
    """Agent step 5: produce the final Markdown-like report."""

    state.final_answer = _sections_to_markdown(state)
    return state


def run_workflow(topic: str, source_mode: SourceMode = "auto", max_sources: int = 5) -> ResearchState:
    """Run every agent step in order."""

    clean_topic = topic.strip()
    if not clean_topic:
        raise ValueError("Please provide a non-empty research topic.")

    state = ResearchState(topic=clean_topic, source_mode=source_mode, max_sources=max_sources)
    steps: list[ResearchStep] = [
        create_research_plan,
        gather_source_notes,
        summarize_findings,
        critique_summary,
        produce_final_answer,
    ]

    for step in steps:
        state = step(state)

    return state


def _gather_demo_source_notes(state: ResearchState, status: str) -> ResearchState:
    topic = state.topic
    state.source_status = status
    demo_urls = [
        "demo://background-overview",
        "demo://examples-and-applications",
        "demo://risks-and-limitations",
        "demo://future-research",
        "demo://architecture-and-systems",
    ]
    state.source_urls = demo_urls[: state.max_sources]
    state.notes = [
        SourceNote(
            title="Background overview",
            url=demo_urls[0],
            detail=f"{topic} should be introduced by defining the problem, stakeholders, historical context, and why the topic matters now.",
            source_type="demo",
            reliability=3,
            extracted_points=[
                "Start with the problem and stakeholders.",
                "Connect the topic to current social, technical, or business context.",
            ],
        ),
        SourceNote(
            title="Examples and applications",
            url=demo_urls[1],
            detail=f"Examples of {topic} should show practical settings, expected outcomes, and tradeoffs that appear during adoption.",
            source_type="demo",
            reliability=3,
            extracted_points=[
                "Examples help test whether a definition is useful.",
                "Applications should include both benefits and constraints.",
            ],
        ),
        SourceNote(
            title="Risks and limitations",
            url=demo_urls[2],
            detail=f"Claims about {topic} need caution when evidence is incomplete, outdated, too general, or based on a narrow population.",
            source_type="demo",
            reliability=4,
            extracted_points=[
                "Identify weak evidence before writing strong conclusions.",
                "Separate possible harms from proven harms.",
            ],
        ),
        SourceNote(
            title="Future research opportunities",
            url=demo_urls[3],
            detail=f"High-value research on {topic} should focus on unresolved questions, measurable outcomes, and areas where better evidence would change decisions.",
            source_type="demo",
            reliability=3,
            extracted_points=[
                "Prioritize questions with practical value and uncertainty.",
                "Define what evidence would change the recommendation.",
            ],
        ),
        SourceNote(
            title="Architecture and ecosystem",
            url=demo_urls[4],
            detail=f"A systems view of {topic} should show inputs, actors, processes, outputs, feedback loops, and governance points.",
            source_type="demo",
            reliability=3,
            extracted_points=[
                "Diagrams make system relationships easier to inspect.",
                "Architecture views reveal dependencies and failure points.",
            ],
        ),
    ][: state.max_sources]
    return state


def _gather_apify_source_notes(state: ResearchState, token: str) -> ResearchState:
    from apify_client import ApifyClient

    client = ApifyClient(token=token)
    search_input = {
        "queries": "\n".join(state.search_queries),
        "maxPagesPerQuery": 1,
        "resultsPerPage": 5,
    }
    search_run = client.actor("apify/google-search-scraper").call(run_input=search_input)
    urls: list[str] = []
    search_notes: list[SourceNote] = []

    for item in client.dataset(search_run["defaultDatasetId"]).iterate_items():
        for result in item.get("organicResults", []) + item.get("nonPromotedSearchResults", []):
            url = result.get("url")
            title = result.get("title") or result.get("displayedUrl") or "Untitled source"
            description = result.get("description") or result.get("snippet") or ""
            if not url or url in urls:
                continue
            urls.append(url)
            search_notes.append(
                SourceNote(
                    title=_clean_text(title, 90),
                    url=url,
                    detail=_clean_text(description, 280) or f"Search result related to {state.topic}.",
                    source_type="apify-search",
                    reliability=_score_source(url, description),
                    extracted_points=[_clean_text(description, 180)] if description else [],
                )
            )
            if len(urls) >= state.max_sources:
                break
        if len(urls) >= state.max_sources:
            break

    if not urls:
        raise RuntimeError("Google Search Scraper returned no usable source URLs.")

    crawler_input = {
        "startUrls": [{"url": url} for url in urls],
        "maxCrawlDepth": 0,
        "maxCrawlPages": len(urls),
        "outputFormat": "markdown",
    }
    crawl_run = client.actor("apify/website-content-crawler").call(run_input=crawler_input)
    crawled_by_url = {}
    for item in client.dataset(crawl_run["defaultDatasetId"]).iterate_items():
        url = item.get("url") or item.get("loadedUrl")
        if url:
            crawled_by_url[url] = item

    notes: list[SourceNote] = []
    for note in search_notes:
        crawled = crawled_by_url.get(note.url)
        if not crawled:
            notes.append(note)
            continue
        content = crawled.get("markdown") or crawled.get("text") or note.detail
        points = _extract_points(content, state.topic)
        notes.append(
            SourceNote(
                title=_clean_text(crawled.get("title") or note.title, 90),
                url=note.url,
                detail=_clean_text(crawled.get("description") or note.detail or "Crawled page related to the topic.", 320),
                source_type="apify-crawl",
                reliability=max(note.reliability, _score_source(note.url, content)),
                extracted_points=points,
            )
        )

    state.source_status = f"Apify live gathering used {len(notes)} source(s)"
    state.source_urls = urls
    state.notes = notes
    return state


def _extract_points(text: str, topic: str, limit: int = 4) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text or "")
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    topic_words = [word.lower() for word in re.findall(r"[a-zA-Z]{4,}", topic)]
    points: list[str] = []
    for sentence in sentences:
        sentence = sentence.strip(" -#*")
        if len(sentence) < 50 or len(sentence) > 260:
            continue
        lower = sentence.lower()
        if topic_words and not any(word in lower for word in topic_words):
            continue
        points.append(sentence)
        if len(points) >= limit:
            break
    return points


def _score_source(url: str, text: str) -> int:
    score = 3
    lower_url = url.lower()
    if any(domain in lower_url for domain in [".edu", ".gov", "who.int", "oecd.org", "worldbank.org", "nature.com"]):
        score += 1
    if len(text or "") > 500:
        score += 1
    if "blog" in lower_url or "opinion" in lower_url:
        score -= 1
    return max(1, min(5, score))


def _clean_text(text: str, max_length: int) -> str:
    cleaned = re.sub(r"\s+", " ", text or "").strip()
    if len(cleaned) <= max_length:
        return cleaned
    return cleaned[: max_length - 3].rstrip() + "..."


def _collect_key_points(notes: list[SourceNote]) -> list[str]:
    points: list[str] = []
    for note in notes:
        for point in note.extracted_points:
            if point and point not in points:
                points.append(f"Evidence point from {note.title}: {point}")
    return points[:10]


def _example_bullets(topic: str) -> list[str]:
    return [
        f"Operational example: an organization uses {topic} to improve a workflow, then measures cost, quality, speed, and user experience.",
        f"Education example: learners study {topic} through definitions, examples, diagrams, and reliability checks.",
        f"Policy example: decision-makers evaluate {topic} by comparing benefits, harms, governance needs, and stakeholder impact.",
        f"Research example: a team converts broad curiosity about {topic} into testable questions and evidence standards.",
    ]


def _investment_bullets(topic: str) -> list[str]:
    return [
        f"Foundational definitions: invest in clarifying what {topic} includes and excludes.",
        "Evidence quality: collect primary sources, datasets, benchmarks, or expert interviews.",
        "Case studies: compare successful and failed implementations to find repeatable patterns.",
        "Risk analysis: study safety, ethics, governance, cost, bias, adoption barriers, and unintended consequences.",
        "Measurement: define metrics that show whether the topic creates real value.",
        "Future scenarios: track emerging technologies, policy changes, market signals, and research gaps.",
    ]


def _replace_section(state: ResearchState, replacement: ReportSection) -> None:
    for index, section in enumerate(state.report_sections):
        if section.title == replacement.title:
            state.report_sections[index] = replacement
            return
    state.report_sections.append(replacement)


def _sections_to_markdown(state: ResearchState) -> str:
    lines = [f"# Detailed Research Report: {state.topic}", ""]
    for section in state.report_sections:
        lines.append(f"## {section.title}")
        lines.extend(section.paragraphs)
        for bullet in section.bullets:
            lines.append(f"- {bullet}")
        lines.append("")
    return "\n".join(lines).strip() + "\n"

