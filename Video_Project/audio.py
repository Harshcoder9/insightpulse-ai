from pydub import AudioSegment
import yt_dlp
import os
import shutil
from typing import Any, cast

DOWNLOAD_DIR = 'downloads'
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

FFMPEG_DIR = r"C:\Users\harsh\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin"
FFMPEG_PATH = os.path.join(FFMPEG_DIR, "ffmpeg.exe")
FFPROBE_PATH = os.path.join(FFMPEG_DIR, "ffprobe.exe")

if not os.path.isfile(FFMPEG_PATH):
    discovered_ffmpeg = shutil.which("ffmpeg")
    if discovered_ffmpeg:
        FFMPEG_PATH = discovered_ffmpeg
        FFMPEG_DIR = os.path.dirname(discovered_ffmpeg)
        FFPROBE_PATH = os.path.join(FFMPEG_DIR, "ffprobe.exe")

if os.path.isfile(FFMPEG_PATH):
    os.environ["PATH"] = FFMPEG_DIR + os.pathsep + os.environ.get("PATH", "")


if os.path.isfile(FFMPEG_PATH):
    AudioSegment.converter = FFMPEG_PATH
    AudioSegment.ffmpeg = FFMPEG_PATH


def download_youtube_audio(url: str) -> str:
    output_path = os.path.join(DOWNLOAD_DIR, "%(title)s [%(id)s].%(ext)s")
    node_path = shutil.which("node")
    ydl_opts: dict[str, Any] = {
        "format": "bestaudio/best",
        "outtmpl": output_path,
        "noplaylist": True,
        "ffmpeg_location": FFMPEG_DIR if os.path.isdir(FFMPEG_DIR) else None,
        "remote_components": ["ejs:github"],
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
                "preferredquality": "192",
            }
        ],
    }

    if node_path:
        ydl_opts["js_runtimes"] = {"node": {"path": node_path}}

    with yt_dlp.YoutubeDL(cast(Any, ydl_opts)) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)
        base, _ = os.path.splitext(filename)
        wav_path = base + ".wav"

        if os.path.isfile(wav_path):
            return wav_path

        if os.path.isfile(filename):
            return filename

        raise FileNotFoundError(f"Downloaded audio was not found: {filename}")


def convert_to_wav(input_path: str) -> str:
    "convert any audio/video file to WAV format using pydub"
    output_path = os.path.splitext(input_path)[0] + "_converted.wav"
    audio = AudioSegment.from_file(input_path)
    audio = audio.set_channels(1).set_frame_rate(16000)
    audio.export(output_path, format="wav",
                 parameters=["-acodec", "pcm_s16le"])
    return output_path


def chunk_audio(wav_path: str, chunk_mins: int = 10) -> list:
    audio = AudioSegment.from_wav(wav_path)
    chunks_ms = chunk_mins*60*1000

    chunks = []

    for i, start in enumerate(range(0, len(audio), chunks_ms)):
        chunk = audio[start:start+chunks_ms]
        chunk_path = f"{wav_path}_chunk_{i}.wav"
        chunk.export(chunk_path, format="wav")

        chunks.append(chunk_path)

    return chunks


def process_input(source: str) -> list:
    if source.startswith("http://") or source.startswith("https://"):
        print("Detected YouTube URL. Downloading audio...")
        wav_path = download_youtube_audio(source)
    else:
        print("Detected local file. Converting to WAV...")
        wav_path = convert_to_wav(source)

    print("Chunking audio...")
    chunks = chunk_audio(wav_path)
    print(f"Audio ready — {len(chunks)} chunk(s) created.")

    return chunks


if __name__ == "__main__":
    source = input(
        "Enter a YouTube URL or local audio/video file path: ").strip()
    if not source:
        raise SystemExit("No input provided.")
    process_input(source)
