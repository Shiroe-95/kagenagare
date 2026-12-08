"""Spanish translations of the engine's explanatory sentences (UI language support).

Keys are the exact English strings used in ``classify.py``. A test guarantees every
rule sentence has a translation, so adding a rule without translating it fails CI.
"""

from __future__ import annotations

from dataclasses import replace

from .guidance import explain
from .models import Category, Diagnosis

ES: dict[str, str] = {
    # permission_denied
    "The run identity lacks permission on a resource it touches (bucket, table, key, secret).": "La identidad que ejecutó el trabajo no tiene permiso sobre un recurso que usa "
    "(bucket, tabla, clave o secreto).",
    "A role, policy, RBAC assignment or service-account binding changed or expired.": "Un rol, política, asignación RBAC o cuenta de servicio cambió o venció.",
    "Identify the principal that ran the job and the exact resource/action denied.": "Identifica quién ejecutó el trabajo y qué recurso o acción exacta se denegó.",
    "Grant least-privilege access (or fix the trust/assume-role chain) and re-run.": "Concede solo el acceso necesario (o arregla la cadena de confianza/assume-role) "
    "y vuelve a ejecutar.",
    "Check recent IAM / RBAC / org-policy changes in the audit log.": "Revisa en el registro de auditoría los cambios recientes de IAM, RBAC o políticas "
    "de la organización.",
    # out_of_memory
    "Executors/workers ran out of memory (skewed partition, large shuffle, collect, wide join).": "Los ejecutores o workers se quedaron sin memoria (partición desbalanceada, shuffle "
    "grande, collect o join amplio).",
    "Check for data skew and oversized partitions; repartition or salt hot keys.": "Busca datos desbalanceados y particiones demasiado grandes; reparticiona o aplica "
    "«salting» a las claves más frecuentes.",
    "Increase worker/executor memory or worker type, or reduce shuffle partition size.": "Aumenta la memoria o el tipo de worker/ejecutor, o reduce el tamaño de las "
    "particiones de shuffle.",
    "Avoid collect()/toPandas() on large datasets.": "Evita collect() o toPandas() con conjuntos de datos grandes.",
    # schema_mismatch
    "Upstream schema drift: column added, removed, renamed or its type changed.": "El esquema de origen cambió: se añadió, quitó o renombró una columna, o cambió su tipo.",
    "Reader schema differs from writer schema (e.g. Parquet/Avro evolution).": "El esquema de lectura difiere del de escritura (por ejemplo, evolución de Parquet/Avro).",
    "Diff the current source schema against the last successful run.": "Compara el esquema actual del origen con el de la última ejecución exitosa.",
    "Add explicit schema/casting, or enable schema evolution deliberately.": "Define el esquema o los casts de forma explícita, o activa la evolución de esquema "
    "a propósito.",
    "Introduce a data contract check at ingestion.": "Añade una validación de contrato de datos al ingerir.",
    # timeout
    "A dependency, query or cluster startup exceeded its time limit.": "Una dependencia, consulta o el arranque del clúster superó su límite de tiempo.",
    "Data volume grew beyond what the allotted time/resources handle.": "El volumen de datos creció más de lo que el tiempo o los recursos asignados soportan.",
    "Compare run duration against previous successful runs.": "Compara la duración con la de ejecuciones exitosas anteriores.",
    "Check source/sink latency and cluster start time; raise the timeout only with evidence.": "Revisa la latencia del origen y del destino y el tiempo de arranque del clúster; "
    "sube el timeout solo con evidencia.",
    "Partition the workload or add incremental processing.": "Divide la carga o añade procesamiento incremental.",
    # throttling_or_quota
    "API, storage or service quota was exceeded (burst or concurrency).": "Se superó una cuota de API, almacenamiento o servicio (ráfaga o concurrencia).",
    "Add exponential backoff with jitter on the calling step.": "Añade reintentos con espera exponencial y jitter en el paso que hace la llamada.",
    "Stagger schedules / lower parallelism; request a quota increase if sustained.": "Escalona los horarios o baja el paralelismo; pide más cuota si el problema es constante.",
    # network_or_connectivity
    "Network path blocked: VPC/VNet routing, security group/NSG, firewall, DNS or TLS.": "El camino de red está bloqueado: enrutamiento de VPC/VNet, grupo de seguridad/NSG, "
    "firewall, DNS o TLS.",
    "Verify the job's subnet, security group/NSG and DNS can reach the endpoint.": "Verifica que la subred, el grupo de seguridad/NSG y el DNS del trabajo lleguen al endpoint.",
    "Check certificate validity/expiry and private endpoint configuration.": "Revisa la vigencia de los certificados y la configuración del endpoint privado.",
    # missing_resource
    "Input path, table, dataset or linked service no longer exists, or the run is early/late.": "La ruta, tabla, dataset o servicio vinculado ya no existe, o la ejecución corrió "
    "demasiado pronto o demasiado tarde.",
    "Upstream job did not produce its output before this one started.": "El trabajo anterior no generó su salida antes de que este empezara.",
    "Confirm the object exists at run time and the dependency ordering is correct.": "Confirma que el objeto existe al ejecutar y que el orden de dependencias es correcto.",
    "Add a sensor/wait or existence check before the step.": "Añade un sensor, una espera o una comprobación de existencia antes del paso.",
    # data_quality
    "Bad or unexpected records (nulls, duplicates, malformed rows) reached a strict step.": "Registros defectuosos o inesperados (nulos, duplicados, filas mal formadas) llegaron "
    "a un paso estricto.",
    "Quarantine bad records to a dead-letter location and profile them.": "Aparta los registros defectuosos a una ubicación dead-letter y analízalos.",
    "Add validation (expectations/contract) upstream of the failing step.": "Añade validaciones (expectativas o contrato) antes del paso que falla.",
    # configuration_error
    "A parameter, library version or runtime setting is invalid or missing.": "Un parámetro, una versión de librería o un ajuste del entorno es inválido o falta.",
    "Compare job parameters and library versions to the last good run.": "Compara los parámetros y las versiones de librerías con la última ejecución correcta.",
    "Pin dependencies and runtime versions.": "Fija las versiones de las dependencias y del entorno.",
    # unknown
    "Error text did not match any built-in rule.": "El texto del error no coincide con ninguna regla incorporada.",
    "Inspect full logs for the run id; consider running with --llm.": "Revisa los logs completos de esta ejecución; considera usar --llm.",
}


def translate_diagnosis(d: dict, lang: str) -> dict:
    """Return ``d`` with causes/actions/explanation translated for ``lang`` (unknown text stays)."""
    if lang != "es":
        return d
    d = dict(d)
    for key in ("likely_causes", "suggested_actions"):
        d[key] = [ES.get(s, s) for s in d.get(key, [])]
    try:
        d["explanation"] = explain(Category(d.get("category", "")), "es")
    except ValueError:
        pass
    return d


def localize(diagnoses: list[Diagnosis], lang: str) -> list[Diagnosis]:
    """Copies of ``diagnoses`` with their explanatory text in ``lang`` (English is a no-op)."""
    if lang != "es":
        return diagnoses
    return [
        replace(
            d,
            likely_causes=[ES.get(s, s) for s in d.likely_causes],
            suggested_actions=[ES.get(s, s) for s in d.suggested_actions],
            explanation=explain(d.category, "es"),
        )
        for d in diagnoses
    ]
