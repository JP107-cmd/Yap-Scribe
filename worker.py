"""Long-running JSON-lines worker used by the Electron desktop app."""

from __future__ import annotations

import json
import sys
import threading
from contextlib import redirect_stdout

import numpy as np
import pyaudio

from audio import record_audio
from cleanup import clean_text
from config import settings
from write import set_clipboard_text, write

try:
    from transcription import transcribe
    _transcription_import_error = None
except Exception as exc:
    transcribe = None
    _transcription_import_error = exc


class DictationWorker:
    def __init__(self):
        self._output_lock = threading.Lock()
        self._recording_event = threading.Event()
        self._shutdown_event = threading.Event()
        self._recording_thread: threading.Thread | None = None
        self._audio: np.ndarray | None = None
        self._raw_text = ""
        self._last_result = ""
        self._cleanup_model = settings.cleanup_model
        self._keep_alive = settings.cleanup_keep_alive
        self._auto_type = True
        self._p = None

        try:
            self._p = pyaudio.PyAudio()
        except Exception as exc:
            self._send_error(f"Could not initialize the microphone: {exc}")

    def _send(self, message: dict):
        with self._output_lock:
            sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
            sys.stdout.flush()

    def _send_state(self, state: str, status: str):
        self._send({"type": "state", "state": state, "status": status})

    def _send_error(self, message: str):
        self._send({"type": "error", "message": message})
        self._send_state("error", message)

    def start_recording(self):
        if self._p is None:
            self._send_error("Microphone is unavailable. Check macOS permissions.")
            return
        if self._recording_thread and self._recording_thread.is_alive():
            return

        self._recording_event.set()
        self._send_state("recording", "Recording…")
        self._recording_thread = threading.Thread(
            target=self._capture_and_process,
            name="dictation-worker",
            daemon=True,
        )
        self._recording_thread.start()

    def stop_recording(self):
        self._recording_event.clear()
        if self._recording_thread and self._recording_thread.is_alive():
            self._send_state("processing", "Finishing recording…")

    def _capture_and_process(self):
        with redirect_stdout(sys.stderr):
            audio = record_audio(settings, self._p, self._recording_event)
        self._audio = audio
        if self._shutdown_event.is_set():
            return
        self._process_audio(audio)

    def _process_audio(self, audio: np.ndarray):
        if audio.size == 0:
            self._send_error("No audio was recorded.")
            return
        if transcribe is None:
            self._send_error(f"Transcription is unavailable: {_transcription_import_error}")
            return

        self._send_state("transcribing", "Transcribing…")
        with redirect_stdout(sys.stderr):
            text = transcribe(audio)
        if not text:
            self._send_error("Transcription did not return any text.")
            return

        self._raw_text = text
        self._cleanup_and_finish(text)

    def _cleanup_and_finish(self, text: str):
        self._send_state("cleaning", "Cleaning text…")
        metrics = {}
        with redirect_stdout(sys.stderr):
            cleaned = clean_text(
                text,
                model=self._cleanup_model,
                keep_alive=self._keep_alive,
                metrics=metrics,
            )
        if not cleaned:
            self._send_error("Cleanup did not return any text.")
            return

        self._last_result = cleaned
        type_error = None
        if self._auto_type:
            try:
                with redirect_stdout(sys.stderr):
                    write(cleaned)
            except Exception as exc:
                type_error = f"Could not type the result. Use Copy instead. ({exc})"

        self._send(
            {
                "type": "result",
                "text": cleaned,
                "metrics": metrics,
                "auto_typed": self._auto_type and type_error is None,
            }
        )
        if type_error:
            self._send({"type": "error", "message": type_error})
        self._send_state("ready", "Ready" if type_error is None else "Ready — copy available")

    def retry_cleanup(self):
        if self._raw_text:
            self._cleanup_and_finish(self._raw_text)

    def copy_latest(self):
        if self._last_result:
            set_clipboard_text(self._last_result)
            self._send_state("ready", "Copied to clipboard")

    def type_latest(self):
        if not self._last_result:
            return
        try:
            write(self._last_result)
            self._send_state("ready", "Typed into the active app")
        except Exception as exc:
            self._send_error(f"Could not type the result: {exc}")

    def update_preferences(self, message: dict):
        self._cleanup_model = str(message.get("model") or settings.cleanup_model).strip()
        self._keep_alive = str(message.get("keep_alive") or settings.cleanup_keep_alive).strip()
        self._auto_type = bool(message.get("auto_type", True))
        self._send(
            {
                "type": "preferences",
                "model": self._cleanup_model,
                "keep_alive": self._keep_alive,
                "auto_type": self._auto_type,
            }
        )

    def handle(self, message: dict) -> bool:
        command = message.get("command")
        if command == "start_recording":
            self.start_recording()
        elif command == "stop_recording":
            self.stop_recording()
        elif command == "retry_cleanup":
            self.retry_cleanup()
        elif command == "copy_latest":
            self.copy_latest()
        elif command == "type_latest":
            self.type_latest()
        elif command == "preferences":
            self.update_preferences(message)
        elif command == "shutdown":
            self.shutdown()
            return False
        return True

    def shutdown(self):
        self._shutdown_event.set()
        self._recording_event.clear()
        if self._recording_thread:
            self._recording_thread.join(timeout=1)
        if self._p:
            self._p.terminate()

    def run(self):
        self._send(
            {
                "type": "preferences",
                "model": self._cleanup_model,
                "keep_alive": self._keep_alive,
                "auto_type": self._auto_type,
            }
        )
        self._send_state("idle", "Ready")
        for line in sys.stdin:
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                self._send_error("Received an invalid worker command.")
                continue
            if not self.handle(message):
                break


if __name__ == "__main__":
    DictationWorker().run()
