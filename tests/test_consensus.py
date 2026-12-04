"""
Pruebas unitarias para el sistema Thesis Consensus.
Verifica:
- Formato estricto de citas y referencias APA 7ma Edición.
- Reconstrucción de abstracts invertidos sin malware.
- Lógica de decisión con umbrales altos (80% - 85%).
- Redacción en español y síntesis multi-paper integrada.
- Cero dependencias de Any.
"""

import unittest
from thesis_consensus.models import Author, PaperMetadata, DecisionEvaluation
from thesis_consensus.apa7 import (
    format_in_text_citations,
    format_full_reference_apa7,
    build_apa7_citation,
    _to_sentence_case,
)
from thesis_consensus.providers.openalex import OpenAlexProvider
from thesis_consensus.decision.heuristic import HeuristicAcademicJudge
from thesis_consensus.synthesizer import ThesisSynthesizer
from thesis_consensus.constants import DEFAULT_RELEVANCE_THRESHOLD, STRICT_RELEVANCE_THRESHOLD


class TestThesisConsensus(unittest.TestCase):

    def test_apa7_author_citations(self) -> None:
        """Verifica las reglas APA 7 para 1, 2 y 3+ autores."""
        author1 = Author(full_name="Juan Adán", family_name="Adán", given_name="Juan")
        author2 = Author(full_name="María Pérez", family_name="Pérez", given_name="María")
        author3 = Author(full_name="Carlos Gómez", family_name="Gómez", given_name="Carlos")

        # 1 Autor
        narrative, parenthetical = format_in_text_citations([author1], "2017", language="es")
        self.assertEqual(narrative, "Adán (2017)")
        self.assertEqual(parenthetical, "(Adán, 2017)")

        # 2 Autores
        narrative2, parenthetical2 = format_in_text_citations([author1, author2], "2018", language="es")
        self.assertEqual(narrative2, "Adán y Pérez (2018)")
        self.assertEqual(parenthetical2, "(Adán y Pérez, 2018)")

        # 3 Autores (APA 7 exige 'et al.' desde la primera cita)
        narrative3, parenthetical3 = format_in_text_citations([author1, author2, author3], "2020", language="es")
        self.assertEqual(narrative3, "Adán et al. (2020)")
        self.assertEqual(parenthetical3, "(Adán et al., 2020)")

    def test_sentence_case_preserves_acronyms(self) -> None:
        """Verifica que el título en sentence case conserve acrónimos clave como ITIL e ITSM."""
        raw_title = "IMPLEMENTING ITIL IN HIGHER EDUCATION: A CASE STUDY OF ITSM ADOPTION"
        formatted = _to_sentence_case(raw_title)
        self.assertIn("ITIL", formatted)
        self.assertIn("ITSM", formatted)
        self.assertTrue(formatted.startswith("Implementing"))

    def test_full_reference_apa7(self) -> None:
        """Verifica la generación de la referencia bibliográfica completa."""
        paper = PaperMetadata(
            paper_id="W1234",
            title="Managing Service Level for Academic Help Desk Based on ITIL Framework",
            authors=[
                Author(full_name="John Adan", family_name="Adan", given_name="John"),
                Author(full_name="Robert Smith", family_name="Smith", given_name="Robert"),
            ],
            year=2020,
            venue="Journal of Higher Education Technology",
            volume="14",
            issue="2",
            pages="45–59",
            doi="https://doi.org/10.1016/j.jhet.2020.03.011",
            abstract="Study of ITIL help desk tickets.",
        )

        apa = build_apa7_citation(paper, language="es")
        self.assertIn("Adan, J., & Smith, R. (2020).", apa.full_reference)
        self.assertIn("*Journal of Higher Education Technology*, *14*(2), 45–59.", apa.full_reference)
        self.assertIn("https://doi.org/10.1016/j.jhet.2020.03.011", apa.full_reference)

    def test_openalex_abstract_reconstruction(self) -> None:
        """Verifica la reconstrucción segura del abstract a partir del índice invertido."""
        provider = OpenAlexProvider()
        inverted = {
            "This": [0],
            "paper": [1],
            "evaluates": [2],
            "ITIL": [3],
            "implementation": [4],
            "in": [5],
            "universities.": [6],
        }
        reconstructed = provider._reconstruct_abstract(inverted)
        self.assertEqual(reconstructed, "This paper evaluates ITIL implementation in universities.")

    def test_decision_judge_relevance_with_high_threshold(self) -> None:
        """Verifica que el evaluador distinga artículos relevantes con umbral alto (80%)."""
        judge = HeuristicAcademicJudge()

        relevant_paper = PaperMetadata(
            paper_id="P1",
            title="An empirical study of ITIL incident management and ticket overloads in university help desk",
            authors=[Author(full_name="A. Smith", family_name="Smith", given_name="A.")],
            year=2021,
            venue="IEEE Transactions on Education Services",
            abstract="We analyze 25,000 IT support tickets in university campus help desks and identify major bottlenecks during enrollment.",
            citation_count=18,
            doi="https://doi.org/10.1109/test.2021",
        )

        irrelevant_paper = PaperMetadata(
            paper_id="P2",
            title="Quantum entanglement in photosynthetic light-harvesting complexes",
            authors=[Author(full_name="B. Jones", family_name="Jones", given_name="B.")],
            year=2022,
            abstract="We investigate molecular quantum coherence in biological systems.",
            citation_count=5,
        )

        topic = "What are the challenges, ticket volume overloads, and bottlenecks in university IT support and help desk services?"

        eval_rel = judge.evaluate(relevant_paper, topic, threshold=DEFAULT_RELEVANCE_THRESHOLD)
        self.assertTrue(eval_rel.is_relevant)
        self.assertGreaterEqual(eval_rel.relevance_score, DEFAULT_RELEVANCE_THRESHOLD)
        self.assertIn(eval_rel.evidence_type, ("case_study", "survey_or_data"))

        eval_irrel = judge.evaluate(irrelevant_paper, topic, threshold=DEFAULT_RELEVANCE_THRESHOLD)
        self.assertFalse(eval_irrel.is_relevant)
        self.assertEqual(eval_irrel.evidence_type, "irrelevant")

    def test_spanish_translation_and_polish(self) -> None:
        """Verifica que los hallazgos en inglés se traduzcan fluidamente al español académico."""
        synthesizer = ThesisSynthesizer(language="es")
        raw_en = "The study found organisations adopting ITIL implemented more operational level processes than the tactical/strategic level processes."
        translated = synthesizer._translate_and_polish_finding_to_spanish(raw_en)
        self.assertIn("estudio evidenció que", translated.lower())
        self.assertIn("organizaciones que adoptan", translated.lower())

    def test_multi_paper_consensus_synthesis(self) -> None:
        """Verifica la generación de la síntesis combinada de múltiples papers."""
        synthesizer = ThesisSynthesizer(language="es")

        paper1 = PaperMetadata(
            paper_id="P1",
            title="Adoption of ITIL in University Help Desk",
            authors=[Author(full_name="Mauricio Marrone", family_name="Marrone", given_name="Mauricio")],
            year=2020,
            abstract="Results demonstrate that automating ticket triage reduces resolution time by 35%.",
        )
        dec1 = DecisionEvaluation(
            is_relevant=True,
            relevance_score=0.88,
            threshold_applied=0.80,
            evidence_type="case_study",
            quality_score=2.5,
            verdict_reason="Alta relevancia empírica",
            decision_engine="heuristic_academic",
        )
        item1 = synthesizer.synthesize_item(paper1, dec1, "ITIL en universidades", 0)

        paper2 = PaperMetadata(
            paper_id="P2",
            title="Incident Management Performance in Higher Education",
            authors=[Author(full_name="Verry Palilingan", family_name="Palilingan", given_name="Verry")],
            year=2021,
            abstract="We found that 84% of service requests are resolved within SLA boundaries.",
        )
        dec2 = DecisionEvaluation(
            is_relevant=True,
            relevance_score=0.86,
            threshold_applied=0.80,
            evidence_type="survey_or_data",
            quality_score=2.2,
            verdict_reason="Métricas empíricas sólidas",
            decision_engine="heuristic_academic",
        )
        item2 = synthesizer.synthesize_item(paper2, dec2, "ITIL en universidades", 1)

        multi_syn = synthesizer.synthesize_multi_paper_consensus(
            topic_or_claim="Implementación de ITIL en universidades",
            items=[item1, item2],
        )

        self.assertIn("Marrone (2020)", multi_syn.integrated_narrative)
        self.assertIn("Palilingan (2021)", multi_syn.integrated_narrative)
        self.assertIn("(Marrone, 2020; Palilingan, 2021)", multi_syn.parenthetical_synthesis)
        self.assertEqual(multi_syn.papers_used_count, 2)
    def test_agent_evidence_extraction_and_quote(self) -> None:
        """Verifica la extracción exacta de citas y metadatos sin generar síntesis alucinada."""
        from thesis_consensus.agent import ThesisConsensusAgent

        text = (
            "Managing IT service desks requires standardized frameworks. "
            "We analyze 10,000 university tickets and results demonstrate that automating ticket triage reduces resolution time by 35%. "
            "In conclusion, proactive incident resolution improves overall academic satisfaction."
        )
        quote = ThesisConsensusAgent._extract_verbatim_quote(text)
        self.assertIn("reduces resolution time by 35%", quote)

        paper_pdf = PaperMetadata(
            paper_id="W1",
            title="Automating Help Desk Tickets",
            content_source="open_access_pdf",
        )
        loc_pdf = ThesisConsensusAgent._get_source_location(paper_pdf)
        self.assertIn("Open Access PDF", loc_pdf)

        paper_abs = PaperMetadata(
            paper_id="W2",
            title="Service Management in Education",
            content_source="abstract_only",
        )
        loc_abs = ThesisConsensusAgent._get_source_location(paper_abs)
        self.assertIn("Resumen Oficial", loc_abs)

    def test_to_topic_json_prompt_ready(self) -> None:
        """Verifica que to_topic_json genere una estructura lista para agentes redactores."""
        import tempfile
        import json
        from pathlib import Path
        from thesis_consensus.exporter import ThesisExporter
        from thesis_consensus.models import ThesisEvidenceItem

        paper = PaperMetadata(
            paper_id="W99",
            title="Adoption of ITSM in Universities",
            authors=[Author(full_name="Jane Doe", family_name="Doe", given_name="Jane")],
            year=2023,
            venue="Journal of Academic Computing",
            doi="https://doi.org/10.1000/182",
            abstract="Study on ticket volumes and bottlenecks.",
        )
        dec = DecisionEvaluation(
            is_relevant=True,
            relevance_score=0.92,
            threshold_applied=0.80,
            evidence_type="case_study",
            quality_score=2.8,
            verdict_reason="Alta relevancia empírica directa",
            decision_engine="unsloth_laya",
        )
        apa = build_apa7_citation(paper, language="es")
        item = ThesisEvidenceItem(
            paper=paper,
            decision=dec,
            apa7=apa,
            exact_source_quote="Study on ticket volumes and bottlenecks.",
            source_location="Resumen Oficial Indexado",
            content_excerpt="Study on ticket volumes and bottlenecks.",
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            json_file = Path(tmpdir) / "evidencia.json"
            ThesisExporter.to_topic_json(
                topic="ITSM en universidades",
                conserved=[item],
                discarded=[],
                output_filepath=str(json_file),
            )
            self.assertTrue(json_file.exists())
            data = json.loads(json_file.read_text(encoding="utf-8"))
            self.assertEqual(data["tema_investigacion"], "ITSM en universidades")
            self.assertEqual(data["resumen_evaluacion"]["papers_aprobados_conservados"], 1)
            self.assertIn("instrucciones_para_agente_redactor", data)
            ev = data["evidencias_conservadas"][0]
            self.assertEqual(ev["citacion_apa7"]["cita_narrativa"], "Doe (2023)")
            self.assertEqual(ev["citacion_apa7"]["cita_parentetica"], "(Doe, 2023)")
            self.assertEqual(ev["evaluacion_decision"]["motor_decision"], "unsloth_laya")

    def test_typesafe_jev_judge_structure(self) -> None:
        """Verifica la configuración y el nombre de motor del evaluador TypeSafe Jev."""
        from thesis_consensus.decision.typesafe_jev import TypeSafeJevJudge

        judge = TypeSafeJevJudge(api_key="test_key_abc")
        self.assertEqual(judge.engine_name, "typesafe_jev")
        self.assertEqual(judge._model_name, "jev-latest")

        # Verificar generación de evaluación de respaldo ante errores controlados
        fallback = judge._fallback_error_evaluation("Simulated error", 0.80)
        self.assertFalse(fallback.is_relevant)
        self.assertEqual(fallback.decision_engine, "typesafe_jev")
        self.assertEqual(fallback.threshold_applied, 0.80)

    def test_project_name_sanitization(self) -> None:
        """Verifica la sanitización segura de nombres de proyecto y rechazo de inválidos."""
        from thesis_consensus.exporter import ThesisExporter

        self.assertEqual(
            ThesisExporter.sanitize_project_name("tesis_marco_teorico"),
            "tesis_marco_teorico",
        )
        self.assertEqual(
            ThesisExporter.sanitize_project_name("Preprocesador Datos"),
            "preprocesador_datos",
        )
        self.assertEqual(
            ThesisExporter.sanitize_project_name("Análisis de Señales!"),
            "analisis_de_senales",
        )
        self.assertEqual(
            ThesisExporter.sanitize_project_name("../escape"),
            "escape",
        )

        with self.assertRaises(ValueError):
            ThesisExporter.sanitize_project_name("...")
        with self.assertRaises(ValueError):
            ThesisExporter.sanitize_project_name("   ")

    def test_resolve_output_dir_combinations(self) -> None:
        """Verifica las 4 combinaciones de project y output_dir en resolve_output_dir."""
        from pathlib import Path
        from thesis_consensus.exporter import ThesisExporter

        self.assertEqual(
            ThesisExporter.resolve_output_dir(project="Preprocesador"),
            Path("outputs") / "preprocesador",
        )
        self.assertEqual(
            ThesisExporter.resolve_output_dir(output_dir="custom_out"),
            Path("custom_out"),
        )
        self.assertEqual(
            ThesisExporter.resolve_output_dir(project="Mi Proyecto", output_dir="custom_out"),
            Path("custom_out") / "mi_proyecto",
        )
        self.assertEqual(
            ThesisExporter.resolve_output_dir(),
            Path("outputs") / "general",
        )

    def test_export_batch_isolated_by_project(self) -> None:
        """Verifica que export_batch_grouped_by_topic aísle salidas por proyecto y liste proyectos."""
        import json
        import tempfile
        from pathlib import Path
        from thesis_consensus.exporter import ThesisExporter
        from thesis_consensus.models import ThesisEvidenceItem, TopicResearchBatch

        paper = PaperMetadata(
            paper_id="W55",
            title="Signal Preprocessing for Sensor Streams",
            authors=[Author(full_name="Ada Lovelace", family_name="Lovelace", given_name="Ada")],
            year=2024,
            venue="IEEE Sensors Journal",
            doi="https://doi.org/10.1109/jsen.2024.0001",
            abstract="Noise filtering improves downstream accuracy.",
        )
        dec = DecisionEvaluation(
            is_relevant=True,
            relevance_score=0.91,
            threshold_applied=0.80,
            evidence_type="survey_or_data",
            quality_score=2.5,
            verdict_reason="Alta afinidad",
            decision_engine="typesafe_jev",
        )
        item = ThesisEvidenceItem(
            paper=paper,
            decision=dec,
            apa7=build_apa7_citation(paper, language="es"),
            exact_source_quote="Noise filtering improves downstream accuracy.",
            source_location="Resumen Oficial Indexado",
            content_excerpt="Noise filtering improves downstream accuracy.",
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            batch_pre = TopicResearchBatch(
                topics=["Data preprocessing pipeline"],
                conserved_by_topic={"Data preprocessing pipeline": [item]},
                discarded_by_topic={"Data preprocessing pipeline": []},
                syntheses_by_topic={},
                all_conserved_items=[item],
            )
            batch_tes = TopicResearchBatch(
                topics=["University help desk ITSM"],
                conserved_by_topic={"University help desk ITSM": [item]},
                discarded_by_topic={"University help desk ITSM": []},
                syntheses_by_topic={},
                all_conserved_items=[item],
            )

            paths_pre = ThesisExporter.export_batch_grouped_by_topic(
                batch=batch_pre,
                base_output_dir=tmpdir,
                project="preprocesador",
            )
            paths_tes = ThesisExporter.export_batch_grouped_by_topic(
                batch=batch_tes,
                base_output_dir=tmpdir,
                project="tesis_marco_teorico",
            )

            pre_dir = Path(paths_pre["tema_1"])
            tes_dir = Path(paths_tes["tema_1"])

            self.assertEqual(pre_dir.parent.name, "preprocesador")
            self.assertEqual(tes_dir.parent.name, "tesis_marco_teorico")

            for folder, expected_proj in ((pre_dir, "preprocesador"), (tes_dir, "tesis_marco_teorico")):
                self.assertTrue((folder / "fundamentos_teoricos.md").is_file())
                self.assertTrue((folder / "referencias.bib").is_file())
                json_path = folder / "evidencia.json"
                self.assertTrue(json_path.is_file())
                payload = json.loads(json_path.read_text(encoding="utf-8"))
                self.assertEqual(payload["proyecto"], expected_proj)

            self.assertEqual(
                ThesisExporter.list_projects(tmpdir),
                ["preprocesador", "tesis_marco_teorico"],
            )

    def test_agent_verbatim_quote_adapts_to_topic(self) -> None:
        """Verifica que _extract_verbatim_quote priorice hallazgos alineados al tema consultado."""
        from thesis_consensus.agent import ThesisConsensusAgent

        text = (
            "Software modularity improves general maintainability across web applications. "
            "In our benchmark, automated data preprocessors impute missing sensor values with 98.4% accuracy. "
            "Future work will explore additional cloud deployment topologies."
        )
        quote = ThesisConsensusAgent._extract_verbatim_quote(
            text,
            topic_or_claim="How do data preprocessors handle missing sensor values?",
        )
        self.assertIn("missing sensor values", quote)

    def test_agent_research_and_export_with_project(self) -> None:
        """Verifica el flujo completo de ThesisConsensusAgent.research_and_export aislado por proyecto."""
        import json
        import tempfile
        from pathlib import Path
        from typing import List
        from thesis_consensus.agent import ThesisConsensusAgent
        from thesis_consensus.providers.base import BaseAcademicProvider

        class StubProvider(BaseAcademicProvider):
            @property
            def name(self) -> str:
                return "stub"

            def search(
                self,
                query: str,
                limit: int = 15,
                min_year: int = 2012,
            ) -> List[PaperMetadata]:
                return [
                    PaperMetadata(
                        paper_id="W777",
                        title="Data preprocessing pipelines for sensor telemetry evaluation",
                        authors=[Author(full_name="Grace Hopper", family_name="Hopper", given_name="Grace")],
                        year=2024,
                        venue="Journal of Data Engineering",
                        doi="https://doi.org/10.1109/jde.2024.0777",
                        abstract="We evaluate data preprocessing pipelines for sensor telemetry datasets and metrics.",
                        citation_count=20,
                    )
                ]

        agent = ThesisConsensusAgent(
            provider=StubProvider(),
            decision_judge=HeuristicAcademicJudge(),
            language="es",
            project_name="preprocesador",
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            batch, export_paths = agent.research_and_export(
                topics=["Data preprocessing pipelines for sensor telemetry"],
                base_output_dir=tmpdir,
                threshold=0.50,
            )

            self.assertEqual(batch.project_name, "preprocesador")
            self.assertIn("tema_1", export_paths)
            topic_dir = Path(export_paths["tema_1"])
            self.assertEqual(topic_dir.parent.name, "preprocesador")

            json_path = topic_dir / "evidencia.json"
            self.assertTrue(json_path.is_file())
            payload = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["proyecto"], "preprocesador")
            self.assertEqual(payload["resumen_evaluacion"]["papers_aprobados_conservados"], 1)

    def test_typesafe_jev_domain_agnostic_criteria(self) -> None:
        """Verifica que TypeSafeJevJudge use criterios agnósticos de dominio y parsee sin Any."""
        from typing import Dict, List, Optional
        from unittest.mock import patch
        from thesis_consensus.decision.typesafe_jev import TypeSafeJevJudge

        captured_bodies: List[Dict[str, object]] = []

        class MockResponse:
            status_code: int = 200
            text: str = ""

            def json(self) -> Dict[str, object]:
                return {
                    "answers": {
                        "is_relevant": {"type": "noul", "noul": 0.91, "confidence": 0.95},
                        "evidence_type": {
                            "type": "choice",
                            "choice": "survey_or_data",
                            "confidence": 0.9,
                            "probabilities": {"survey_or_data": 0.9},
                        },
                        "rigor_score": {
                            "type": "score",
                            "score": 2.4,
                            "confidence": 0.9,
                            "probabilities": {},
                        },
                    }
                }

        def fake_post(
            self: object,
            url: str,
            headers: Optional[Dict[str, str]] = None,
            json: Optional[Dict[str, object]] = None,
        ) -> MockResponse:
            if json is not None:
                captured_bodies.append(json)
            return MockResponse()

        judge = TypeSafeJevJudge(api_key="test_key_abc")
        paper = PaperMetadata(
            paper_id="W888",
            title="Streaming Telemetry Normalization Preprocessor",
            abstract="Evaluates z-score normalization benchmarks on streaming telemetry.",
            year=2024,
        )

        with patch("httpx.Client.post", new=fake_post):
            result = judge.evaluate(
                paper=paper,
                topic_or_claim="How do data preprocessors normalize streaming telemetry?",
                threshold=0.80,
            )

        self.assertTrue(result.is_relevant)
        self.assertEqual(result.decision_engine, "typesafe_jev")
        self.assertEqual(result.evidence_type, "survey_or_data")
        self.assertEqual(len(captured_bodies), 1)

        questions = captured_bodies[0]["questions"]
        assert isinstance(questions, dict)
        evidence_q = questions["evidence_type"]
        assert isinstance(evidence_q, dict)
        criteria = evidence_q["criteria"]
        assert isinstance(criteria, dict)
        criteria_text = " ".join(str(v).lower() for v in criteria.values())
        self.assertNotIn("help desk", criteria_text)
        self.assertNotIn("ticket volume", criteria_text)


if __name__ == "__main__":
    unittest.main()
