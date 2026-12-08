# Investigación y fuentes

[English](research.md) · **Español**

Cada comando, lista de estados y decisión de privacidad de Kagenagare tiene una fuente pública. Aquí están, con cómo se comprobó cada una y qué **no** se verificó. Revisado el 2026-12-08.

## 1. De dónde salen los datos del fallo

| Qué lee Kagenagare | Qué dice la fuente | Fuente | Cómo se comprobó |
| --- | --- | --- | --- |
| Salida de AWS Glue `get-job-runs` (`JobRuns`, `JobRunState`, `ErrorMessage`, `ErrorCode`) | Devuelve las ejecuciones de la más nueva a la más antigua, está paginada y acepta `--max-items`. Los campos los define `JobRun`. | [Referencia CLI](https://docs.aws.amazon.com/cli/latest/reference/glue/get-job-runs.html), [API JobRun](https://docs.aws.amazon.com/glue/latest/webapi/API_JobRun.html) | Opciones confirmadas con la ayuda de la AWS CLI v2.34 real en un equipo local. |
| Estados de Glue tratados como fallo (`FAILED`, `ERROR`, `TIMEOUT`, `STOPPED`, `EXPIRED`) | Los estados finales están en la documentación de Glue. | [Estados de ejecución](https://docs.aws.amazon.com/glue/latest/dg/job-run-statuses.html) | Solo documentación. |
| Ejecuciones de pipeline de Azure Data Factory, filtradas a `Failed` | `query-by-factory` admite `--last-updated-after/before` y `--filters operand=Status operator=Equals values=Failed`. | [az datafactory pipeline-run](https://learn.microsoft.com/en-us/cli/azure/datafactory/pipeline-run), [REST: query by factory](https://learn.microsoft.com/en-us/rest/api/datafactory/pipeline-runs/query-by-factory) | Comprobado con la Azure CLI 2.94.1 real y la extensión `datafactory`: `--help` lista esas opciones y el comando completo lo acepta el analizador de argumentos (luego se detiene en «Please run 'az login'»). Nunca ejecutado contra una factory real. |
| Texto de error por actividad en ADF | `activity-run query-by-pipeline-run --run-id` devuelve actividades con `error.errorCode` y `error.message`. | [az datafactory activity-run](https://learn.microsoft.com/en-us/cli/azure/datafactory/activity-run), [Monitorización programática](https://learn.microsoft.com/en-us/azure/data-factory/monitor-programmatically) | Solo documentación. |
| Estado de un job de GCP Dataflow | `gcloud dataflow jobs describe JOB --region R --format=json` devuelve el job (`currentState`, ...). | [Referencia gcloud](https://docs.cloud.google.com/sdk/gcloud/reference/dataflow/jobs/describe), [Job / JobState](https://cloud.google.com/dataflow/docs/reference/rest/v1b3/projects.jobs) | Comprobado con la Google Cloud CLI 595.0.0 real: existen `describe JOB_ID --region --full` y el comando se acepta (luego se detiene por falta de proyecto). Nunca ejecutado contra un job real. |
| Texto de error de Dataflow | Los mensajes no vienen en la descripción del job. Salen del método REST `jobs.messages.list` como `jobMessages[]` con `messageText` y `messageImportance` (`JOB_MESSAGE_ERROR`, ...). | [jobs.messages.list](https://cloud.google.com/dataflow/docs/reference/rest/v1b3/projects.locations.jobs.messages/list) | La misma `gcloud` no tiene el comando `dataflow logs`, por eso se usa el método REST. Documentación y pruebas unitarias con esa forma; **nunca ejecutado contra un job real**. |

### Guía en lenguaje claro y enlaces a la documentación

Cada diagnóstico trae una explicación corta y hasta dos páginas oficiales por nube (24 páginas distintas: guía de AWS Glue, Microsoft Learn de Data Factory y Google Cloud Dataflow). Las 24 URLs se consultaron el 2026-12-08 y respondieron `200`. Las explicaciones son **redacción propia**, pensada para ser más sencilla que las páginas del proveedor; no son citas ni consejo oficial. Qué página se muestra para cada categoría es una decisión editorial nuestra, no un mapeo del proveedor.

## 2. Decisiones de privacidad y seguridad

| Decisión | Razón | Fuente |
| --- | --- | --- |
| Ocultar secretos y datos personales en toda salida, no solo en `--llm` | Los logs suelen contener secretos y datos personales; registrarlos es una debilidad reconocida (CWE-532) y la guía de logging indica excluirlos u ocultarlos. | [CWE-532](https://cwe.mitre.org/data/definitions/532.html), [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) |
| Página web local sin scripts ni estilos en línea, sin recursos externos, `default-src 'none'` | Una Content Security Policy estricta limita lo que puede hacer contenido inyectado. | [MDN: CSP](https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP) |
| Publicación de confianza en PyPI en vez de un token guardado | Credenciales OIDC de corta vida evitan secretos duraderos en la CI. | [Trusted publishers de PyPI](https://docs.pypi.org/trusted-publishers/) |

Las comprobaciones de Host/Origin y el uso exclusivo de loopback en la web son decisiones propias de endurecimiento, cubiertas por pruebas (`tests/test_ui.py`); no citamos fuente para ellas.

## 3. Convenciones del proyecto

| Decisión | Fuente |
| --- | --- |
| Licencia Apache-2.0 | [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0) |
| Formato del changelog | [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/) |
| Especificación guiada en `specs/` y `.specify/memory/` | [GitHub Spec Kit](https://github.com/github/spec-kit) |
| Empaquetado y lockfile de Python | [uv](https://docs.astral.sh/uv/) |

## 4. Límites conocidos de esta investigación

- Las categorías del clasificador y sus expresiones regulares salen de nuestra lectura de los mensajes de error habituales en las tres nubes. Son una heurística, no una taxonomía publicada, y la confianza no es una probabilidad.
- Los tres comandos se comprobaron con la ayuda y el análisis de argumentos de las CLIs reales, pero ninguno se ejecutó contra una cuenta real, así que no se observaron formas de salida reales.
- Los mensajes de error de Dataflow vía `jobMessages` no se han probado contra un job real.
- `Canceling` de ADF se trata como fallo; su semántica exacta no está confirmada.

¿Una fuente incorrecta o desactualizada? Abre un issue.
