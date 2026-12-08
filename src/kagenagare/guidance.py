"""Plain-language explanations and official-documentation links per failure category.

Links were checked to exist on 2026-12-08 (see docs/research.md). Titles describe the page in
plain words; they are not guaranteed to match the vendor's wording or to stay valid forever.
"""

from __future__ import annotations

from .models import Category, Cloud

# category -> (English, Spanish): what it means in simple terms
PLAIN: dict[Category, tuple[str, str]] = {
    Category.PERMISSION: (
        (
            "The job could start, but the account it runs as is not allowed to use something it "
            "needs, such as a storage bucket, a table or a secret. Your data is not damaged: the "
            "door is simply locked for this account."
        ),
        (
            "El trabajo pudo arrancar, pero la cuenta con la que corre no tiene permiso para usar "
            "algo que necesita, como un bucket, una tabla o un secreto. Tus datos no están dañados: "
            "la puerta está cerrada para esa cuenta."
        ),
    ),
    Category.OUT_OF_MEMORY: (
        (
            "The job tried to hold more data in memory than the machines it runs on can. This often "
            "happens when a few pieces of data are much bigger than the rest, or when too much is "
            "loaded at once."
        ),
        (
            "El trabajo intentó tener en memoria más datos de los que caben en sus máquinas. Suele "
            "pasar cuando unos pocos datos son mucho más grandes que el resto, o cuando se carga "
            "demasiado de golpe."
        ),
    ),
    Category.SCHEMA: (
        (
            "The shape of the incoming data (its columns and their types) is different from what the "
            "job expects. Most likely someone added, removed or renamed a column upstream."
        ),
        (
            "La forma de los datos que llegan (columnas y tipos) no es la que el trabajo espera. Lo "
            "más probable es que alguien añadió, quitó o renombró una columna en el origen."
        ),
    ),
    Category.TIMEOUT: (
        (
            "Something took longer than the time the job was allowed. There may be more data than "
            "before, or a system the job waits for is slow or stuck."
        ),
        (
            "Algo tardó más del tiempo permitido. Puede haber más datos que antes, o un sistema que "
            "el trabajo espera está lento o bloqueado."
        ),
    ),
    Category.THROTTLING: (
        (
            "A cloud service told the job to slow down, or you have used up an allowance (a quota). "
            "The job asked for more than the limit allows at that moment."
        ),
        (
            "Un servicio de la nube le pidió al trabajo que fuera más despacio, o agotaste una "
            "asignación (una cuota). El trabajo pidió más de lo que el límite permite en ese momento."
        ),
    ),
    Category.NETWORK: (
        (
            "The job could not reach another system it needs. The usual causes are a firewall, a "
            "private-network setting, a wrong name (DNS) or a service that was down."
        ),
        (
            "El trabajo no pudo llegar a otro sistema que necesita. Las causas habituales son un "
            "firewall, una configuración de red privada, un nombre (DNS) incorrecto o un servicio "
            "caído."
        ),
    ),
    Category.MISSING_RESOURCE: (
        (
            "The job looked for a file, table or other resource that is not there. It may have been "
            "moved, renamed or deleted, or it did not exist yet when the job started."
        ),
        (
            "El trabajo buscó un archivo, tabla u otro recurso que no está. Puede haberse movido, "
            "renombrado o borrado, o no existir todavía cuando el trabajo arrancó."
        ),
    ),
    Category.DATA_QUALITY: (
        (
            "Some of the data itself cannot be used: empty where a value is required, duplicated or "
            "damaged. The job stopped instead of loading bad data."
        ),
        (
            "Parte de los datos no se puede usar: vacíos donde se exige un valor, duplicados o "
            "dañados. El trabajo se detuvo en lugar de cargar datos malos."
        ),
    ),
    Category.CONFIG: (
        (
            "A setting of the job is missing, wrong or no longer supported, for example a parameter, "
            "a version or a library."
        ),
        (
            "Un ajuste del trabajo falta, es incorrecto o ya no se soporta; por ejemplo un "
            "parámetro, una versión o una librería."
        ),
    ),
    Category.UNKNOWN: (
        (
            "Kagenagare did not recognise this error. That does not mean it is rare: the message "
            "just does not match its built-in patterns. Read the full logs for this run and, if you "
            "wish, try the optional AI mode (--llm)."
        ),
        (
            "Kagenagare no reconoció este error. No significa que sea raro: el mensaje simplemente "
            "no coincide con sus patrones. Lee los logs completos de esta ejecución y, si quieres, "
            "prueba el modo opcional de IA (--llm)."
        ),
    ),
}

_B = "https://docs.aws.amazon.com/glue/latest/dg/"
_M = "https://learn.microsoft.com/en-us/azure/data-factory/"
_G = "https://cloud.google.com/dataflow/"
_ARM = "https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/"

Ref = tuple[str, str]
# (category, cloud) -> official pages worth reading, most useful first
DOCS: dict[tuple[Category, Cloud], list[Ref]] = {
    (Category.PERMISSION, Cloud.AWS): [
        ("Identity and access management for AWS Glue", _B + "security-iam.html"),
        ("Troubleshooting AWS Glue", _B + "troubleshooting-glue.html"),
    ],
    (Category.PERMISSION, Cloud.AZURE): [
        ("Managed identity in Azure Data Factory", _M + "data-factory-service-identity"),
        ("Troubleshoot Data Factory", _M + "data-factory-troubleshoot-guide"),
    ],
    (Category.PERMISSION, Cloud.GCP): [
        ("Access control with IAM for Dataflow", _G + "docs/concepts/access-control"),
        ("Troubleshoot Dataflow errors", _G + "docs/guides/common-errors"),
    ],
    (Category.OUT_OF_MEMORY, Cloud.AWS): [
        (
            "Debugging out-of-memory errors in AWS Glue",
            _B + "monitor-profile-debug-oom-abnormal.html",
        ),
        ("Configuring Spark job properties", _B + "add-job.html"),
    ],
    (Category.OUT_OF_MEMORY, Cloud.AZURE): [
        ("Troubleshoot mapping data flows", _M + "data-flow-troubleshoot-guide"),
        ("Troubleshoot Data Factory", _M + "data-factory-troubleshoot-guide"),
    ],
    (Category.OUT_OF_MEMORY, Cloud.GCP): [
        ("Troubleshoot Dataflow out-of-memory errors", _G + "docs/guides/troubleshoot-oom"),
        ("Troubleshoot Dataflow errors", _G + "docs/guides/common-errors"),
    ],
    (Category.SCHEMA, Cloud.AWS): [
        ("Troubleshooting AWS Glue", _B + "troubleshooting-glue.html"),
        ("Job monitoring and debugging", _B + "monitor-profile-glue-job-cloudwatch-metrics.html"),
    ],
    (Category.SCHEMA, Cloud.AZURE): [
        (
            "Schema and data type mapping in copy activity",
            _M + "copy-activity-schema-and-type-mapping",
        ),
        ("Troubleshoot mapping data flows", _M + "data-flow-troubleshoot-guide"),
    ],
    (Category.SCHEMA, Cloud.GCP): [
        ("Troubleshoot Dataflow errors", _G + "docs/guides/common-errors"),
        ("Troubleshoot and debug pipelines", _G + "docs/guides/troubleshooting-your-pipeline"),
    ],
    (Category.TIMEOUT, Cloud.AWS): [
        ("Configuring Spark job properties (timeout)", _B + "add-job.html"),
        ("Job monitoring and debugging", _B + "monitor-profile-glue-job-cloudwatch-metrics.html"),
    ],
    (Category.TIMEOUT, Cloud.AZURE): [
        ("Troubleshoot Data Factory", _M + "data-factory-troubleshoot-guide"),
        ("Troubleshoot connectors", _M + "connector-troubleshoot-guide"),
    ],
    (Category.TIMEOUT, Cloud.GCP): [
        ("Troubleshoot and debug pipelines", _G + "docs/guides/troubleshooting-your-pipeline"),
        ("Troubleshoot Dataflow errors", _G + "docs/guides/common-errors"),
    ],
    (Category.THROTTLING, Cloud.AWS): [
        (
            "AWS Glue endpoints and quotas",
            "https://docs.aws.amazon.com/general/latest/gr/glue.html",
        ),
        ("Troubleshooting AWS Glue", _B + "troubleshooting-glue.html"),
    ],
    (Category.THROTTLING, Cloud.AZURE): [
        (
            "Azure subscription and service limits and quotas",
            _ARM + "azure-subscription-service-limits",
        ),
        ("Troubleshoot connectors", _M + "connector-troubleshoot-guide"),
    ],
    (Category.THROTTLING, Cloud.GCP): [
        ("Dataflow quotas and limits", _G + "quotas"),
        ("Troubleshoot Dataflow errors", _G + "docs/guides/common-errors"),
    ],
    (Category.NETWORK, Cloud.AWS): [
        ("Setting up network access to data stores", _B + "start-connecting.html"),
        ("Troubleshooting AWS Glue", _B + "troubleshooting-glue.html"),
    ],
    (Category.NETWORK, Cloud.AZURE): [
        ("Integration runtime", _M + "concepts-integration-runtime"),
        ("Troubleshoot connectors", _M + "connector-troubleshoot-guide"),
    ],
    (Category.NETWORK, Cloud.GCP): [
        ("Troubleshoot Dataflow networking issues", _G + "docs/guides/troubleshoot-networking"),
        ("Internet access and firewall rules", _G + "docs/guides/routes-firewall"),
    ],
    (Category.MISSING_RESOURCE, Cloud.AWS): [
        ("Troubleshooting AWS Glue", _B + "troubleshooting-glue.html"),
        ("Common setup errors", _B + "glue-troubleshooting-errors.html"),
    ],
    (Category.MISSING_RESOURCE, Cloud.AZURE): [
        ("Troubleshoot connectors", _M + "connector-troubleshoot-guide"),
        ("Troubleshoot Data Factory", _M + "data-factory-troubleshoot-guide"),
    ],
    (Category.MISSING_RESOURCE, Cloud.GCP): [
        ("Troubleshoot Dataflow errors", _G + "docs/guides/common-errors"),
        ("Troubleshoot and debug pipelines", _G + "docs/guides/troubleshooting-your-pipeline"),
    ],
    (Category.DATA_QUALITY, Cloud.AWS): [
        ("Troubleshooting AWS Glue", _B + "troubleshooting-glue.html"),
        ("Job monitoring and debugging", _B + "monitor-profile-glue-job-cloudwatch-metrics.html"),
    ],
    (Category.DATA_QUALITY, Cloud.AZURE): [
        ("Troubleshoot mapping data flows", _M + "data-flow-troubleshoot-guide"),
        (
            "Schema and data type mapping in copy activity",
            _M + "copy-activity-schema-and-type-mapping",
        ),
    ],
    (Category.DATA_QUALITY, Cloud.GCP): [
        ("Troubleshoot Dataflow errors", _G + "docs/guides/common-errors"),
        ("Troubleshoot and debug pipelines", _G + "docs/guides/troubleshooting-your-pipeline"),
    ],
    (Category.CONFIG, Cloud.AWS): [
        ("Configuring Spark job properties", _B + "add-job.html"),
        ("Common setup errors", _B + "glue-troubleshooting-errors.html"),
    ],
    (Category.CONFIG, Cloud.AZURE): [
        ("Troubleshoot Data Factory", _M + "data-factory-troubleshoot-guide"),
        ("Troubleshoot connectors", _M + "connector-troubleshoot-guide"),
    ],
    (Category.CONFIG, Cloud.GCP): [
        ("Troubleshoot Dataflow errors", _G + "docs/guides/common-errors"),
        ("Troubleshoot and debug pipelines", _G + "docs/guides/troubleshooting-your-pipeline"),
    ],
    (Category.UNKNOWN, Cloud.AWS): [
        ("Monitoring AWS Glue", _B + "monitor-glue.html"),
        ("Troubleshooting AWS Glue", _B + "troubleshooting-glue.html"),
    ],
    (Category.UNKNOWN, Cloud.AZURE): [
        ("Visually monitor Data Factory", _M + "monitor-visually"),
        ("Troubleshoot Data Factory", _M + "data-factory-troubleshoot-guide"),
    ],
    (Category.UNKNOWN, Cloud.GCP): [
        ("Troubleshoot and debug pipelines", _G + "docs/guides/troubleshooting-your-pipeline"),
        ("Troubleshoot Dataflow errors", _G + "docs/guides/common-errors"),
    ],
}


def explain(category: Category, lang: str = "en") -> str:
    en, es = PLAIN[category]
    return es if lang == "es" else en


def references(category: Category, cloud: Cloud) -> list[dict[str, str]]:
    return [{"title": t, "url": u} for t, u in DOCS.get((category, cloud), [])]
