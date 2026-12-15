"""Mini-proyecto AWS: S3 -> Lambda -> S3, con logs en CloudWatch.

Flujo:
1. Se sube un CSV de ventas a s3://<bucket>/input/
2. S3 dispara esta Lambda.
3. La Lambda limpia filas sucias, agrega totales por categoria y
   escribe el resultado en s3://<bucket>/output/<nombre>.json
4. Cada paso se registra como JSON en stdout, que Lambda envia a
   CloudWatch Logs automaticamente.

La logica de limpieza/agregacion es Python puro (sin boto3) para poder
testearla en local sin cuenta de AWS.
"""
import csv
import io
import json
import logging
import os
from collections import defaultdict
from urllib.parse import unquote_plus

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def log_event(event, **fields):
    """Log estructurado: en CloudWatch se puede filtrar por campo."""
    logger.info(json.dumps({"event": event, **fields}))


def process_csv_text(text):
    """Limpia un CSV de ventas y agrega totales por categoria.

    Descarta filas sin categoria, sin importe o con importe no numerico.
    Devuelve (totales, filas_validas, filas_descartadas).
    """
    totals = defaultdict(float)
    valid = 0
    discarded = 0
    reader = csv.DictReader(io.StringIO(text))
    for row in reader:
        category = (row.get("category") or "").strip().lower()
        raw_amount = (row.get("amount") or "").strip()
        if not category or not raw_amount:
            discarded += 1
            continue
        try:
            amount = float(raw_amount.replace(",", "."))
        except ValueError:
            discarded += 1
            continue
        totals[category] += amount
        valid += 1
    rounded = {k: round(v, 2) for k, v in sorted(totals.items())}
    return rounded, valid, discarded


def build_result(source_key, totals, valid, discarded):
    return {
        "source": source_key,
        "totals_by_category": totals,
        "grand_total": round(sum(totals.values()), 2),
        "rows_valid": valid,
        "rows_discarded": discarded,
    }


def handle_record(s3_client, bucket, key):
    log_event("processing_started", bucket=bucket, key=key)
    obj = s3_client.get_object(Bucket=bucket, Key=key)
    text = obj["Body"].read().decode("utf-8")
    totals, valid, discarded = process_csv_text(text)
    result = build_result(key, totals, valid, discarded)

    output_key = "output/" + os.path.splitext(os.path.basename(key))[0] + ".json"
    s3_client.put_object(
        Bucket=bucket,
        Key=output_key,
        Body=json.dumps(result, indent=2).encode("utf-8"),
        ContentType="application/json",
    )
    log_event(
        "processing_finished",
        bucket=bucket,
        key=key,
        output_key=output_key,
        rows_valid=valid,
        rows_discarded=discarded,
        grand_total=result["grand_total"],
    )
    return result


def lambda_handler(event, context=None, s3_client=None):
    """Punto de entrada de Lambda. s3_client es inyectable para tests."""
    if s3_client is None:
        import boto3  # incluido en el runtime de Lambda

        s3_client = boto3.client("s3")

    results = []
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = unquote_plus(record["s3"]["object"]["key"])
        if not key.startswith("input/"):
            log_event("skipped", bucket=bucket, key=key, reason="not_in_input_prefix")
            continue
        results.append(handle_record(s3_client, bucket, key))
    return {"processed": len(results), "results": results}
