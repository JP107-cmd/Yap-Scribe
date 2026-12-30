# Yap Scribe

This is a project where I attempt to replicate the functionality of Wispr flow,
with the benefit being that the entire application runs locally.

## Setup and Instructions

### Ollama

For this project to work, you must download Ollama, as well as the Qwen3 1.7B model.
Link: <https://ollama.com/> for download. Once installed, start the Ollama application and go to your terminal, where you should then run:

```bash
ollama run qwen3:1.7b
```

### Rest of Project

After setting up Ollama, you can now get started on setting up the rest of the application. 

Start by setting up the python virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Then install all of the required packages from the requirements.txt file:

```bash
pip install -r requirements.txt
```

The first time you transcribe, `mlx-audio` will download the Cohere Transcribe 2
Nano model from Hugging Face and cache it locally. Yap Scribe uses the 8-bit
Apple Silicon checkpoint:

```text
mlx-community/cohere-transcribe-2.0-nano-8bit
```

This model runs locally on Apple Silicon. The transcription stage uses
`verbatim` mode, preserving fillers and corrections for the separate cleanup
stage that follows it.

### Configuration

Runtime settings are centralized in `config.py`. For quick experiments, the
model and audio settings can also be overridden with environment variables:

```bash
YAP_TRANSCRIPTION_MODEL="mlx-community/cohere-transcribe-2.0-nano-8bit" \
YAP_TRANSCRIPTION_LANGUAGE="en" \
YAP_TRANSCRIPT_MODE="verbatim" \
YAP_CLEANUP_MODEL="qwen3:1.7b" \
YAP_CLEANUP_KEEP_ALIVE="5m" \
python main.py
```

The available audio overrides are `YAP_AUDIO_RATE`, `YAP_AUDIO_CHANNELS`, and
`YAP_AUDIO_FRAMES_PER_BUFFER`. `YAP_CLEANUP_KEEP_ALIVE` controls how long Ollama
keeps the cleanup model loaded: use `5m` for the default, `-1` to keep it loaded
indefinitely, or `0` to unload it after the request. Cleanup output is limited to
256 tokens by default.

### Cleanup testing

Run the offline cleanup contract tests with:

```bash
python -m unittest discover -s tests -v
```

After downloading a local Ollama model and starting Ollama, compare its
exact-match quality and latency against the fixed cleanup cases:

```bash
python tests/benchmark_cleanup.py --model qwen3:4b
python tests/benchmark_cleanup.py --model qwen3:1.7b
python tests/benchmark_cleanup.py --model qwen3:0.6b
```

Use `--limit 5` for a quick smoke test. The benchmark reports each mismatch,
the exact-match score, total runtime, and average case latency.

Now you give your coding IDE access to the microphone and computer control so that it is able to type for you.

Then you will be able to run the main script:

```bash
python main.py
```

### Electron GUI

The first Electron/React GUI is in `desktop/`. It uses the existing Python
pipeline through a JSON-lines worker process.

Install the frontend dependencies and start the development app with:

```bash
cd desktop
npm install
npm run dev
```

The overlay can be dragged, stays visible across macOS Spaces and fullscreen
apps, and provides Copy, Type, Retry, and basic cleanup settings. The Python
worker still needs the project virtual environment and local model setup from
the earlier instructions. Packaging the worker and Python runtime into a
distributable `.app` is a later step.

The application should take a moment to start up, but when you see

```bash
Waiting for left alt/option key press
```

the script is running, press and hold left alt/option to start transcription, once transcription and text cleanup is finished, the script will type your transcribed text into the focused text area. Qwen will take a few extra seconds to startup on the first transcription.

Enjoy!

Made by - Jayden Plytas
