from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from diagram_generator import generate_research_diagrams
from html_preview import export_html_preview
from pdf_exporter import export_research_pdf
from research_assistant import ResearchState, SourceNote, critique_summary, run_workflow


class ResearchAssistantTests(unittest.TestCase):
    def test_workflow_produces_final_answer(self):
        result = run_workflow("agentic workflows", source_mode="demo")

        self.assertEqual(result.topic, "agentic workflows")
        self.assertGreaterEqual(len(result.plan), 8)
        self.assertGreaterEqual(len(result.notes), 3)
        self.assertIn("Detailed Research Report: agentic workflows", result.final_answer)
        self.assertIn("Context and Meaning", result.final_answer)
        self.assertIn("Areas Worth Investing in for Further Research", result.final_answer)
        self.assertIn("Reliability Critique", result.final_answer)

    def test_empty_topic_is_rejected(self):
        with self.assertRaises(ValueError):
            run_workflow("   ")

    def test_critique_flags_too_few_notes(self):
        state = ResearchState(
            topic="test topic",
            notes=[
                SourceNote(
                    title="Only source",
                    url="demo://one",
                    detail="A short draft with limitations.",
                    source_type="demo",
                    reliability=2,
                )
            ],
            source_urls=["demo://one"],
        )

        result = critique_summary(state)

        self.assertTrue(any("too few sources" in item for item in result.critique))
        self.assertTrue(any("weak reliability" in item for item in result.critique))

    def test_pdf_export_creates_file(self):
        result = run_workflow("agentic workflows", source_mode="demo")

        with TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "research.pdf"
            diagram_paths = generate_research_diagrams(result, Path(temp_dir) / "diagrams")
            saved_path = export_research_pdf(result, output_path, [str(path) for path in diagram_paths])

            self.assertTrue(saved_path.exists())
            self.assertGreater(saved_path.stat().st_size, 0)

    def test_diagram_generation_creates_png_files(self):
        result = run_workflow("agentic workflows", source_mode="demo")

        with TemporaryDirectory() as temp_dir:
            diagram_paths = generate_research_diagrams(result, temp_dir)

            self.assertEqual(len(diagram_paths), 3)
            for diagram_path in diagram_paths:
                self.assertTrue(diagram_path.exists())
                self.assertGreater(diagram_path.stat().st_size, 0)

    def test_auto_mode_falls_back_without_apify_token(self):
        result = run_workflow("agentic workflows", source_mode="auto", max_sources=3)

        self.assertEqual(len(result.notes), 3)
        self.assertIn("demo fallback", result.source_status)

    def test_html_preview_embeds_diagrams(self):
        result = run_workflow("agentic workflows", source_mode="demo")

        with TemporaryDirectory() as temp_dir:
            diagram_paths = generate_research_diagrams(result, Path(temp_dir) / "diagrams")
            result.diagram_paths = [str(path) for path in diagram_paths]
            preview_path = export_html_preview(result, Path(temp_dir) / "preview.html")
            html = preview_path.read_text(encoding="utf-8")

            self.assertIn("Detailed Research Report: agentic workflows", html)
            self.assertIn("data:image/png;base64", html)


if __name__ == "__main__":
    unittest.main()
