from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from mlx_audio.stt import load

from config import settings


_model = None


def get_model():
    global _model
    if _model is None:
        print(f"Loading transcription model: {settings.transcription_model}")
        _model = load(settings.transcription_model)
    return _model


def transcribe(audio: np.ndarray) -> str:
    if audio.size == 0:
        return ""

    audio = np.asarray(audio, dtype=np.float32)

    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            temp_path = Path(temp_file.name)

        sf.write(temp_path, audio, settings.audio_rate, subtype="PCM_16")
        result = get_model().generate(
            str(temp_path),
            language=settings.transcription_language,
            transcript_mode=settings.transcript_mode,
        )
        return result.text.strip()
    except Exception as e:
        print(f"An error occurred during transcription: {e}")
        return ""
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass
