import tempfile
from pathlib import Path

import boto3
from celery import Celery

from .config import settings
from .modules.base import ConversionError
from .pipeline import run_job

celery = Celery(
    "textile", broker=settings.celery_broker_url, backend=settings.celery_result_backend
)
celery.conf.task_time_limit = 600
celery.conf.task_acks_late = True


def _s3():
    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
    )


@celery.task(name="convert_job")
def convert_job(job_id: str, input_key: str, input_format: str, output_format: str) -> dict:
    """Télécharge l'entrée depuis S3, convertit, remonte le résultat et le rapport."""
    s3 = _s3()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        src = work / Path(input_key).name
        s3.download_file(settings.s3_bucket, input_key, str(src))
        try:
            result = run_job(src, input_format, output_format, work)
        except ConversionError as exc:
            return {"job_id": job_id, "status": "error", "error": str(exc)}
        out = result["output_path"]
        output_key = f"outputs/{job_id}/{out.name}"
        s3.upload_file(str(out), settings.s3_bucket, output_key)
    return {
        "job_id": job_id,
        "status": "done",
        "output_key": output_key,
        "report": result["report"],
    }
