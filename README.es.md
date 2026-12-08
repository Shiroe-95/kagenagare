<div align="center">

[English](README.md) · **Español**

<img src="assets/banner.svg" alt="Ejecuciones fallidas de tres nubes convergen en un solo diagnóstico" width="100%">

# Kagenagare 影流

**¿Por qué falló mi pipeline de datos? Una respuesta clara para AWS, Azure y Google Cloud.**

Una herramienta de solo lectura, por línea de comandos y con página web local, que lee los datos de fallo que tu nube ya te da, te dice la causa probable en lenguaje claro y lista qué revisar después.

[![CI](https://github.com/Shiroe-95/kagenagare/actions/workflows/ci.yml/badge.svg)](https://github.com/Shiroe-95/kagenagare/actions/workflows/ci.yml)
[![Licencia: Apache-2.0](https://img.shields.io/badge/licencia-Apache--2.0-blue.svg)](LICENSE)
![Python >= 3.11](https://img.shields.io/badge/python-%3E%3D3.11-3776AB)
![Dependencias: 0](https://img.shields.io/badge/dependencias-0-brightgreen)
![Llamadas a la nube: 0](https://img.shields.io/badge/llamadas%20a%20la%20nube-0-brightgreen)

[En 30 segundos](#en-30-segundos) · [Guía de uso](docs/guia-de-uso.md) · [El problema](#el-problema) · [La página web local](#la-página-web-local) · [Instalación](#instalación) · [Inicio rápido](#inicio-rápido) · [Privacidad](#privacidad) · [Fuentes](#investigación-y-fuentes) · [Hoja de ruta](#hoja-de-ruta)

</div>

---

## En 30 segundos

¿Nuevo en esto? Empieza aquí.

- **Un pipeline de datos** es un trabajo automático que mueve y transforma datos (AWS Glue, Azure Data Factory y Google Dataflow son tres muy usados). A veces una ejecución falla y deja un error largo y críptico.
- **El problema:** el mismo tipo de fallo (sin permiso, sin memoria, una columna que cambió, una cuota) se escribe distinto en cada nube, así que necesitas conocer la jerga de cada una para entenderlo.
- **Qué hace Kagenagare:** le das los datos del fallo. Nombra el problema con un vocabulario común, te da las causas probables y lista lo siguiente que conviene revisar.
- **Qué haces tú:** eliges tu nube, completas unos campos, copias el comando que te arma, lo ejecutas en tu propia terminal y sueltas el archivo resultante en la página. Nada que configurar.
- **Qué nunca hace:** no se conecta a tu nube, no cambia nada y no envía datos a ningún sitio, salvo que actives el modo opcional de IA, que solo envía texto con los secretos ocultos.

Piénsalo como un colega que ha visto todo tipo de fallos en todas las nubes y te responde con palabras sencillas.

El nombre 影流 (*kage-nagare*) significa más o menos "flujo de sombra": la parte del flujo de datos que no ves hasta que falla.

**Para quién es:** ingenieros de datos, analistas y personas de guardia que operan pipelines en más de una nube, y cualquiera que herede un pipeline que falla sin conocer los códigos de error de esa nube.

## El problema

Un `AccessDeniedException` de AWS, un `AuthorizationFailed` de Azure y un `PERMISSION_DENIED` de GCP son la misma clase de fallo, pero las herramientas de cada proveedor solo entienden su propio servicio y su propia redacción. Los equipos con varias nubes acaban traduciendo a mano.

No existe una herramienta pequeña, abierta y neutral que tome ejecuciones fallidas de varias nubes y las clasifique en un solo vocabulario. Kagenagare cubre ese hueco: un comando, un conjunto de categorías, un formato de informe, sin importar dónde corrió el pipeline.

| | Consolas de cada nube | Kagenagare |
| --- | --- | --- |
| Funciona en AWS, Azure y GCP | No, una cada una | **Sí** |
| Misma redacción para el mismo problema | No | **Sí** |
| Necesita acceso a tu cuenta cloud | Sí | **No: exportas tú los datos** |
| Funciona sin conexión | No | **Sí** |
| Secretos ocultos en cada informe | n/a | **Sí** |
| Dependencias | n/a | **Cero** |

## La página web local

¿Prefieres hacer clic a escribir? Ejecuta:

```bash
kagenagare ui
```

Se abre una página en tu propio equipo (solo `127.0.0.1`, nada sale de él). Te guía en tres pasos: elige tu nube, **completa unos campos y copia el comando exacto que te arma**, y suelta el archivo que produce. Los resultados muestran primero "qué hacer ahora", con el razonamiento y los detalles técnicos plegados. Está en español e inglés, con tema claro y oscuro y transparencia de vidrio ajustable. Pruébala sin datos reales con `#demo-aws`, `#demo-azure` o `#demo-gcp` al final de la dirección.

## Instalación

> ¿Primera vez? Sigue la [guía de uso paso a paso](docs/guia-de-uso.md).

Kagenagare **aún no está en PyPI**. Instálalo desde GitHub (Python 3.11 o superior):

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

Cada fallo trae una explicación **en palabras sencillas** y enlaces a la **documentación oficial** de la nube (comprobados). Puedes descargar el informe desde la página web o por línea de comandos:

```bash
kagenagare diagnose runs.json --format html --lang es > informe.html   # tarjetas con estilo; Ctrl+P para PDF
kagenagare diagnose runs.json --format junit > junit.xml               # paneles de pruebas de CI
```

El HTML es un solo archivo, sin scripts ni recursos externos, en negro sobre blanco al imprimir para que se lea bien en papel y con OCR. Para automatizarlo hay una GitHub Action (`action.yml`) y una plantilla de Azure Pipelines: [docs/integrations.md](docs/integrations.md).

## Privacidad

- **Solo lectura y sin conexión por defecto:** nunca llama a una API de nube; solo analiza lo que le entregas.
- **Secretos ocultos** (claves, tokens, cadenas de conexión, correos, IPs, IDs de cuenta) en todos los formatos de salida.
- **`--llm` es opcional.** Solo entonces se envía a la API de Anthropic el texto del error ya enmascarado. Con `kagenagare redact archivo.txt` ves exactamente qué se enviaría.
- El enmascarado se basa en patrones y no reconoce todos los formatos posibles. Si tus errores pueden contener secretos poco comunes, no uses `--llm`. Detalles en [Privacy model](README.md#privacy-model) y en [SECURITY.md](SECURITY.md).

## Ejecutarlo automáticamente

Kagenagare usa códigos de salida y stdin, así que funciona en un pipeline programado de Azure DevOps, en GitHub Actions o en cualquier CI: [docs/integrations.md](docs/integrations.md) (en inglés; ejemplos escritos desde la documentación de cada proveedor, aún no ejecutados en cuentas reales).

## Investigación y fuentes

Cada comando, lista de estados y decisión de privacidad tiene una fuente pública (AWS, Microsoft Learn, Google Cloud, CWE, OWASP, MDN), con cómo se comprobó y qué **no** se verificó: [docs/investigacion.md](docs/investigacion.md).

## Hoja de ruta

Planeado, **aún no implementado**: conectores en vivo de solo lectura, un servidor MCP para asistentes de IA, más servicios y reglas aportadas por la comunidad, y publicación en PyPI.

## Contribuir

Lee [CONTRIBUTING.es.md](CONTRIBUTING.es.md) y el [Código de Conducta](CODE_OF_CONDUCT.md). Añadir una regla o un conector es un cambio pequeño y autocontenido.

## Licencia

[Apache-2.0](LICENSE). Autor: Wilson Vargas Martínez.
