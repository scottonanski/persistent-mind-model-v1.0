# PMM voice

Local speech in, one managed PMM turn, local Kokoro samples out. PMM is the only answer author. This is not a Nuance session and it does not render an avatar.

Start from the repository root:

```sh
./openai-voice-launch
```

The page is `http://127.0.0.1:8734` unless `PMM_OPENAI_VOICE_PORT` is set. `OPENAI_API_KEY` stays in the server process. Microphone audio is sent to `gpt-live-transcribe`. The selected provider and model are passed to `pmm.runtime.oneshot_cli`. Kokoro speaks only a completed visible reply.

Browser speech synthesis is the "Browser diagnostic voice" option. It does not produce the PCM samples a later avatar would consume.

## Environment

Kokoro 0.9.4 declares `Requires-Python >=3.10,<3.13`. This machine's system Python is 3.14, so the voice virtualenv uses CPython 3.12.13 from `uv`. It is `apps/openai-voice/.venv` and is not the repository `.venv`.

```sh
uv python install 3.12
uv venv --python 3.12 apps/openai-voice/.venv
uv pip install --python apps/openai-voice/.venv/bin/python torch --index-url https://download.pytorch.org/whl/cpu
uv pip install --python apps/openai-voice/.venv/bin/python -r apps/openai-voice/requirements.txt
```

Pinned weights: `hexgrad/Kokoro-82M` revision `f3ff3571791e39611d31c381e3a41a3af07b4987`. Default voice file: `voices/af_heart.pt` from that revision. English phonemization also needs `en_core_web_sm==3.8.0`, because `misaki` downloads it through spaCy and that download invoked `uv` outside the virtualenv. The model is pinned in `requirements.txt` instead.

`torch==2.15.0+cpu` does not provide CUDA. `PMM_KOKORO_DEVICE` defaults to `cpu`. A CUDA wheel was not installed.

The process stays resident for the open session and loads the model once. Hang-up closes the OpenAI transcription socket and stops further audio to OpenAI.

## Measured on this machine

NVIDIA GeForce RTX 3080, 10240 MiB. Kokoro ran with `CUDA_VISIBLE_DEVICES` empty. `torch.cuda.is_available()` was false. GPU memory was already about 3572 MiB before the process and 3532 MiB after; this run did not account for that occupancy.

One process, model kept loaded, one prime pass, then five warm passes of the same sentence. Each pass produced 5.425 s of 24 kHz audio as a single chunk, so time to first audio and full synthesis were the same.

- Pass 1: 0.894 s, real-time factor 0.165
- Pass 2: 0.912 s, real-time factor 0.168
- Pass 3: 0.982 s, real-time factor 0.181
- Pass 4: 0.911 s, real-time factor 0.168
- Pass 5: 1.005 s, real-time factor 0.185

Median first audio was 0.912 s. The 500 ms warm-first-audio target was missed on every pass. Real-time factor stayed below 1.0. Resident set after the scripted single-run measurement was 1,283,640 KiB. These are not end-of-speech-to-audible figures, and they are not a listening test.

No OpenAI transcription session was opened. End-of-speech to transcript, acoustic interruption, Qwen, Granite, and an authorized GPT inference model were not measured.

## Tests

```sh
PMM_VOICE_PYTHON=.venv/bin/python node --test apps/openai-voice/voice.test.mjs
```

## Post-change audit

Repository state: branch `research/voice-embodiment`, started at `b36fd0ae5f51459277fc9397e93b2e4ccdd81491`. The main checkout's uncommitted Nuance edits were not modified.

Claimed guarantee: a voice turn presented as PMM's answer is authored by the selected adapter through the managed turn, and playback receives audio samples of only the completed visible reply.

Actual mechanism: the voice server reserves an operation, runs `oneshot_cli` under an inherited `flock --no-fork` lock, fsyncs the classified result, and only then sends presentable text to Kokoro. `generation_status === "complete"` and nonempty presentable text are both required. A live lock without a durable pid blocks the ledger. A spawn that died before its pid was recorded becomes `uncertain` and is not resubmitted.

Production paths: `openai-voice-launch` and `apps/openai-voice/server.mjs`. Nuance and the PMM runtime are not on this path.

Validation paths: provider prefix checks, ledger name checks, origin and session token checks, server-observed transcription item ids, and `publishable`.

Bypass or degradation paths: the diagnostic browser voice can speak the same text without samples. An uncertain reservation does not prove the ledger lacks a turn. Kokoro can still mispronounce a faithful string. No paid transcription path was exercised.

Preserved form: the CLI stores the server-supplied transcript as `user_message` and the model reply or failure through the existing turn.

Promoted form: unchanged PMM projection. Playback is not a ledger event.

Integrity tier: governance of who authors the reply, and linkage from a reservation to a durable CLI result.

Coverage status: voice dispatch goes through `runTurn`. Direct CLI and Nuance remain separate callers of the same runtime.

Enforcement status: the app refuses synthesis for a durable incomplete result. It cannot prove a person heard the audio.

Strongest supported conclusion: the structural gate is implemented and covered by the voice tests, including the two crash cases. Audible fidelity, transcription latency, and end-to-end provider runs are not established.

Relevant tests: `apps/openai-voice/voice.test.mjs`, 10 passed. `pmm/tests/test_oneshot_cli.py`, 6 passed. Paid API acceptance was not run.
