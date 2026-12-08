# Guía de uso

[English](usage-guide.md) · **Español**

Guía paso a paso, de cero a un diagnóstico. No se asume más conocimiento que "tengo un pipeline que falló".

## 1. Qué necesitas

- **Python 3.11 o superior** (`python --version` para comprobarlo).
- **La línea de comandos de tu nube**, con la sesión iniciada: AWS CLI (`aws`), Azure CLI (`az`, tras `az login`) o Google Cloud CLI (`gcloud`). Kagenagare nunca inicia sesión en tu nube.
- Permiso para **leer** ejecuciones de pipelines. No se modifica nada.

## 2. Instalar (una sola vez)

```bash
uv tool install git+https://github.com/Shiroe-95/kagenagare
# o: pipx install git+https://github.com/Shiroe-95/kagenagare
kagenagare --version
```

## 3. La forma fácil: la página web

```bash
kagenagare ui
```

El navegador abre una página servida desde tu propio equipo. Después:

1. **Elige tu nube** (AWS, Azure o Google Cloud).
2. **Completa los campos** (nombre del job o factory, región, etc.). La página arma el comando exacto. Los marcadores naranja indican que falta algo; *Copiar* sigue desactivado hasta que esté completo.
3. **Ejecuta el comando** en tu terminal. Guarda un archivo (`runs.json` o `job.json`).
4. **Suelta ese archivo** en la página, o pega su contenido.

Verás una tarjeta por cada ejecución fallida. Lee primero **"Qué hacer ahora"**. Abre *Por qué probablemente pasó* para el razonamiento y *Detalles técnicos* para la evidencia (con los secretos ya ocultos). El icono de engranaje cambia idioma, tema y transparencia. Pulsa `Ctrl+C` en la terminal para detener la página.

¿Quieres verla antes con datos reales? Abre `http://127.0.0.1:8765/#demo-aws` (o `#demo-azure`, `#demo-gcp`).

## 4. Con la línea de comandos

Obtén los datos con la CLI de tu nube y luego diagnostícalos.

**AWS Glue**

```bash
aws glue get-job-runs --job-name mi-job --max-items 50 > runs.json
kagenagare diagnose runs.json
```

**Azure Data Factory** (necesita la extensión `datafactory`: `az extension add --name datafactory`)

```bash
az datafactory pipeline-run query-by-factory --factory-name mi-factory --resource-group mi-grupo \
  --last-updated-after 2026-12-01T00:00:00Z --last-updated-before 2026-12-08T00:00:00Z \
  --filters operand=Status operator=Equals values=Failed > runs.json
kagenagare diagnose runs.json
```

Para el error exacto de una ejecución fallida usa `az datafactory activity-run query-by-pipeline-run ... --run-id <id>` y diagnostica ese archivo.

**Google Cloud Dataflow** (el texto del error vive en otra API)

```bash
curl -s -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://dataflow.googleapis.com/v1b3/projects/MI_PROYECTO/locations/us-central1/jobs/MI_JOB_ID/messages?minimumImportance=JOB_MESSAGE_ERROR" > messages.json
kagenagare diagnose messages.json
```

Sin los mensajes, `gcloud dataflow jobs describe MI_JOB_ID --region us-central1 --format=json` solo da el estado del job y el diagnóstico saldrá `unknown`.

También puedes encadenar sin guardar archivo: `aws glue get-job-runs --job-name mi-job | kagenagare diagnose -`.

> **Windows PowerShell 5.1:** `> archivo` guarda en UTF-16. Kagenagare lo detecta y lo lee, no hace falta convertir nada.

## 5. Cómo leer un resultado

```text
[GCP/dataflow] stream-enrich  run=2026-12-01_00_00_00-123  JOB_STATE_FAILED
  category : throttling_or_quota (90%, rules)
  summary  : GCP dataflow 'stream-enrich' failed: throttling_or_quota.
  cause    : API, storage or service quota was exceeded (burst or concurrency).
  action   : Add exponential backoff with jitter on the calling step.
  action   : Stagger schedules / lower parallelism; request a quota increase if sustained.
```

- **category**: el tipo de problema, con un vocabulario común entre nubes (tabla en el README).
- **90%**: cuánto coincidió el texto del error con una regla. Es una heurística, **no una probabilidad**. Un número bajo (o `unknown`) significa "lee tú los logs completos".
- **cause**: las razones probables. **action**: qué revisar o hacer, en orden.
- `--format markdown` añade la evidencia, listo para pegar en un ticket; `--format json` es para scripts.

## 6. Descargar un informe

En la página web, pulsa **Informe (HTML)**, **Markdown**, **JSON** o **JUnit (CI)** debajo del resumen. Por línea de comandos:

```bash
kagenagare diagnose runs.json --format html --lang es > informe.html
```

Abre `informe.html` en tu navegador: es un solo archivo con una tabla resumen y una tarjeta por ejecución fallida (qué significa en palabras sencillas, qué hacer ahora en pasos numerados, por qué probablemente pasó y enlaces a la documentación oficial con la dirección impresa). Pulsa **Ctrl+P** y elige *Guardar como PDF* para obtener un PDF; el diseño de impresión es negro sobre blanco para que se lea bien en papel y con OCR. Con `--lang en` sale en inglés.

## 7. Códigos de salida

`0` nada falló · `1` hay fallos y se diagnosticaron · `2` entrada inválida (archivo ilegible, JSON inválido, nube no detectada). Usa `--cloud aws|azure|gcp` si la detección falla.

## 8. Privacidad en un minuto

- Por defecto nada sale de tu equipo; Kagenagare nunca llama a una API de nube.
- Secretos, correos, IPs e IDs de cuenta se ocultan en toda salida. Previsualiza con `kagenagare redact archivo.txt`.
- `--llm` es opcional y envía **solo el texto del error ya enmascarado** (más nube, servicio, nombre del pipeline y estado, que no se enmascaran) a la API de Anthropic, con tu `ANTHROPIC_API_KEY`. Si los nombres de tus pipelines son sensibles, no lo uses.
- El enmascarado es por patrones y no es perfecto; revisa antes de compartir un informe fuera de tu organización.

## 9. Cuando algo sale mal

| Mensaje o síntoma | Qué hacer |
| --- | --- |
| `Could not detect the cloud from the input` | El JSON no viene de un comando soportado. Añade `--cloud aws`, `azure` o `gcp`, o reexporta con los comandos de arriba. |
| `cannot read JSON input` | El archivo está vacío o no es JSON (a menudo un error de login guardado en el archivo). Ábrelo y revísalo. |
| El resultado es `unknown` | El texto del error no coincidió con ninguna regla, o el archivo no traía texto de error (típico de un job de Dataflow sin mensajes). Lee los logs o prueba `--llm`. |
| "No failed runs found" | El archivo tiene ejecuciones, pero ninguna en estado fallido. Revisa la ventana de tiempo o el nombre del job. |
| La página no se abre | Ejecuta `kagenagare ui --no-open` y abre la dirección que imprime. Usa `--port` si el 8765 está ocupado. |
| El botón Copiar no hace nada | El navegador bloqueó el portapapeles; la página muestra "Pulsa Ctrl+C" con el comando seleccionado. |

## 10. Automatizarlo

Mira [integrations.md](integrations.md) (en inglés) para ejemplos con Azure DevOps y GitHub Actions. Fuentes de cada comando: [investigacion.md](investigacion.md).
