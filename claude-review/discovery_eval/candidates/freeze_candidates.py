"""Freeze the three candidates before evaluation. Runs on Scott's machine. Runs NO evaluation.

  python3 -I claude-review/discovery_eval/candidates/freeze_candidates.py [--pull]

What it does:
  1. With --pull, runs `ollama pull embeddinggemma:300m` (gemma4:12b is already installed and is not pulled).
  2. Reads each model's digest from Ollama's /api/tags, its details from /api/show, and Ollama's version.
  3. Writes those into the candidate config files, so the adapters refuse to run if a model changes later.
  4. Checks each model answers one throwaway request (an embedding of "connectivity check", a chat reply
     to "Reply with OK."). Neither touches the corpus.
  5. Writes registrations/<candidate>.json with the config hash and the time, ready for the harness.
Refuses to refreeze a config that already has a digest unless --refreeze is given (that makes a new candidate).
"""
import argparse
import datetime
import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _shared import installed_digest, ollama  # noqa: E402

NAMES = {"bm25_reference": None, "embeddinggemma_exact": "embeddinggemma:300m", "gemma4_reads_catalogue": "gemma4:12b",
         "gemma4_numbered_choices": "gemma4:12b"}
DETERMINISTIC = {"bm25_reference": True, "embeddinggemma_exact": True, "gemma4_reads_catalogue": False,
                 "gemma4_numbered_choices": False}
EVALUATION_INFORMED = {"gemma4_numbered_choices": True}


def sha(cfg):
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def get(host, path):
    with urllib.request.urlopen(host.rstrip("/") + path, timeout=30) as r:
        return json.loads(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pull", action="store_true")
    ap.add_argument("--refreeze", action="store_true")
    ap.add_argument("--only", choices=sorted(NAMES), help="write only this candidate's registration")
    a = ap.parse_args()
    if a.pull:
        subprocess.run(["ollama", "pull", "embeddinggemma:300m"], check=True)
    regdir = HERE / "registrations"
    regdir.mkdir(exist_ok=True)
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for name, model in NAMES.items():
        if a.only and name != a.only:
            continue
        p = HERE / f"{name}.config.json"
        cfg = json.loads(p.read_text())
        if model:
            if cfg.get("model_digest") and not a.refreeze:
                print(f"{name}: already frozen at {cfg['model_digest']}; leaving it")
            else:
                host = cfg["ollama_host"]
                dig = installed_digest(host, model)
                if not dig:
                    raise SystemExit(f"{model} is not installed; run with --pull or install it first")
                show = ollama(host, "/api/show", {"model": model}, 60)
                cfg["model_digest"] = dig
                cfg["ollama_version"] = get(host, "/api/version").get("version")
                cfg["model_details"] = show.get("details")
                if model.startswith("embeddinggemma"):
                    v = ollama(host, "/api/embed", {"model": model, "input": ["connectivity check"]}, 120)["embeddings"][0]
                    print(f"{name}: embedding ok, {len(v)} dimensions")
                else:
                    r = ollama(host, "/api/chat", {"model": model, "stream": False, "options": cfg["options"],
                                                   "messages": [{"role": "user", "content": "Reply with OK."}]}, 600)
                    print(f"{name}: chat ok, replied {r.get('message', {}).get('content', '')[:20]!r}")
                p.write_text(json.dumps(cfg, indent=1) + "\n")
                print(f"{name}: frozen {model} digest {dig}")
        reg = {
            "registration_format": "pmm-cd-registration/1",
            "mechanism_id": cfg["mechanism_id"],
            "config_sha256": sha(cfg),
            "registered_at": now,
            "deterministic": DETERMINISTIC[name],
            "early_stop_path": False,
            "interrupt_options": None,
            "evaluation_informed": EVALUATION_INFORMED.get(name, False),
            "calibration_used": [],
            "model": {"name": model, "digest": cfg.get("model_digest"), "ollama_version": cfg.get("ollama_version")},
            "index": {"type": {"bm25_reference": "BM25 term index", "embeddinggemma_exact": "in-memory vectors",
                               "gemma4_reads_catalogue": "none (full catalogue in prompt)",
                               "gemma4_numbered_choices": "none (full catalogue in prompt, numbered choices)"}[name],
                      "search_mode": "exact", "approximation": None},
            "temporal_use": "none",
            "placement": "local",
            "hardware": None,
            "provider": "Ollama (local)" if model else None,
            "sampling": cfg.get("options"),
            "isolation": "adapter receives only the harness-built input; run from a shell whose user cannot be asked "
                         "to open labels, and the adapter code opens no files besides its own config",
            "role": "reference only; never eligible" if name == "bm25_reference" else "candidate",
            "notes": cfg.get("evaluation_informed", "") if EVALUATION_INFORMED.get(name) else "",
        }
        (regdir / f"{name}.json").write_text(json.dumps(reg, indent=1) + "\n")
        print(f"{name}: registration written, config sha256 {reg['config_sha256']}")


if __name__ == "__main__":
    main()
