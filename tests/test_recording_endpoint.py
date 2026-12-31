import pytest
from fastapi import HTTPException
from fastapi.responses import FileResponse
from urllib.parse import parse_qs, urlparse

import api


def test_delete_workspace_reports_removed_records_and_keeps_recordings(monkeypatch):
    monkeypatch.setattr(api, "delete_company", lambda company_id: 3)

    result = api.delete_company_endpoint("Acme")

    assert result == {
        "company_id": "Acme",
        "deleted_interviews": 3,
        "recordings_kept": True,
    }


def test_delete_workspace_returns_not_found_for_unknown_company(monkeypatch):
    monkeypatch.setattr(api, "delete_company", lambda company_id: 0)

    with pytest.raises(HTTPException) as error:
        api.delete_company_endpoint("missing")

    assert error.value.status_code == 404


def test_insights_response_includes_timestamp_and_recording_link(monkeypatch):
    monkeypatch.setattr(
        api,
        "get_insights",
        lambda _: [(
            7, "interview-1", "pain_point", "Slow delivery", "medium",
            "It took too long.", 12.5, 16.0, "segment", "Cached suggestion",
            "D:\\uploads\\audio.wav",
        )],
    )

    result = api.insights("Acme & Co")[0]

    assert result["id"] == 7
    assert result["evidence_start"] == 12.5
    assert result["evidence_end"] == 16.0
    assert result["recommendation"] == "Cached suggestion"
    assert result["recording_type"].startswith("audio/")
    assert parse_qs(urlparse(result["recording_url"]).query) == {
        "company_id": ["Acme & Co"],
        "interview_id": ["interview-1"],
    }


def test_recording_endpoint_serves_files_from_upload_directory(tmp_path, monkeypatch):
    uploads = tmp_path / "downloads"
    uploads.mkdir()
    recording = uploads / "sample.wav"
    recording.write_bytes(b"audio")
    monkeypatch.setattr(api, "UPLOADS", uploads)
    monkeypatch.setattr(api, "get_recording_path", lambda *_: str(recording))

    response = api.recording("company", "interview")

    assert isinstance(response, FileResponse)
    assert response.headers["content-type"].startswith("audio/")
    assert response.headers["content-disposition"].startswith("inline;")


def test_recording_endpoint_rejects_paths_outside_upload_directory(tmp_path, monkeypatch):
    uploads = tmp_path / "downloads"
    uploads.mkdir()
    outside_recording = tmp_path / "private.wav"
    outside_recording.write_bytes(b"not downloadable")
    monkeypatch.setattr(api, "UPLOADS", uploads)
    monkeypatch.setattr(api, "get_recording_path", lambda *_: str(outside_recording))

    with pytest.raises(HTTPException) as error:
        api.recording("company", "interview")

    assert error.value.status_code == 404
