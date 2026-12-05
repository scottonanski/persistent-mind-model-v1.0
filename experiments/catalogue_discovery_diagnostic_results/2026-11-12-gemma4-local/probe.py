import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

fixture = Path.cwd() / "experiments/catalogue_discovery_diagnostic"
sys.path.insert(0, str(fixture))
import run as diagnostic  # noqa: E402

name = "gemma4_numbered_choices"
model = "gemma4:latest"


def fingerprint(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()


def worker(out, config):
    sys.path.insert(0, str(diagnostic.ADAPTERS))
    import gemma4_numbered_choices as adapter

    adapter.CONFIG = config
    inputs = diagnostic.frozen_file("inputs.json")
    index = adapter.prepare(inputs["catalogue"], "fresh-ambiguity")
    for case in inputs["queries"]:
        started = time.monotonic()
        inp = {
            "catalogue": inputs["catalogue"],
            "query": {"text": case["text"]},
            "k": case["k"],
        }
        row = {"case": case["id"], "input_sha256": fingerprint(inp), "k": case["k"]}
        row["prompt_check"] = diagnostic.check_prompt(adapter, inp, index)
        if row["prompt_check"]["fits"]:
            row.update(adapter.discover(inp, index, {}))
            refs = [item["definition_ref"] for item in row["candidates"]]
            if row["status"][0] in {"exposed", "none_exposed"}:
                row["replay_matches"] = (
                    adapter.replay(row["raw_output"], case["k"]) == refs
                )
        else:
            row["status"] = ["invalid_result"]
        row["case_seconds"] = round(time.monotonic() - started, 3)
        diagnostic.save(out / f"{name}-{case['id']}.json", row)
        print(
            json.dumps(
                {
                    key: row.get(key)
                    for key in (
                        "case",
                        "status",
                        "candidates",
                        "replay_matches",
                        "case_seconds",
                    )
                }
            ),
            flush=True,
        )


def main(out):
    started = time.monotonic()
    models = {m["name"]: m for m in diagnostic.local_status("/api/tags")["models"]}
    installed = models[model]
    if (
        not installed.get("size")
        or installed.get("remote_host")
        or installed.get("remote_model")
    ):
        raise SystemExit("Expected an installed local model")
    if diagnostic.local_status("/api/ps")["models"]:
        raise SystemExit("Ollama must be idle for this diagnostic")
    original, registration = diagnostic.registrations()[name]
    config = {
        **original,
        "mechanism_id": "gemma4-local-installed-numbered-diagnostic-2026-11-12",
        "model": model,
        "model_digest": installed["digest"],
        "ollama_version": diagnostic.local_status("/api/version")["version"],
        "model_details": installed.get("details"),
    }
    out.mkdir()
    diagnostic.save(
        out / "registration.json",
        {
            "diagnostic_only": True,
            "fixture_manifest_sha256": diagnostic.digest(
                (fixture / "manifest.json").read_bytes()
            ),
            "prior_registration_sha256": registration["config_sha256"],
            "config": config,
            "config_sha256": fingerprint(config),
            "wall_limit_seconds": 300,
            "worker_deadline_seconds": 258,
        },
    )
    print(
        f"Diagnostic: {model} {installed['digest'][:12]} on Ollama {config['ollama_version']}, thinking on.",
        flush=True,
    )
    (out / f"{name}.started").touch()
    child = subprocess.Popen([sys.executable, __file__, str(out), "--worker"])
    try:
        state = {
            "worker_exit": child.wait(
                timeout=max(0.1, started + 258 - time.monotonic())
            )
        }
    except subprocess.TimeoutExpired:
        state = {"worker_timeout": True}
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=2)
        released = diagnostic.cleanup(
            out, {name: (config, registration)}, started + 290
        )
        diagnostic.save(out / "cleanup.json", released)
    diagnostic.NAMES = (name,)
    state.update(
        diagnostic_only=True,
        cases=diagnostic.score(out),
        cleanup=released,
        elapsed_seconds=round(time.monotonic() - started, 3),
    )
    diagnostic.save(out / "summary.json", state)
    print(json.dumps(state), flush=True)
    return 0 if state.get("worker_exit") == 0 and released["verified"] else 1


out = Path(sys.argv[1])
if len(sys.argv) == 3:
    worker(out, diagnostic.read_json(out / "registration.json")["config"])
else:
    raise SystemExit(main(out))
