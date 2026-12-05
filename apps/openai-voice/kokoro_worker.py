import base64
import json
import os
import sys


def emit(payload):
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()


def samples_of(result):
    audio = getattr(result, "audio", None)
    if audio is None and isinstance(result, tuple) and len(result) >= 3:
        audio = result[2]
    if audio is None:
        return None
    if hasattr(audio, "detach"):
        audio = audio.detach().to("cpu").numpy()
    return audio


def main():
    device = os.environ.get("KOKORO_DEVICE", "cpu")
    voice = os.environ.get("KOKORO_VOICE", "af_heart")
    try:
        import numpy as np
        import torch
        from kokoro import KPipeline
    except Exception as error:
        emit({"event": "error", "message": f"Kokoro is not available in the voice environment: {error}"})
        return 1
    if device == "cuda" and not torch.cuda.is_available():
        emit({"event": "error", "message": "CUDA was requested, but this Kokoro build does not provide it."})
        return 1
    if device == "cpu":
        os.environ["CUDA_VISIBLE_DEVICES"] = ""
    try:
        pipeline = KPipeline(repo_id="hexgrad/Kokoro-82M", lang_code=voice[:1] or "a", device=device)
        model = getattr(pipeline, "model", None)
        if device == "cuda" and hasattr(model, "to"):
            model.to("cuda")
    except Exception as error:
        emit({"event": "error", "message": f"Kokoro did not load: {error}"})
        return 1
    emit({
        "event": "ready", "device": device, "sampleRate": 24000, "channels": 1,
        "encoding": "pcm_f32le", "voice": voice,
    })
    cancelled = set()
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            continue
        command = message.get("cmd")
        if command == "stop":
            return 0
        if command == "cancel":
            cancelled.add(message.get("id"))
            emit({"event": "canceled", "id": message.get("id")})
            continue
        if command != "speak":
            continue
        utterance = message.get("id")
        start = 0
        try:
            finished = True
            for result in pipeline(message.get("text") or "", voice=voice, speed=1):
                if utterance in cancelled:
                    emit({"event": "canceled", "id": utterance})
                    finished = False
                    break
                audio = samples_of(result)
                if audio is None:
                    continue
                pcm = np.asarray(audio, dtype=np.float32).reshape(-1)
                emit({
                    "event": "chunk", "id": utterance, "sampleRate": 24000, "channels": 1,
                    "encoding": "pcm_f32le", "startSample": int(start),
                    "b64": base64.b64encode(pcm.tobytes()).decode("ascii"),
                })
                start += int(pcm.shape[0])
            if finished:
                emit({"event": "done", "id": utterance, "samples": int(start)})
        except Exception as error:
            emit({"event": "error", "id": utterance, "message": str(error)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
