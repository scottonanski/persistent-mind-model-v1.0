"""Measure a warm Kokoro reply on CPU. This does not choose a CUDA default."""

import json
import os
import subprocess
import time

os.environ["CUDA_VISIBLE_DEVICES"] = ""

TEXT = "Two plus two is four. The reply is spoken from the completed visible text."


def gpu():
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used,utilization.gpu", "--format=csv,noheader,nounits"],
            check=True, capture_output=True, text=True, timeout=5,
        )
        used, util = result.stdout.strip().split(", ")
        return {"vram_mib": int(used), "utilization_percent": int(util)}
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def rss_kib():
    for line in open("/proc/self/status", encoding="utf-8"):
        if line.startswith("VmRSS:"):
            return int(line.split()[1])
    return None


def main():
    before = {"gpu": gpu(), "rss_kib": rss_kib()}
    started = time.perf_counter()
    try:
        import numpy as np
        import torch
        from kokoro import KPipeline
    except Exception as error:
        print(json.dumps({"ok": False, "stage": "import", "error": str(error), "before": before}, indent=2))
        return 1
    cuda_available_with_gpu_hidden = torch.cuda.is_available()
    try:
        pipeline = KPipeline(repo_id="hexgrad/Kokoro-82M", lang_code="a", device="cpu")
    except Exception as error:
        print(json.dumps({"ok": False, "stage": "load", "error": str(error), "before": before}, indent=2))
        return 1
    load_s = time.perf_counter() - started
    # One cold pass so the timed pass is warm, matching the approved target.
    try:
        for result in pipeline(TEXT, voice="af_heart", speed=1):
            if getattr(result, "audio", None) is not None:
                break
    except Exception as error:
        print(json.dumps({"ok": False, "stage": "cold", "error": str(error), "load_s": load_s}, indent=2))
        return 1
    warm_started = time.perf_counter()
    first_s = None
    samples = 0
    audio_s = 0
    try:
        for result in pipeline(TEXT, voice="af_heart", speed=1):
            audio = getattr(result, "audio", None)
            if audio is None:
                continue
            if hasattr(audio, "detach"):
                audio = audio.detach().cpu().numpy()
            pcm = np.asarray(audio, dtype=np.float32).reshape(-1)
            if first_s is None and pcm.size:
                first_s = time.perf_counter() - warm_started
            samples += int(pcm.size)
        audio_s = samples / 24000
    except Exception as error:
        print(json.dumps({"ok": False, "stage": "warm", "error": str(error), "load_s": load_s}, indent=2))
        return 1
    elapsed = time.perf_counter() - warm_started
    report = {
        "ok": True,
        "device": "cpu",
        "cuda_visible": False,
        "torch_cuda_available_while_hidden": cuda_available_with_gpu_hidden,
        "voice": "af_heart",
        "sample_rate": 24000,
        "text": TEXT,
        "load_s": round(load_s, 4),
        "warm_first_audio_s": None if first_s is None else round(first_s, 4),
        "warm_total_s": round(elapsed, 4),
        "audio_s": round(audio_s, 4),
        "real_time_factor": None if audio_s == 0 else round(elapsed / audio_s, 4),
        "rss_kib": rss_kib(),
        "gpu_before": before["gpu"],
        "gpu_after": gpu(),
        "targets": {"warm_first_audio_s": 0.5, "real_time_factor_below": 1.0},
    }
    if report["warm_first_audio_s"] is not None:
        report["warm_first_audio_met"] = report["warm_first_audio_s"] <= 0.5
    if report["real_time_factor"] is not None:
        report["real_time_factor_met"] = report["real_time_factor"] < 1.0
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
