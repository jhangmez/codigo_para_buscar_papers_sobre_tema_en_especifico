#!/usr/bin/env python3
"""
Script de ejecución por lote para preguntas planificadas en un archivo JSON de proyecto.
Utiliza TypeSafe AI Jev (System One / 32K Context) con umbral configurable (default 80%).
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Union
from rich.console import Console

from thesis_consensus.agent import ThesisConsensusAgent
from thesis_consensus.decision.typesafe_jev import TypeSafeJevJudge
from thesis_consensus.exporter import ThesisExporter
from thesis_consensus.models import TopicResearchBatch

console = Console()


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ejecuta un plan JSON de investigación por lote aislado dentro de una carpeta de proyecto."
    )
    parser.add_argument(
        "--project",
        "-p",
        type=str,
        default="tesis_marco_teorico",
        help="Nombre del proyecto dentro de outputs/ (default: tesis_marco_teorico)",
    )
    parser.add_argument(
        "--plan",
        type=str,
        default=None,
        help="Ruta opcional al archivo JSON del plan (default: outputs/<proyecto>/queries.json)",
    )
    parser.add_argument("--limit", "-l", type=int, default=6, help="Papers candidatos por tema (default: 6)")
    parser.add_argument("--min-year", "-y", type=int, default=2015, help="Año mínimo de publicación (default: 2015)")
    parser.add_argument("--threshold", "-th", type=float, default=0.80, help="Umbral mínimo de relevancia (default: 0.80)")
    return parser


def main() -> None:
    args = _build_parser().parse_args()

    try:
        project_slug = ThesisExporter.sanitize_project_name(args.project)
    except ValueError as exc:
        console.print(f"[bold red]Error: {exc}[/bold red]")
        sys.exit(1)

    project_dir = ThesisExporter.resolve_output_dir(project=project_slug)
    plan_path = Path(args.plan) if args.plan else project_dir / "queries.json"
    if not plan_path.exists():
        console.print(f"[bold red]Error: No se encontró el archivo de plan: {plan_path}[/bold red]")
        sys.exit(1)

    raw_plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan: List[Dict[str, Union[str, int]]] = raw_plan

    pending_items = [item for item in plan if item.get("estado") == "PENDIENTE"]
    already_done = [item for item in plan if item.get("estado") != "PENDIENTE"]

    console.print("\n" + "=" * 80)
    console.print("[bold green]🎓 THESIS CONSENSUS - EJECUCIÓN DE MARCO TEÓRICO EN LOTE[/bold green]")
    console.print(f"• Proyecto activo: [bold cyan]{project_slug}[/bold cyan] ({project_dir})")
    console.print(f"• Archivo de plan: [white]{plan_path}[/white]")
    console.print(f"• Total de temas planificados: [bold]{len(plan)}[/bold]")
    console.print(f"• Temas previamente completados: [bold green]{len(already_done)}[/bold green]")
    console.print(f"• Temas pendientes por procesar: [bold yellow]{len(pending_items)}[/bold yellow]")
    console.print("=" * 80 + "\n")

    if not pending_items:
        console.print("[bold green]✔ Todos los temas ya han sido procesados.[/bold green]")
        return

    # Inicializar Juez TypeSafe Jev
    judge = TypeSafeJevJudge()
    if not judge.is_available():
        console.print("[bold red]Error: No se pudo autenticar con TypeSafe AI Jev. Verifique TYPESAFE_API_KEY en .env[/bold red]")
        sys.exit(1)

    agent = ThesisConsensusAgent(decision_judge=judge, language="es")
    console.print("[green]✔ Servidor TypeSafe AI Jev (32K tokens de contexto) autenticado y listo.[/green]\n")

    start_time = time.time()

    for idx, item in enumerate(pending_items, start=1):
        sec = str(item["seccion"])
        query = str(item["query_en"])
        raw_folder: Optional[Union[str, int]] = item.get("carpeta_output")
        if isinstance(raw_folder, str) and raw_folder.strip():
            out_folder = Path(raw_folder)
        else:
            topic_slug = ThesisExporter._slugify(query)[:45].rstrip("-")
            out_folder = project_dir / f"tema_{topic_slug}"
            item["carpeta_output"] = out_folder.as_posix()
        out_folder.mkdir(parents=True, exist_ok=True)

        console.print(f"\n[bold cyan]▶ [{idx}/{len(pending_items)}] Procesando:[/bold cyan] [bold white]{sec}[/bold white]")
        console.print(f"   [dim]Query:[/dim] [italic]{query}[/italic]")

        # Realizar investigación y evaluación con TypeSafe Jev
        try:
            conserved_items, discarded_papers, _ = agent.research_single_topic(
                topic_or_claim=query,
                limit_search=args.limit,
                min_year=args.min_year,
                threshold=args.threshold,
            )

            # Exportar archivos específicos de este tema
            single_batch = TopicResearchBatch(
                topics=[query],
                conserved_by_topic={query: conserved_items},
                discarded_by_topic={query: discarded_papers},
                syntheses_by_topic={},
                all_conserved_items=conserved_items,
                topic_sections={query: sec},
            )

            topic_md = str(out_folder / "fundamentos_teoricos.md")
            topic_bib = str(out_folder / "referencias.bib")
            topic_json = str(out_folder / "evidencia.json")

            ThesisExporter.to_batch_markdown(single_batch, topic_md)
            ThesisExporter.to_batch_bibtex(single_batch, topic_bib)
            ThesisExporter.to_topic_json(
                topic=query,
                conserved=conserved_items,
                discarded=discarded_papers,
                output_filepath=topic_json,
                section_title=sec,
                project_name=project_slug,
            )

            # Actualizar estado en plan
            item["estado"] = "YA_EJECUTADO"
            item["conservados"] = len(conserved_items)
            item["descartados"] = len(discarded_papers)
            plan_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")

            # Resumen visual en consola
            if conserved_items:
                console.print(f"   [bold green]✔ {len(conserved_items)} papers conservados[/bold green] (descartados: {len(discarded_papers)})")
                for p_it in conserved_items:
                    cit = p_it.apa7.narrative_citation
                    prob = p_it.decision.relevance_score
                    rig = p_it.decision.quality_score
                    console.print(f"     • [green]{cit}[/green] | P(rel)={prob:.0%} | Rigor={rig:.1f}/3.0 | Tipo={p_it.decision.evidence_type}")
            else:
                console.print(f"   [yellow]⚠ 0 papers superaron el umbral del 80%[/yellow] ({len(discarded_papers)} evaluados y descartados)")

        except Exception as e:
            console.print(f"   [bold red]❌ Error al procesar este tema: {e}[/bold red]")

    elapsed = time.time() - start_time
    console.print("\n" + "=" * 80)
    console.print(f"[bold green]🎉 PROCESO EN LOTE COMPLETADO EN {elapsed/60:.1f} MINUTOS[/bold green]")
    console.print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
