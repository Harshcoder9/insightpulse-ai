from contextlib import asynccontextmanager
import mimetypes
import os
import shutil
import uuid
from pathlib import Path
from typing import AsyncIterator
from urllib.parse import urlencode

from dotenv import load_dotenv
load_dotenv()  # baaki imports se pehle

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from main import run_pipeline
from Video_Project.rag_engine import generate_recommendation
from Video_Project.db import (
    create_tables,
    get_companies,
    delete_company,
    get_insight_for_recommendation,
    get_insights,
    get_recording_path,
    save_recommendation,
)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    create_tables()
    yield


app = FastAPI(lifespan=lifespan)
frontend_origin = os.getenv("FRONTEND_ORIGIN")
if frontend_origin:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[frontend_origin.rstrip("/")],
        allow_methods=["*"],
        allow_headers=["*"],
    )

UPLOADS = Path("downloads")
UPLOADS.mkdir(exist_ok=True)


@app.get("/api/companies")
def companies():
    return get_companies()


@app.delete("/api/companies/{company_id}")
def delete_company_endpoint(company_id: str):
    deleted_interviews = delete_company(company_id)
    if not deleted_interviews:
        raise HTTPException(404, "Workspace not found")
    return {
        "company_id": company_id,
        "deleted_interviews": deleted_interviews,
        "recordings_kept": True,
    }


@app.get("/api/insights/{company_id}")
def insights(company_id: str):
    keys = [
        "id", "interview", "category", "insight", "severity", "evidence",
        "evidence_start", "evidence_end", "evidence_precision", "recommendation",
        "recording_path",
    ]
    result = []
    for row in get_insights(company_id):
        item = dict(zip(keys, row))
        recording_path = item.pop("recording_path")
        if recording_path:
            item["recording_url"] = "/api/recording?" + urlencode({
                "company_id": company_id,
                "interview_id": item["interview"],
            })
            item["recording_type"] = mimetypes.guess_type(recording_path)[0] or ""
        else:
            item["recording_url"] = None
            item["recording_type"] = ""
        result.append(item)
    return result


@app.post("/api/insights/{insight_id}/recommendation")
def insight_recommendation(insight_id: int):
    item = get_insight_for_recommendation(insight_id)
    if not item:
        raise HTTPException(404, "Insight not found")
    if item["recommendation"]:
        return {"recommendation": item["recommendation"]}

    recommendation = generate_recommendation(
        item["company_id"],
        item["interview_id"],
        item["category"],
        item["insight"],
        item["evidence"],
    )
    if not save_recommendation(insight_id, recommendation):
        raise HTTPException(404, "Insight no longer exists")
    return {"recommendation": recommendation}


@app.get("/api/recording")
def recording(company_id: str, interview_id: str):
    recording_path = get_recording_path(company_id, interview_id)
    if not recording_path:
        raise HTTPException(404, "Recording not found")

    path = Path(recording_path).resolve()
    try:
        path.relative_to(UPLOADS.resolve())
    except ValueError:
        raise HTTPException(404, "Recording not found")
    if not path.is_file():
        raise HTTPException(404, "Recording not found")

    return FileResponse(
        path,
        filename=path.name,
        media_type=mimetypes.guess_type(path.name)[0] or "application/octet-stream",
        content_disposition_type="inline",
    )


@app.post("/api/process")
def process(
    file: UploadFile = File(...),
    company_id: str = Form(...),
    interview_id: str = Form(...),
    language: str = Form("english"),
):
    path = UPLOADS / f"{uuid.uuid4().hex}{Path(file.filename or '').suffix}"
    with path.open("wb") as out:
        shutil.copyfileobj(file.file, out)
    try:
        result = run_pipeline(
            str(path),
            company_id,
            interview_id,
            language,
            recording_path=str(path.resolve()),
        )
    except Exception as e:
        raise HTTPException(500, str(e))
    return {"count": len(result["insights"])}
