# 🎓 Thesis Consensus: Buscador y Evaluador Científico Multi-Proyecto

**Thesis Consensus** es un sistema automatizado y reutilizable en Python diseñado para investigadores, tesistas e ingenieros. Su propósito es **fundamentar con rigor científico preguntas de investigación y requerimientos técnicos en cualquier dominio** (tesis, preprocesadores de datos, sistemas de software, papers, etc.), aislando cada trabajo en su propia carpeta de proyecto (`outputs/<proyecto>/`), contrastando la literatura mediante **modelos de decisión (TypeSafe AI Jev con 32K de contexto / Unsloth Laya / Evaluador Semántico)**, aplicando un **umbral exigente (80% - 85%)** y extrayendo evidencias empíricas auditables bajo las normas oficiales **APA 7ma Edición**.

> Si eres un agente de IA reutilizando este repositorio desde otro proyecto, revisa primero las reglas obligatorias en [`AGENTS.md`](AGENTS.md).

---

## 📑 Tabla de Contenidos

- [1. Arquitectura y Flujo de Trabajo](#1-arquitectura-y-flujo-de-trabajo)
- [2. ¿Qué se le envía al Modelo de Decisión? (Resumen vs. Contenido Completo y Ventana de 32K)](#2-qué-se-le-envía-al-modelo-de-decisión-resumen-vs-contenido-completo-y-ventana-de-32k)
- [3. Mecanismos de Validación y Modelos de Decisión](#3-mecanismos-de-validación-y-modelos-de-decisión)
- [4. Seguridad y Cero Riesgo de Malware](#4-seguridad-y-cero-riesgo-de-malware)
- [5. Auditoría Científica, Cero Alucinación y Estándar APA 7ma Edición](#5-auditoría-científica-cero-alucinación-y-estándar-apa-7ma-edición)
- [6. evidencia.json: API Estructurada para Agentes Redactores](#6-evidenciajson-api-estructurada-para-agentes-redactores)
- [7. Configuración Centralizada (constants.py y .env)](#7-configuración-centralizada-constantspy-y-env)
- [8. Modos de Uso y Ejecución por Lote (Batch)](#8-modos-de-uso-y-ejecución-por-lote-batch)
- [9. Organización Estructurada de Salidas (outputs/)](#9-organización-estructurada-de-salidas-outputs)
- [10. Tipado Estricto (Cero Any) y Pruebas Unitarias](#10-tipado-estricto-cero-any-y-pruebas-unitarias)

---

## 1. Arquitectura y Flujo de Trabajo

El sistema opera bajo un pipeline secuencial de 5 fases para garantizar que ningún texto quede sin sustento científico:

```mermaid
flowchart TD
    A["Preguntas / Afirmaciones de Tesis (Batch o Individual)"] --> B["Búsqueda Federada en Bases Indexadas (OpenAlex + Crossref)"]
    B --> C["Extracción Segura de Contenido Profundo (Abstract + Open Access PDF/HTML en Memoria hasta 2,500 palabras)"]
    C --> D["Evaluación con Modelo de Decisión (TypeSafe AI Jev - 32K Contexto o Semántico)"]
    D -->|P Relevancia >= 80% y Rigor >= 1.0| E["CONSERVAR: Extracción de Cita Literal, Datos Auditables y APA 7"]
    D -->|P Relevancia < 80% o Fuera de foco| F["DESCARTAR: Registro del motivo en la tabla de auditoría"]
    E --> G["outputs/{proyecto}/tema_{slug}/fundamentos_teoricos.md (Auditoría y Citas Textuales)"]
    E --> H["outputs/{proyecto}/tema_{slug}/referencias.bib (BibTeX deduplicado para LaTeX / Zotero)"]
    E --> I["outputs/{proyecto}/tema_{slug}/evidencia.json (JSON enriquecido para Agente Redactor)"]
```

---

## 2. ¿Qué se le envía al Modelo de Decisión? (Resumen vs. Contenido Completo y Ventana de 32K)

Una duda fundamental en la investigación asistida por IA es: **¿Es suficiente evaluar el resumen o se debe enviar el contenido completo del artículo (HTML / PDF)?**

### La Limitación de los Modelos Locales y la Ventaja de TypeSafe Jev (32K Tokens):
1. **Límite de Contexto en Modelos Locales:**
   - Modelos pequeños de decisión como *Unsloth Laya* tienen ventanas de contexto de **512 a 1024 tokens**.
   - Enviar un artículo completo o múltiples secciones saturaba el contexto de inmediato, causando truncamiento forzado o fallas de memoria.
2. **Capacidad Ampliada con TypeSafe AI Jev (32,768 tokens):**
   - El motor principal por defecto es **TypeSafe AI Jev (`jev-latest`)**, un modelo especializado de decisión System One con una ventana masiva de **32K tokens**.
   - Esto permite enviar secciones sustanciales de artículos: el abstract completo más extractos extensos de **Resultados (Results/Findings)**, **Metodología** y **Conclusiones** (hasta 2,500 palabras / 18,000 caracteres por artículo), permitiendo al modelo evaluar la evidencia empírica real.
3. **Paywalls y Acceso Abierto:**
   - Cuando un artículo tiene muro de pago (*paywall*), se evalúan sus metadatos científicos oficiales y el resumen estructurado indexado por OpenAlex/Crossref.
   - Cuando el artículo es de **Acceso Abierto (Open Access)**, el extractor descarga el PDF o HTML en memoria y procesa las secciones de resultados para someterlas a evaluación del modelo.

### Estructura de Entrada al Modelo de Decisión:
```
Paper Title: [Título del artículo]
Venue/Journal: [Revista o Congreso indexado]
Year: [Año de publicación]
Content Source: open_access_pdf | open_access_html | abstract_only
Content/Findings Excerpt:
[Párrafos con resultados empíricos, benchmarks, métricas, metodologías o conclusiones teóricas]
```

---

## 3. Mecanismos de Validación y Modelos de Decisión

El sistema soporta tres motores de evaluación:

### A. TypeSafe AI Jev (Predeterminado - Motor Principal)
- **Tecnología:** Modelo de evaluación System One de TypeSafe AI (`https://api.typesafe.ai/v1/systemone`) optimizado para decisiones estructuradas de software e investigación.
- **Capacidad:** 32,768 tokens de contexto.
- **Consultas ejecutadas en paralelo por paper:**
  1. `is_relevant` (`noul`): Calibra la probabilidad matemática de pertinencia directa con la pregunta de investigación (criterios estrictos true/false).
  2. `evidence_type` (`choice`): Clasifica en `case_study`, `survey_or_data`, `theoretical` o `irrelevant`.
  3. `rigor_score` (`score`): Calibra la rigurosidad científica en una escala de 0.0 a 3.0 (`insufficient`, `acceptable`, `solid`, `authoritative`).

### B. Unsloth Laya (Modelo Local Alternativo)
- Modelo de decisión neuronal local ejecutado en GPU vía Unsloth Desktop (`http://localhost:8888/v1/systemone`). Contexto de 512-1024 tokens.

### C. Evaluador Semántico por Facetas Académicas (Fallback Autónomo sin API)
- Algoritmo determinístico calibrado que evalúa facetas conceptuales y aplica respaldo genérico por palabras clave de la consulta para cualquier dominio. Se activa automáticamente si no hay conexión de red o API key configurada.

### D. Umbral Estricto de Corte (80% - 85%)
- **Regla:** Solo se conserva un artículo si su probabilidad calculada es **mayor o igual al 80% (o al 85% en modo estricto)** y su rigor metodológico es de al menos 1.0 (calidad académica aceptable o superior).
- Artículos con baja correlación temática o metodología insuficiente se descartan de forma automática, dejando constancia del motivo.

### E. Glosario de Etiquetas y Tipologías en los Reportes

#### 1. Motores de Decisión (`Motor de Decisión`)
- **`typesafe_jev`:** Modelo System One de TypeSafe AI con 32K tokens de contexto.
- **`unsloth_laya`:** Modelo de decisión local Unsloth Laya en GPU (512-1024 tokens).
- **`heuristic_academic`:** Evaluador semántico por facetas académicas (autónomo / sin API).

#### 2. Tipologías de Evidencia (`Tipo de Evidencia`)
- **`theoretical` (Marco Teórico / Arquitectura y Revisión de Literatura):** Artículos dedicados a fundamentos teóricos, arquitecturas formales, metodologías algorítmicas, estándares o revisiones sistemáticas de literatura.
- **`case_study` (Estudio de Caso / Implementación Aplicada):** Investigaciones que documentan implementaciones reales, despliegues experimentales, prototipos o estudios de caso aplicados en el dominio consultado.
- **`survey_or_data` (Estudio Cuantitativo / Benchmarks y Métricas):** Artículos basados en evaluaciones cuantitativas, benchmarks, análisis empírico de datasets, métricas de rendimiento o encuestas sistemáticas.
- **`irrelevant` (No Relevante / Fuera de foco):** Documentos descartados por pertenecer a otros dominios o no aportar a la pregunta de investigación.

---

## 4. Seguridad y Cero Riesgo de Malware

Descargar y ejecutar archivos PDF arbitrarios de internet representa vectores de ataque conocidos (exploits de Adobe/PDF, macros incrustadas o scripts maliciosos). Thesis Consensus garantiza **100% de inmunidad**:

1. **Sin Almacenamiento en Disco de Binarios:** No se crea ningún archivo binario ejecutable ni archivo `.pdf` temporal en tu sistema de archivos.
2. **Procesamiento Estrictamente en Memoria:** Las solicitudes a PDFs abiertos se descargan como un flujo de bytes en `io.BytesIO` y son leídas por el analizador en memoria `pypdf`, el cual solo extrae cadenas de texto plano UTF-8 y descarta por diseño scripts, formularios y acciones automáticas.
3. **Sanitización HTML:** Al procesar páginas web, se eliminan todas las etiquetas `<script>`, `<style>`, `<iframe>` y manejadores de eventos JavaScript.
4. **Bases Indexadas Confiables:** Las fuentes provienen exclusivamente de las APIs académicas oficiales (OpenAlex y Crossref).

---

## 5. Auditoría Científica, Cero Alucinación y Estándar APA 7ma Edición

A diferencia de los asistentes que generan párrafos sintetizados o paráfrasis automáticas (propensas a mezclar idiomas o alucinar afirmaciones), **Thesis Consensus** opera como un **motor de recuperación, evaluación probabilística y auditoría científica estricta**:

- **Cero Texto Sintético:** No genera párrafos simulados. Su objetivo es proporcionar datos científicos 100% verificables, citas exactas y cálculos de afinidad para que tú o un agente redactor independiente redacte el marco teórico a su manera.
- **Auditoría Textual Literal:** Para cada artículo aprobado, extrae la **cita textual literal en inglés** (`cita_textual_literal`) directamente de la sección de resultados del PDF o del abstract oficial, indicando su procedencia exacta (`ubicacion_fuente`).
- **Citación APA 7ma Edición Automatizada:** Genera de forma matemática las citas narrativas (p. ej. `Sarwar et al. (2023)`), las citas parentéticas (p. ej. `(Sarwar et al., 2023)`), la entrada BibTeX y la referencia bibliográfica completa en sentence case.

---

## 6. `evidencia.json`: API Estructurada para Agentes Redactores

Cada carpeta temática incluye un archivo `evidencia.json` diseñado específicamente para que puedas dárselo a un agente LLM de redacción (ChatGPT, Claude, Antigravity, etc.) con una instrucción como:

> *"Basándote en este archivo `evidencia.json`, redacta la sección de fundamentos teóricos sobre [Tema]. Utiliza las citas narrativas y parentéticas en formato APA 7 indicadas en `citacion_apa7` y fundamenta cada afirmación con la `cita_textual_literal` y el `contenido_sustantivo_extracto`."*

### Estructura de `evidencia.json`:
```json
{
  "proyecto": "tesis_marco_teorico",
  "tema_investigacion": "How is IT Service Management (ITSM) or ITIL implemented in higher education...",
  "seccion_tesis": "2.2.1.1. Gestión de servicios e incidencias de TI (ITSM / Help Desk)",
  "resumen_evaluacion": {
    "total_candidatos_evaluados": 8,
    "papers_aprobados_conservados": 5,
    "papers_descartados": 3,
    "umbral_minimo_exigido": 0.8
  },
  "evidencias_conservadas": [
    {
      "titulo": "Digital Transformation of Public Sector Governance With IT Service Management–A Pilot Study",
      "primer_autor": "Sarwar",
      "año": 2023,
      "doi": "https://doi.org/10.1109/access.2023.3237550",
      "tipo_acceso": "open_access_pdf",
      "citacion_apa7": {
        "cita_narrativa": "Sarwar et al. (2023)",
        "cita_parentetica": "(Sarwar et al., 2023)",
        "referencia_completa": "Sarwar, M. I., ... (2023). ... IEEE Access, 11, 6490–6512.",
        "bibtex": "@article{sarwar_2023_digital, ...}"
      },
      "evaluacion_decision": {
        "motor_decision": "typesafe_jev",
        "probabilidad_relevancia": 0.916,
        "tipo_evidencia": "theoretical",
        "rigor_metodologico": 1.78,
        "justificacion_decision": "Decisión TypeSafe Jev: P(relevancia)=91.6% (Umbral: 80%, Confianza: 1.00). Tipo=theoretical, Rigor=1.8/3.0. Aceptado con alta afinidad"
      },
      "cita_textual_literal": "A well-implemented ITSM delivery system improves the quality of IT services...",
      "ubicacion_fuente": "Sección de Resultados / Hallazgos del Artículo Completo (Open Access PDF)",
      "contenido_sustantivo_extracto": "Information Technology or IT is a combination of technology itself..."
    }
  ],
  "papers_descartados": [
    {
      "titulo": "Governance Mechanisms in Higher Education",
      "motivo": "No superó el umbral mínimo exigido (80% - 85%)"
    }
  ]
}
```

---

## 7. Configuración Centralizada (`constants.py` y `.env`)

Todas las opciones globales se configuran en [`thesis_consensus/constants.py`](thesis_consensus/constants.py):

| Variable | Valor por Defecto | Propósito |
| :--- | :--- | :--- |
| `DEFAULT_DECISION_ENGINE` | `"typesafe_jev"` | Motor de decisión predeterminado (TypeSafe AI Jev - 32K Contexto) |
| `DEFAULT_LANGUAGE` | `"es"` | Idioma para citas y etiquetas APA 7 |
| `DEFAULT_RELEVANCE_THRESHOLD` | `0.80` (80%) | Umbral de aprobación estándar del modelo de decisión |
| `STRICT_RELEVANCE_THRESHOLD` | `0.85` (85%) | Umbral estricto para máxima rigurosidad |
| `MINIMUM_RIGOR_SCORE` | `1.0 / 3.0` | Calidad metodológica mínima exigida (1.0 = referencia académica aceptable) |
| `TYPESAFE_DEFAULT_URL` | `https://api.typesafe.ai/v1/systemone` | Endpoint del modelo de decisión Jev de TypeSafe AI |
| `DEFAULT_JEV_MODEL` | `jev-latest` | Identificador del modelo Jev |
| `DEFAULT_MIN_PUBLICATION_YEAR`| `2015` | Garantiza literatura actualizada de los últimos años |
| `DEFAULT_SEARCH_LIMIT` | `15` | Cantidad de papers candidatos a explorar por tema |
| `DEFAULT_OUTPUT_DIR` | `"outputs"` | Carpeta raíz donde se aíslan las salidas por proyecto |
| `DEFAULT_PROJECT_NAME` | `"general"` | Proyecto por defecto cuando no se especifica `--project` |

### Autenticación y Variables de Entorno (`.env`)
Configura tus credenciales en el archivo `.env` en la raíz (incluido en `.gitignore` para proteger tus claves):
```bash
# TypeSafe AI Jev API (Recomendado - 32K Contexto)
TYPESAFE_API_KEY=apikey_tu_clave_aqui
TYPESAFE_API_URL=https://api.typesafe.ai/v1/systemone
TYPESAFE_MODEL=jev-latest

# Unsloth Laya local (Opcional - soporta UNSLOTH_API_URL y UNSLOTH_URL)
UNSLOTH_API_KEY=sk-unsloth-local
UNSLOTH_API_URL=http://localhost:8888/v1/systemone
```

---

## 8. Modos de Uso y Ejecución por Lote (Batch)

### A. Aislar cada proyecto con `--project` (Recomendado)
Para reutilizar este repositorio en múltiples investigaciones sin mezclar resultados, especifica siempre `--project` (o `-p`). Cada proyecto crea su propia carpeta aislada dentro de `outputs/<proyecto>/`:

```bash
# Nuevo proyecto (ejemplo: preprocesador)
python main.py --project preprocesador --topic "How do data preprocessing pipelines normalize missing values in time-series sensors?" --threshold 0.80

# Otro proyecto cargando temas desde un archivo
python main.py --project tesis_marco_teorico --file queries.txt --threshold 0.80

# Guardar en una ruta base personalizada
python main.py --output-dir ./mis_proyectos --project proyecto_3 --topic "..."

# Listar los proyectos existentes en outputs/ y su cantidad de temas
python main.py --list-projects
```

> [!IMPORTANT]
> **Guía para Agentes de IA y Reutilización Multi-Proyecto:** Si eres un agente de IA invocado desde otra conversación o proyecto para buscar literatura usando este repositorio, **SIEMPRE** debes pasar `--project <nombre_del_proyecto>` (o `--output-dir <ruta>`) al ejecutar `main.py` o `run_batch_thesis.py`. Nunca guardes nuevos temas dentro de la carpeta de otro proyecto existente ni dejes archivos de resultados sueltos en la raíz del repositorio.

### B. Ejecutar Preguntas desde un Archivo (`queries.txt`) o JSON de Proyecto
El repositorio incluye un archivo [`queries.txt`](queries.txt) de ejemplo listo para ejecutar:
```bash
python main.py --project tesis_marco_teorico --file queries.txt --threshold 0.80
```
También puedes ejecutar planes JSON estructurados por secciones mediante `run_batch_thesis.py`:
```bash
python run_batch_thesis.py --project tesis_marco_teorico
```

### C. Evaluar Múltiples Preguntas en un Solo Comando
```bash
python main.py --project tesis_marco_teorico --topic \
  "How is IT Service Management (ITSM) or ITIL implemented in higher education institutions and university help desks?" \
  "What are the challenges, ticket volume overloads, and bottlenecks in university IT support and help desk services?" \
  --threshold 0.80
```

### D. Menú Visual Interactivo
El menú interactivo muestra los proyectos existentes y te solicita el nombre de carpeta del proyecto antes de ejecutar las consultas:
```bash
python main.py --interactive
```

---

## 9. Organización Estructurada de Salidas (`outputs/`)

Los resultados se organizan **estrictamente aislados por proyecto** dentro de `outputs/<proyecto>/` (si no se especifica `--project`, se usa `outputs/general/` para no contaminar otros proyectos):

```text
outputs/
├── tesis_marco_teorico/
│   ├── queries.json
│   ├── COMPILACION_RESULTADOS_MARCO_TEORICO.md
│   └── tema_<slug>/
│       ├── fundamentos_teoricos.md   # Reporte Markdown con tablas de decisión y evidencias auditadas
│       ├── referencias.bib          # Bibliografía BibTeX deduplicada del tema
│       └── evidencia.json           # JSON estructurado para el agente redactor
├── preprocesador/
│   └── tema_<slug>/
│       ├── fundamentos_teoricos.md
│       ├── referencias.bib
│       └── evidencia.json
└── general/
    └── tema_<slug>/
```

---

## 10. Tipado Estricto (Cero Any) y Pruebas Unitarias

El código fue diseñado bajo las mejores prácticas de ingeniería de software en Python:
- **Cero uso de `Any`:** Cada estructura, diccionario y parámetro en `thesis_consensus` (incluido `typesafe_jev.py`) y `tests` posee tipos concretos (`str`, `int`, `float`, `object`, `Author`, `PaperMetadata`, `DecisionEvaluation`, etc.).
- **Validación con Mypy:**
  ```bash
  mypy thesis_consensus tests
  # Resultado: Success: no issues found
  ```
- **Pruebas Unitarias Automatizadas:**
  ```bash
  python -m unittest discover -v tests
  # Resultado: Ran 16 tests ... - OK
  ```
