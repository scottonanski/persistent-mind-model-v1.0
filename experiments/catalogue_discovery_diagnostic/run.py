#!/usr/bin/env python3
"""Run one bounded comparison using the existing registered adapters."""

import argparse
import hashlib
import importlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
ADAPTERS = HERE.parents[1] / "claude-review/discovery_eval/candidates"
NAMES = ("embeddinggemma_exact", "gemma4_numbered_choices")
HOST = "http://127.0.0.1:11434"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def local_status(path, timeout=3):
    with urlopen(HOST + path, timeout=timeout) as response:
        return json.load(response)


def save(path, value):
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    pending.replace(path)


def frozen_file(name):
    data = (HERE / name).read_bytes()
    manifest = read_json(HERE / "manifest.json")
    if digest(data) != manifest["sha256"][name]:
        raise ValueError(f"{name} differs from the diagnostic manifest")
    return json.loads(data)


def registrations():
    configs = {}
    for name in NAMES:
        config = read_json(ADAPTERS / f"{name}.config.json")
        reg = read_json(ADAPTERS / "registrations" / f"{name}.json")
        raw = json.dumps(
            config, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        if digest(raw.encode()) != reg["config_sha256"]:
            raise ValueError(f"{name} differs from the registered configuration")
        if config["ollama_host"] != HOST:
            raise ValueError(f"{name} must use the local diagnostic host")
        configs[name] = (config, reg)
    return configs


def preflight(configs):
    version = local_status("/api/version")["version"]
    installed = {m["name"]: m["digest"] for m in local_status("/api/tags")["models"]}
    loaded = [m["name"] for m in local_status("/api/ps")["models"]]
    candidates = []
    for name, (config, reg) in configs.items():
        model = reg["model"]
        if (config["model"], config["model_digest"], config["ollama_version"]) != (
            model["name"],
            model["digest"],
            model["ollama_version"],
        ):
            raise ValueError(f"{name} model settings differ from the registration")
        candidates.append(
            {
                "adapter": name,
                "registration": model,
                "config_sha256": reg["config_sha256"],
                "installed_digest": installed.get(config["model"]),
                "digest_matches": installed.get(config["model"]) == model["digest"],
                "provider_matches": version == model["ollama_version"],
            }
        )
    return {
        "ollama_version": version,
        "loaded_models": loaded,
        "candidates": candidates,
        "ready": not loaded
        and all(c["digest_matches"] and c["provider_matches"] for c in candidates),
    }


def check_prompt(adapter, inp, index):
    from _shared import ollama

    config = adapter.CONFIG
    prompt = adapter._prompt(inp, index["defs"])
    options = config["options"]
    result = ollama(
        HOST,
        "/api/chat",
        {
            "model": config["model"],
            "stream": False,
            "truncate": False,
            "shift": False,
            "think": config["think"],
            "options": dict(options, num_predict=1),
            "messages": [
                {"role": "system", "content": config["system_prompt"]},
                {"role": "user", "content": prompt},
            ],
        },
        20,
    )
    used = result.get("prompt_eval_count")
    return {
        "prompt_sha256": digest(prompt.encode()),
        "prompt_tokens": used,
        "fits": type(used) is int
        and 0 < used <= options["num_ctx"] - options["num_predict"],
    }


def worker(out):
    configs = registrations()
    inputs = frozen_file("inputs.json")
    sys.path.insert(0, str(ADAPTERS))
    for name in NAMES:
        adapter = importlib.import_module(name)
        definitions = inputs["catalogue"]
        started = time.monotonic()
        (out / f"{name}.started").touch()
        index = adapter.prepare(definitions, "fresh-ambiguity")
        prep_seconds = time.monotonic() - started
        for case in inputs["queries"]:
            inp = {
                "catalogue": definitions,
                "query": {"text": case["text"]},
                "k": case["k"],
            }
            row = {
                "adapter": name,
                "case": case["id"],
                "config_sha256": configs[name][1]["config_sha256"],
                "preparation_seconds": prep_seconds,
            }
            started = time.monotonic()
            if name == "gemma4_numbered_choices":
                row["prompt_check"] = check_prompt(adapter, inp, index)
            if "prompt_check" in row and not row["prompt_check"]["fits"]:
                row["status"] = ["invalid_result"]
            else:
                row.update(adapter.discover(inp, index, {}))
                if any(
                    status in row["status"] for status in ("exposed", "none_exposed")
                ):
                    refs = [c["definition_ref"] for c in row["candidates"]]
                    row["replay_matches"] = (
                        adapter.replay(row["raw_output"], case["k"]) == refs
                    )
                    if not row["replay_matches"]:
                        row["status"] = ["replay_mismatch"]
            row["case_seconds"] = time.monotonic() - started
            save(out / f"{name}-{case['id']}.json", row)


def cleanup(out, configs, deadline):
    attempted = {
        config["model"]
        for name, (config, _) in configs.items()
        if (out / f"{name}.started").is_file()
    }
    errors = []
    env = {**os.environ, "OLLAMA_HOST": HOST}
    for model in sorted(attempted):
        try:
            subprocess.run(
                ["ollama", "stop", model],
                env=env,
                capture_output=True,
                check=True,
                timeout=min(10, max(0.1, deadline - time.monotonic())),
            )
        except (OSError, subprocess.SubprocessError):
            errors.append(model)
    try:
        loaded = local_status(
            "/api/ps", timeout=min(3, max(0.1, deadline - time.monotonic()))
        )
    except OSError as exc:
        return {"verified": False, "stop_errors": errors, "error": str(exc)}
    active = {m["name"] for m in loaded["models"]}
    active &= attempted
    return {
        "verified": not active,
        "still_loaded": sorted(active),
        "stop_errors": errors,
    }


def score(out):
    cases = {c["id"]: c for c in frozen_file("oracle.json")["cases"]}
    summary = []
    for name in NAMES:
        for case_id, label in cases.items():
            path = out / f"{name}-{case_id}.json"
            row = read_json(path) if path.is_file() else {"status": ["no_result"]}
            item = {"adapter": name, "case": case_id, "status": row["status"]}
            if row.get("replay_matches") is not True:
                summary.append(item)
                continue
            refs = [c["definition_ref"] for c in row["candidates"]]
            primary = label["alternatives"]
            marginal = label["marginal"]
            summary.append(
                {
                    **item,
                    "supported_ranks": {
                        ref: refs.index(ref) + 1 for ref in primary if ref in refs
                    },
                    "missing": [ref for ref in primary if ref not in refs],
                    "marginal": [ref for ref in refs if ref in marginal],
                    "other": [
                        ref
                        for ref in refs
                        if ref not in primary and ref not in marginal
                    ],
                }
            )
    return summary


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new results directory")
    parser.add_argument(
        "--run", action="store_true", help="allow model calls after preflight"
    )
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(HERE):
        parser.error("results directory must be outside the fixture")
    configs = registrations()
    frozen_file("inputs.json")
    frozen_file("oracle.json")
    args.out.mkdir()
    result = preflight(configs)
    result["manifest_sha256"] = digest((HERE / "manifest.json").read_bytes())
    save(args.out / "preflight.json", result)
    print(json.dumps(result), flush=True)
    if not result["ready"] or not args.run:
        return 0 if result["ready"] else 2

    child = subprocess.Popen(
        [sys.executable, __file__, "--worker", str(args.out.resolve())]
    )
    try:
        state = {
            "worker_exit": child.wait(
                timeout=max(0.1, started + 260 - time.monotonic())
            )
        }
    except subprocess.TimeoutExpired:
        state = {"worker_timeout": True}
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=2)
        released = cleanup(args.out, configs, started + 292)
        save(args.out / "cleanup.json", released)

    state.update(diagnostic_only=True, cases=score(args.out), cleanup=released)
    state["elapsed_seconds"] = round(time.monotonic() - started, 3)
    save(args.out / "summary.json", state)
    return 0 if state.get("worker_exit") == 0 and released["verified"] else 1


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        worker(Path(sys.argv[2]))
    else:
        raise SystemExit(main())
