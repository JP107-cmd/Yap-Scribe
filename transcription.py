from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
import mlx_whisper

MODEL_NAME = "mlx-community/parakeet-tdt-0.6b-v2"
RATE = 16000
_model = None


"""def get_model():
    global _model
    if _model is None:
        _model = from_pretrained(MODEL_NAME)
    return _model
"""


def transcribe(audio: np.ndarray) -> str:
    if audio.size == 0:
        return ""

    audio = np.asarray(audio, dtype=np.float32)

    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            temp_path = Path(temp_file.name)

        sf.write(temp_path, audio, RATE, subtype="PCM_16")
        result = mlx_whisper.transcribe(
            str(temp_path),
            path_or_hf_repo="mlx-community/whisper-medium-mlx"
        )
        return result["text"]
    except Exception as e:
        print(f"An error occurred during transcription: {e}")
        return ""
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass 