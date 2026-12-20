"""Diagnostic MP3 cache. Keep the original paths readable across transitions."""
from hashlib import sha1, sha256
from io import BytesIO
import re
from threading import Lock

from minio.error import S3Error
from pytune_llm.model_policy import model_for
from pytune_llm.speech import synthesize_mp3, voice_for

_LOCKS = [Lock() for _ in range(64)]


def _slugify(value: str, max_len: int = 120) -> str:
    value = re.sub(r"[^a-z0-9._-]+", "-", value.strip().lower())
    value = re.sub(r"-{2,}", "-", value).strip("-")
    return "default" if value in ("", ".", "..") else value[:max_len]


def object_names(req) -> tuple[str, str]:
    prefix = f"{_slugify(req.category, 40)}/{_slugify(req.lang, 12)}/{_slugify(req.voice, 32)}"
    legacy_key = _slugify(req.key, 160) if req.key else sha1(
        f"{req.text}|{req.lang}|{req.voice}|openai".encode()
    ).hexdigest()
    # Do not let a client-supplied key alone decide which new audio is returned.
    digest = sha256(f"{model_for('TTS_MODEL')}|{voice_for(req.lang)}|{req.text}".encode()).hexdigest()
    return f"{prefix}/{legacy_key}.mp3", f"{prefix}/voxtral/{legacy_key}-{digest}.mp3"


def _exists(client, bucket, name):
    try:
        return client.stat_object(bucket, name).size > 0
    except S3Error as exc:
        if exc.code not in ("NoSuchKey", "NoSuchObject"):
            raise
        return False


def cached_speech(req, client, bucket: str) -> tuple[str, bool, str]:
    legacy, name = object_names(req)
    # Concurrent requests for a cold key must not generate the same MP3 twice.
    with _LOCKS[hash(name) % len(_LOCKS)]:
        if _exists(client, bucket, name):
            return name, True, "mistral"
        if req.provider in ("openai", "auto") and _exists(client, bucket, legacy):
            return legacy, True, "openai"
        audio = synthesize_mp3(req.text, req.lang)
        client.put_object(bucket, name, BytesIO(audio), len(audio), content_type="audio/mpeg")
        return name, False, "mistral"
