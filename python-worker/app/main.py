from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from .celery_app import convert_job
from .config import settings
from .modules import dxf  # noqa: F401
from .modules.base import supported_formats

app = FastAPI(title="Textile conversion service")


def require_token(authorization: str = Header(default="")) -> None:
    if not settings.internal_api_token or authorization != f"Bearer {settings.internal_api_token}":
        raise HTTPException(status_code=401, detail="unauthorized")


class JobIn(BaseModel):
    job_id: str
    input_key: str
    input_format: str
    output_format: str


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/formats", dependencies=[Depends(require_token)])
def formats():
    return supported_formats()


@app.post("/jobs", status_code=202, dependencies=[Depends(require_token)])
def create_job(job: JobIn):
    task = convert_job.delay(job.job_id, job.input_key, job.input_format, job.output_format)
    return {"task_id": task.id}
