from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from mlx_audio.stt import load

# Cohere Transcribe 2 Nano: 450M parameters, optimized MLX checkpoint for
# Apple Silicon. The 8-bit checkpoint is a good first balance of size and
# accuracy; we can benchmark 6-bit/4-bit variants later.
MODEL_NAME = "mlx-community/cohere-transcribe-2.0-nano-8bit"
LANGUAGE = "en"
TRANSCRIPT_MODE = "verbatim"
RATE = 16000
_model = None


def get_model():
    global _model
    if _model is None:
        print(f"Loading transcription model: {MODEL_NAME}")
        _model = load(MODEL_NAME)
    return _model


def transcribe(audio: np.ndarray) -> str:
    if audio.size == 0:
        return ""

    audio = np.asarray(audio, dtype=np.float32)

    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            temp_path = Path(temp_file.name)

        sf.write(temp_path, audio, RATE, subtype="PCM_16")
        result = get_model().generate(
            str(temp_path),
            language=LANGUAGE,
            transcript_mode=TRANSCRIPT_MODE,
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
