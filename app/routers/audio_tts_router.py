import logging
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from pytune_configuration.sync_config_singleton import config
from pytune_data.minio_client import MinioClient, minio_client
from app.services.audio_tts_service import cached_speech

router = APIRouter(prefix="/audio/tts", tags=["audio-tts"])
minio_client = minio_client or MinioClient()
TTS_AUDIO_BUCKET = config.PYTUNE_TTS_AUDIO_BUCKET
MINIO_PUBLIC_BASE_URL = getattr(config, "MINIO_PUBLIC_BASE_URL", "https://minio.pytune.com")


class AudioTTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1200)
    lang: str = "en"
    voice: str = "alloy"
    key: str | None = None
    category: str = "system"
    # Already deployed Studio clients send "openai". It allows legacy cache reads only.
    provider: Literal["auto", "mistral", "openai"] = "auto"
    persist: bool = True


@router.post("/speak")
def speak(req: AudioTTSRequest):
    # FastAPI dispatches this blocking MinIO/HTTP handler in its thread pool.
    if not req.persist:
        raise HTTPException(status_code=501, detail="Ephemeral TTS is not implemented yet")
    try:
        name, cached, provider = cached_speech(req, minio_client.client, TTS_AUDIO_BUCKET)
    except Exception as exc:
        logging.getLogger(__name__).warning("Speech unavailable (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Speech unavailable") from exc
    return {
        "audio_url": f"{str(MINIO_PUBLIC_BASE_URL).rstrip('/')}/{TTS_AUDIO_BUCKET}/{name}",
        "cached": cached,
        "provider": provider,
        "voice": req.voice,
        "lang": req.lang,
        "key": req.key or name.rsplit("/", 1)[-1].removesuffix(".mp3"),
        "category": req.category,
        "bucket": TTS_AUDIO_BUCKET,
        "object_name": name,
    }
