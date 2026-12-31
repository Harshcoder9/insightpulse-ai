
import whisper
import torch
import os
import requests
from typing import Any, cast
from pydub import AudioSegment


# Sarvam sync API accepts audio up to 30 seconds.
# Using 25-second pieces for a safety margin.
SARVAM_PIECE_SECONDS = 25

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
SARVAM_STT_TRANSLATE_URL = (
    "https://api.sarvam.ai/speech-to-text-translate"
)
SARVAM_MODEL = os.getenv("SARVAM_STT_MODEL", "saaras:v2.5")

_model = None


def load_model():

    global _model

    if _model is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"

        print(f"Loading Whisper model: {WHISPER_MODEL} on {device} ...")

        _model = whisper.load_model(
            WHISPER_MODEL,
            device=device
        )

        print("Whisper model loaded.")

    return _model


# --------------------------------
# WHISPER TRANSCRIPTION
# --------------------------------

def transcribe_chunk_whisper_detailed(chunk_path: str) -> dict:

    model = load_model()

    result = model.transcribe(
        chunk_path,
        task="transcribe",
        language="en",
        fp16=torch.cuda.is_available(),
        beam_size=1,
        best_of=1,
    )

    segments = []

    for segment in cast(list[dict[str, Any]], result["segments"]):

        segments.append({
            "start": segment["start"],
            "end": segment["end"],
            "text": segment["text"].strip(),
            "precision": "segment",
        })

    return {
        "text": cast(str, result["text"]).strip(),
        "segments": segments
    }


def transcribe_chunk_whisper(chunk_path: str) -> str:

    result = transcribe_chunk_whisper_detailed(chunk_path)

    return result["text"]


# --------------------------------
# SARVAM TRANSCRIPTION
# --------------------------------

def _send_to_sarvam(piece_path: str) -> str:
    """Send one WAV piece to Sarvam and return its English transcript."""

    headers = {
        "api-subscription-key": SARVAM_API_KEY
    }

    with open(piece_path, "rb") as f:

        files = {
            "file": (
                os.path.basename(piece_path),
                f,
                "audio/wav"
            )
        }

        data = {
            "model": SARVAM_MODEL,
            "with_diarization": "false"
        }

        response = requests.post(
            SARVAM_STT_TRANSLATE_URL,
            headers=headers,
            files=files,
            data=data,
            timeout=120,
        )

    if not response.ok:

        print(f"\nSarvam returned {response.status_code}")
        print(f"Response body: {response.text}\n")

        response.raise_for_status()

    return response.json().get("transcript", "")


def transcribe_chunk_sarvam_detailed(chunk_path: str) -> dict:
    """
    Split audio into 25-second pieces,
    send each piece to Sarvam and retain its time range.
    """

    if not SARVAM_API_KEY:
        raise RuntimeError(
            "SARVAM_API_KEY is not set in environment / .env"
        )

    audio = AudioSegment.from_wav(chunk_path)

    piece_ms = SARVAM_PIECE_SECONDS * 1000

    segments = []

    total_pieces = (
        len(audio) + piece_ms - 1
    ) // piece_ms

    for i, start in enumerate(
        range(0, len(audio), piece_ms)
    ):

        piece = audio[start: start + piece_ms]

        piece_path = f"{chunk_path}_sv_{i}.wav"

        piece.export(piece_path, format="wav")

        try:

            print(
                f"  -> Sarvam piece {i + 1}/{total_pieces} ..."
            )

            text = _send_to_sarvam(piece_path)
            if text:
                segments.append({
                    "start": start / 1000,
                    "end": min(start + piece_ms, len(audio)) / 1000,
                    "text": text.strip(),
                    "precision": "chunk",
                })

        finally:

            if os.path.exists(piece_path):
                os.remove(piece_path)

    return {
        "text": " ".join(segment["text"] for segment in segments),
        "segments": segments,
    }


def transcribe_chunk_sarvam(chunk_path: str) -> str:
    return transcribe_chunk_sarvam_detailed(chunk_path)["text"]


# --------------------------------
# SINGLE CHUNK ROUTER
# --------------------------------

def transcribe_chunk(
    chunk_path: str,
    language: str = "english"
) -> str:

    if language.lower() == "hinglish":

        return transcribe_chunk_sarvam(chunk_path)

    return transcribe_chunk_whisper(chunk_path)


# --------------------------------
# DETAILED FULL TRANSCRIPTION
# --------------------------------

def transcribe_all_detailed(
    chunks: list,
    language: str = "english",
    chunk_duration_seconds: int = 600
) -> dict:

    all_segments = []

    full_transcript = ""

    is_hinglish = language.lower() == "hinglish"

    engine = "Sarvam AI" if is_hinglish else "Whisper"

    print(f"Using {engine} for transcription.")

    for i, chunk in enumerate(chunks):

        print(
            f"Transcribing chunk {i + 1}/{len(chunks)}..."
        )

        # Starting position of current chunk
        # in the original recording.
        chunk_offset = i * chunk_duration_seconds

        if is_hinglish:

            result = transcribe_chunk_sarvam_detailed(chunk)
            full_transcript += result["text"] + " "
            for segment in result["segments"]:
                all_segments.append({
                    **segment,
                    "start": chunk_offset + segment["start"],
                    "end": chunk_offset + segment["end"],
                })

        else:

            result = transcribe_chunk_whisper_detailed(chunk)

            full_transcript += result["text"] + " "

            for segment in result["segments"]:

                all_segments.append({

                    "start": chunk_offset + segment["start"],

                    "end": chunk_offset + segment["end"],

                    "text": segment["text"],
                    "precision": segment.get("precision", "segment"),
                })
    print("Transcription complete.")

    return {

        "text": full_transcript.strip(),

        "segments": all_segments
    }


# --------------------------------
# BACKWARD COMPATIBILITY
# --------------------------------

def transcribe_all(
    chunks: list,
    language: str = "english"
) -> str:

    result = transcribe_all_detailed(
        chunks,
        language
    )

    return result["text"]
