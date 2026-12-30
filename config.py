"""Central application configuration.

Environment variables provide lightweight overrides for development and future
GUI settings without requiring code changes. Values can later be persisted by
the GUI without changing the modules that consume them.
"""

from dataclasses import dataclass, field
import os
from pathlib import Path

import pyaudio


PROJECT_ROOT = Path(__file__).resolve().parent


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Settings shared by the audio, model, cleanup, and output layers."""

    # Audio capture
    audio_rate: int = field(default_factory=lambda: _env_int("YAP_AUDIO_RATE", 16_000))
    audio_channels: int = field(default_factory=lambda: _env_int("YAP_AUDIO_CHANNELS", 1))
    audio_frames_per_buffer: int = field(
        default_factory=lambda: _env_int("YAP_AUDIO_FRAMES_PER_BUFFER", 1_024)
    )
    audio_format: int = pyaudio.paInt16

    # Transcription
    transcription_model: str = field(
        default_factory=lambda: os.getenv(
            "YAP_TRANSCRIPTION_MODEL",
            "mlx-community/cohere-transcribe-2.0-nano-8bit",
        )
    )
    transcription_language: str = field(
        default_factory=lambda: os.getenv("YAP_TRANSCRIPTION_LANGUAGE", "en")
    )
    transcript_mode: str = field(
        default_factory=lambda: os.getenv("YAP_TRANSCRIPT_MODE", "verbatim")
    )

    # Text cleanup
    cleanup_model: str = field(
        default_factory=lambda: os.getenv("YAP_CLEANUP_MODEL", "qwen3:1.7b")
    )
    cleanup_keep_alive: str = field(
        default_factory=lambda: os.getenv("YAP_CLEANUP_KEEP_ALIVE", "5m")
    )
    cleanup_options: dict = field(
        default_factory=lambda: {
            "temperature": 0.1,
            "num_ctx": 2_048,
            "num_predict": 256,
            "top_p": 0.9,
        }
    )

    # Application resources and output behavior
    start_sound_path: Path = PROJECT_ROOT / "sound_effects" / "start.wav"
    stop_sound_path: Path = PROJECT_ROOT / "sound_effects" / "stop.wav"
    clipboard_restore_delay: float = 0.3


settings = Settings()
