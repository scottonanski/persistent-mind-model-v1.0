"""Shared plumbing for the three candidate adapters. No scoring logic and no labels here."""
import json
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_config(name):
    """Frozen settings live in <name>.config.json next to the adapter, filled by freeze_candidates.py."""
    return json.loads((HERE / f"{name}.config.json").read_text())


def ollama(host, path, payload, timeout):
    req = urllib.request.Request(host.rstrip("/") + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def ollama_chat_stream(host, payload, timeout):
    """Streams /api/chat and returns the final record with the joined answer and thinking, plus how many streamed
    pieces each had. Ollama's own counters cover only the answer phase when thinking and format are both used."""
    req = urllib.request.Request(host.rstrip("/") + "/api/chat", data=json.dumps(dict(payload, stream=True)).encode(),
                                 headers={"Content-Type": "application/json"})
    content, thinking, n_content, n_thinking, final = [], [], 0, 0, {}
    with urllib.request.urlopen(req, timeout=timeout) as r:
        for line in r:
            if not line.strip():
                continue
            d = json.loads(line)
            m = d.get("message") or {}
            if m.get("thinking"):
                thinking.append(m["thinking"])
                n_thinking += 1
            if m.get("content"):
                content.append(m["content"])
                n_content += 1
            if d.get("done"):
                final = d
    final = dict(final)
    final["message"] = {"role": "assistant", "content": "".join(content), "thinking": "".join(thinking)}
    final["streamed_pieces"] = {"thinking": n_thinking, "answer": n_content}
    return final


def installed_digest(host, model, timeout=30):
    req = urllib.request.Request(host.rstrip("/") + "/api/tags")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        for m in json.loads(r.read()).get("models", []):
            if m.get("name") == model or m.get("model") == model:
                return m.get("digest")
    return None


def check_digest(cfg):
    """Refuse to run if the installed model is not the frozen one (a re-pull can change it)."""
    got = installed_digest(cfg["ollama_host"], cfg["model"])
    if got != cfg["model_digest"]:
        raise RuntimeError(f"installed {cfg['model']} digest {got} differs from frozen {cfg['model_digest']}")


def coverage(catalogue, indexed, build_id, extent_kind="all_indexed", search_mode="exact", approximation=None,
             rule="", qualified=None):
    return {
        "catalogue_membership": list(catalogue),
        "indexed_membership": list(indexed),
        "index_build_id": build_id,
        "search_mode": search_mode,
        "approximation": approximation,
        "searched_extent": {"kind": extent_kind},
        "unsearched": [],
        "missing_from_index": sorted(set(catalogue) - set(indexed)),
        "admission": {"rule": rule, "qualified_count": qualified},
    }


def unavailable(catalogue, indexed, build_id, err):
    return {"candidates": [], "status": ["unavailable"],
            "limits": {"candidate_limit_applied": False, "work_exhausted": False},
            "coverage": coverage(catalogue, indexed, build_id), "raw_output": {"error": repr(err), "ranking": []},
            "resources": {}}


def finish(cands, catalogue, indexed, cov, raw, resources, k, qualified):
    st = []
    if not catalogue:
        st.append("catalogue_empty")
        cands = []
    else:
        st.append("exposed" if cands else "none_exposed")
    cla = qualified is not None and qualified > k
    if cla:
        st.append("candidate_limit_applied")
    if cov["missing_from_index"]:
        st.append("catalogue_incomplete")
    return {"candidates": cands, "status": st,
            "limits": {"candidate_limit_applied": cla, "work_exhausted": False},
            "coverage": cov, "raw_output": raw, "resources": resources}


UNAVAILABLE_HOST = "http://127.0.0.1:9"  # discard port; nothing listens, so the call genuinely fails
