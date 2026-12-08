# Contribuir a Kagenagare

[English](CONTRIBUTING.md) · **Español**

¡Gracias por querer ayudar! Kagenagare es pequeño a propósito: cero dependencias en tiempo de ejecución, solo lectura y privado por defecto. Las contribuciones deben respetar esos tres principios.

## Entorno

```bash
git clone https://github.com/Shiroe-95/kagenagare
cd kagenagare
uv sync
uv run pytest -q
uv run ruff check . && uv run ruff format --check .
```

Necesitas Python 3.11+ y [uv](https://docs.astral.sh/uv/).

## Qué es fácil de aportar

- **Una regla del clasificador** en `src/kagenagare/classify.py`: patrón, peso, causas y acciones. Añade un caso de prueba. Si la regla trae frases nuevas, añade su traducción en `src/kagenagare/i18n.py` (hay una prueba que falla si falta alguna).
- **Un conector** en `src/kagenagare/connectors/`: normaliza el JSON de la nube a `FailureEvent`. Incluye un fixture anonimizado en `tests/fixtures/`.
- **Mejoras de la página web** en `src/kagenagare/ui/static/`: sin `innerHTML`, sin scripts ni estilos en línea y sin recursos externos (la política CSP lo prohíbe y hay pruebas que lo vigilan).

## Reglas del proyecto

- **Nada de dependencias de ejecución nuevas.** Si de verdad hace falta una, abre primero un issue.
- **Datos de ejemplo siempre ficticios.** Nunca pegues logs reales: reemplaza cuentas, claves, correos y nombres.
- **Todo lo que se imprime o se envía pasa por `redact`.** Si añades una salida nueva, pruébalo.
- Las pruebas y `ruff` deben pasar. No debilites una prueba para que pase.
- Commits pequeños y con mensaje claro (`feat:`, `fix:`, `docs:`, `test:`).

## Reportar un problema

Usa las plantillas de issues. Para vulnerabilidades o secretos que se escapan del enmascarado, **no abras un issue público**: sigue [SECURITY.md](SECURITY.md).
