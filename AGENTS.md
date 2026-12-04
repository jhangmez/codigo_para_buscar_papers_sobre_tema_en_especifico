# Guía para Agentes de IA (`AGENTS.md`)

Este repositorio (**Thesis Consensus**) es una herramienta reutilizable para buscar artículos científicos arbitrados (OpenAlex + Crossref), evaluarlos con modelos de decisión (**TypeSafe AI Jev 32K**, **Unsloth Laya** o **Evaluador Semántico**), y exportar evidencia verificable anti-alucinación en formato **APA 7ma Edición**.

> [!IMPORTANT]
> **Aislamiento obligatorio por proyecto:** Este proyecto se reutiliza desde múltiples conversaciones y trabajos independientes (p. ej. tesis de marco teórico, preprocesador de datos, artículos técnicos, etc.). **NUNCA** mezcles resultados ni archivos de un proyecto con los de otro.

---

## 1. Protocolo obligatorio antes de ejecutar búsquedas

1. **Inspecciona los proyectos existentes:**
   ```bash
   python main.py --list-projects
   ```
2. **Aísla siempre tu ejecución con `--project` (o `--output-dir`):**
   - Por CLI:
     ```bash
     python main.py --project <nombre_proyecto> --topic "Tu pregunta de investigación en inglés" --threshold 0.80
     ```
     o desde un archivo de preguntas:
     ```bash
     python main.py --project <nombre_proyecto> --file ruta/a/preguntas.txt --threshold 0.80
     ```
   - Por script batch JSON:
     ```bash
     python run_batch_thesis.py --project <nombre_proyecto>
     ```
   - Desde Python (`ThesisConsensusAgent`):
     ```python
     from thesis_consensus.agent import ThesisConsensusAgent

     agent = ThesisConsensusAgent(project_name="<nombre_proyecto>")
     batch, export_paths = agent.research_and_export(
         topics=["Tu pregunta en inglés"],
         threshold=0.80,
     )
     ```
3. **No modifiques carpetas ajenas ni ensucies la raíz:**
   - **Nunca** escribas dentro de la carpeta de otro proyecto existente (por ejemplo, no toques `outputs/tesis_marco_teorico/` cuando investigues para otro tema).
   - **Nunca** guardes archivos de planes (`queries.json`), compilaciones o reportes sueltos en la raíz del repositorio; colócalos dentro de `outputs/<nombre_proyecto>/`.

---

## 2. Estructura de salidas por proyecto

Cada ejecución genera subcarpetas limpias aisladas por proyecto:

```text
outputs/
└── <nombre_proyecto>/
    └── tema_<slug>/
        ├── evidencia.json          # Fuente principal para agentes redactores
        ├── fundamentos_teoricos.md # Reporte legible y auditoría de citas
        └── referencias.bib         # Entradas BibTeX deduplicadas
```

---

## 3. Reglas de uso de `evidencia.json` (Cero Alucinación)

Al redactar contenido a partir de `outputs/<nombre_proyecto>/tema_<slug>/evidencia.json`:

- Usa exclusivamente las fuentes dentro de `"evidencias_conservadas"`.
- Emplea `"citacion_apa7.cita_narrativa"`, `"citacion_apa7.cita_parentetica"` y `"citacion_apa7.referencia_completa"` sin alterar nombres ni años.
- Fundamenta cada afirmación únicamente con `"cita_textual_literal"` y `"contenido_sustantivo_extracto"`; nunca inventes cifras, citas ni conclusiones que no estén en el archivo.

---

## 4. Prerrequisitos de entorno

- Dependencias Python listadas en `requirements.txt` (`httpx`, `rich`, `pydantic`, `pypdf`, `fonttools`, `mypy`).
- Credenciales en `.env` (ver `.env.example`), especialmente `TYPESAFE_API_KEY` para usar el motor predeterminado `typesafe_jev` con contexto de 32K tokens.
