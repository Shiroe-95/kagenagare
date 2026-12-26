<div align="center">

[English](README.md) · **Español**

<img src="assets/banner.svg" alt="Ejecuciones fallidas de tres nubes convergen en un solo diagnóstico" width="100%">

# Kagenagare 影流

**¿Por qué falló mi pipeline de datos?**

Kagenagare lee los datos de fallo que AWS, Azure y Google Cloud ya te entregan y te dice, con palabras sencillas, qué probablemente salió mal y qué revisar primero.

[![CI](https://github.com/Shiroe-95/kagenagare/actions/workflows/ci.yml/badge.svg)](https://github.com/Shiroe-95/kagenagare/actions/workflows/ci.yml)
[![Licencia: Apache-2.0](https://img.shields.io/badge/licencia-Apache--2.0-blue.svg)](LICENSE)
![Python >= 3.11](https://img.shields.io/badge/python-%3E%3D3.11-3776AB)
![Dependencias: 0](https://img.shields.io/badge/dependencias-0-brightgreen)
![Llamadas a la nube: 0](https://img.shields.io/badge/llamadas%20a%20la%20nube-0-brightgreen)

[En 30 segundos](#en-30-segundos) · [Guía de uso](docs/guia-de-uso.md) · [El problema](#el-problema) · [La página web local](#la-página-web-local) · [Instalación](#instalación) · [Inicio rápido](#inicio-rápido) · [Privacidad](#privacidad) · [Fuentes](#investigación-y-fuentes) · [Hoja de ruta](#hoja-de-ruta)

</div>

---

## En 30 segundos

Un pipeline de datos es un trabajo programado que mueve y transforma datos. AWS Glue, Azure Data Factory y Google Dataflow ejecutan muchísimos. Cuando uno falla te llega un error que solo se entiende si ya conoces el vocabulario de esa nube, y el mismo problema se escribe distinto en cada una.

Kagenagare toma los datos del fallo, pone el problema en un conjunto común de categorías, lista las causas probables y te da una lista corta de cosas por revisar, con enlaces a la documentación oficial. Corre en tu equipo, solo lee y no necesita acceso a tu cuenta cloud: tú ejecutas la CLI de tu nube y le pasas el archivo.

En la práctica eliges tu nube, completas unos campos, copias el comando que arma la página, lo ejecutas en tu terminal y sueltas en la página el archivo que genera. No se envía nada a ningún lado salvo que actives el modo opcional de IA, y entonces solo sale texto con los secretos ya ocultos.

Está pensado para quien opera pipelines en más de una nube, o hereda uno roto en una nube que no conoce.

El nombre 影流 (*kage-nagare*) significa más o menos "flujo de sombra": la parte del flujo de datos que solo notas cuando se rompe.

## El problema

Un `AccessDeniedException` de AWS, un `AuthorizationFailed` de Azure y un `PERMISSION_DENIED` de GCP son el mismo tipo de fallo. Las herramientas de cada proveedor solo explican su propio servicio con sus propias palabras, así que los equipos con varias nubes terminan traduciendo a mano.

No encontré una herramienta pequeña, abierta y neutral que tome ejecuciones fallidas de varias nubes y las ordene en un solo vocabulario. Esto es un intento: un comando, un conjunto de categorías, un formato de informe, sin importar dónde corrió el pipeline.

| | Consolas de cada nube | Kagenagare |
| --- | --- | --- |
| Cubre AWS, Azure y GCP | Una cada una | Sí |
| Mismas palabras para el mismo problema | No | Sí |
| Necesita acceso a tu cuenta cloud | Sí | No, exportas tú los datos |
| Funciona sin conexión | No | Sí |
| Instalación | n/a | Sin dependencias |

## La página web local

Si prefieres hacer clic a escribir:

```bash
kagenagare ui
```

Se abre una página en tu propio equipo (solo `127.0.0.1`, nada sale de él) que te guía en tres pasos: eliges tu nube, completas unos campos y copias el comando que arma, y sueltas el archivo que ese comando produce. Los resultados empiezan por "qué hacer ahora"; el razonamiento y los detalles técnicos quedan plegados. Está en español e inglés, tiene tema claro y oscuro, y la transparencia del vidrio se ajusta. Para probarla sin datos reales, añade `#demo-aws`, `#demo-azure` o `#demo-gcp` a la dirección.

## Instalación

> ¿Primera vez? Sigue la [guía de uso paso a paso](docs/guia-de-uso.md).

Kagenagare aún no está en PyPI. Instálalo desde GitHub (Python 3.11 o superior):

```bash
# con uv
uv tool install git+https://github.com/Shiroe-95/kagenagare

# o con pipx
pipx install git+https://github.com/Shiroe-95/kagenagare
```

## Inicio rápido

El repositorio trae tres ejemplos en `tests/fixtures/`, uno por nube:

```bash
uv run kagenagare diagnose tests/fixtures/aws_glue_failed.json
uv run kagenagare diagnose tests/fixtures/azure_adf_failed.json --format markdown
uv run kagenagare diagnose tests/fixtures/gcp_dataflow_failed.json --format json
```

Puedes encadenar la CLI de tu nube directamente:

```bash
aws glue get-job-runs --job-name orders-etl | kagenagare diagnose -
```

Los comandos para Azure y GCP, los formatos de salida, los códigos de salida y las categorías están en el [README en inglés](README.md#producing-the-input).

## Informes y sugerencias

Cada fallo trae una explicación en palabras sencillas y enlaces a la documentación oficial de la nube (comprobados). Puedes descargar el informe desde la página web o por línea de comandos:

```bash
kagenagare diagnose runs.json --format html --lang es > informe.html   # tarjetas con estilo; Ctrl+P para PDF
kagenagare diagnose runs.json --format junit > junit.xml               # paneles de pruebas de CI
```

El HTML es un solo archivo, sin scripts ni recursos externos, en negro sobre blanco al imprimir para que se lea bien en papel y con OCR. Para automatizarlo hay una GitHub Action (`action.yml`) y una plantilla de Azure Pipelines: [docs/integrations.md](docs/integrations.md).

## Usarlo desde un asistente de IA (MCP)

`kagenagare mcp` es un servidor [Model Context Protocol](https://modelcontextprotocol.io/) por
stdio, para que un asistente pida el diagnóstico por sí mismo. En Claude Code:

```bash
claude mcp add kagenagare -- kagenagare mcp
```

En clientes que se configuran con un archivo JSON suele ser:

```json
{ "mcpServers": { "kagenagare": { "command": "kagenagare", "args": ["mcp"] } } }
```

Ofrece una sola herramienta de solo lectura, `diagnose_pipeline_failure`, que recibe la ruta del
JSON exportado (`path`) o el texto (`content`), y opcionalmente `cloud` y `lang`. El servidor no
hace llamadas de red ni usa `--llm`. Devuelve el mismo informe con secretos ocultos que
`--format json`, y **tu asistente enviará ese informe a su propio proveedor de modelos**.
Usa `path` cuando puedas: así el log sin filtrar se lee en tu equipo y no entra en la
conversación. Con `content`, el asistente ya vio el texto original.

## Privacidad

- Solo lectura y sin conexión por defecto: nunca llama a una API de nube; solo analiza lo que le entregas.
- Secretos ocultos (claves, tokens, cadenas de conexión, correos, IPs, IDs de cuenta) en todos los formatos de salida.
- `--llm` es opcional. Solo entonces se envía a la API de Anthropic el texto del error ya enmascarado. Con `kagenagare redact archivo.txt` ves exactamente qué se enviaría.
- El enmascarado se basa en patrones y no reconoce todos los formatos posibles. Si tus errores pueden contener secretos poco comunes, no uses `--llm`. Detalles en [Privacy model](README.md#privacy-model) y en [SECURITY.md](SECURITY.md).

## Ejecutarlo automáticamente

Kagenagare usa códigos de salida y stdin, así que funciona en un pipeline programado de Azure DevOps, en GitHub Actions o en cualquier CI: [docs/integrations.md](docs/integrations.md) (en inglés; ejemplos escritos desde la documentación de cada proveedor, aún no ejecutados en cuentas reales).

## Investigación y fuentes

Cada comando, lista de estados y decisión de privacidad tiene una fuente pública (AWS, Microsoft Learn, Google Cloud, CWE, OWASP, MDN), con cómo se comprobó y qué no se verificó: [docs/investigacion.md](docs/investigacion.md).

## Hoja de ruta

Planeado, aún no implementado: conectores en vivo de solo lectura, más servicios y reglas aportadas por la comunidad, y publicación en PyPI.

## Contribuir

Lee [CONTRIBUTING.es.md](CONTRIBUTING.es.md) y el [Código de Conducta](CODE_OF_CONDUCT.md). Añadir una regla o un conector es un cambio pequeño y autocontenido.

## Licencia

[Apache-2.0](LICENSE). Autor: Wilson Vargas Martínez.
