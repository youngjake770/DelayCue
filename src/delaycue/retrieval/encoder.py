"""CPU-only MiniLM. The model sees only separately authorized, sanitized text."""
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from .. import ROOT

MODEL_DIR = ROOT / "build/models/encoder"
MANIFEST = json.loads((ROOT / "config/encoder.json").read_text())
MAX_TOKENS = MANIFEST["max_wordpieces_including_special_tokens"]
DIMENSION = MANIFEST["dimensions"]


def revision() -> str:
    return MANIFEST["revision"]


def _file_info(path: Path, name: str) -> os.stat_result:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_size != MANIFEST["files"][name]["bytes"]:
        raise ValueError("Unexpected encoder file type or size")
    return info


def verified_bytes(path: Path, name: str) -> bytes:
    _file_info(path, name)
    data = path.read_bytes()
    if sha256(data).hexdigest() != MANIFEST["files"][name]["sha256"]:
        raise ValueError("Incorrect encoder file digest")
    return data


@lru_cache(maxsize=1)
def _load(directory: Path, fingerprint: tuple):
    # Cached only by immutable artifact identity. No texts or embeddings are cached.
    os.environ["ORT_DISABLE_TELEMETRY"] = "1"
    from importlib.metadata import version
    if any(version(package) != pin for package, pin in MANIFEST["runtime"].items()):
        raise ValueError("Encoder runtime differs from pinned build")
    import onnxruntime as ort
    from tokenizers import Tokenizer

    ort.disable_telemetry_events()
    tokenizer = Tokenizer.from_buffer(verified_bytes(directory / "tokenizer.json", "tokenizer.json"))
    # The upstream tokenizer defaults to silent truncation at 128 tokens.
    tokenizer.no_truncation()
    tokenizer.no_padding()
    options = ort.SessionOptions()
    options.inter_op_num_threads = options.intra_op_num_threads = 1
    options.log_severity_level = 3
    # Use the verified in-memory bytes, never a graph path with external references.
    session = ort.InferenceSession(verified_bytes(directory / "model_int8.onnx", "model_int8.onnx"),
                                   options, providers=["CPUExecutionProvider"])
    return tokenizer, session


def _model():
    try:
        key = []
        for name in MANIFEST["files"]:
            info = _file_info(MODEL_DIR / name, name)
            key.append((info.st_dev, info.st_ino, info.st_ctime_ns, info.st_mtime_ns))
        return _load(MODEL_DIR, tuple(key))
    except Exception as exc:
        raise RuntimeError("Local encoder unavailable. Verify the pinned model and runtime.") from exc


def available() -> bool:
    try:
        _model()
        return True
    except RuntimeError:
        return False


def _batch(session, sequences: list[list[int]]) -> list[list[float]]:
    import numpy as np

    ids = np.zeros((len(sequences), max(map(len, sequences))), dtype=np.int64)
    mask = np.zeros_like(ids)
    for i, tokens in enumerate(sequences):
        ids[i, :len(tokens)] = tokens
        mask[i, :len(tokens)] = 1
    inputs = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
    try:
        states, = session.run(["last_hidden_state"], inputs)
    except Exception as exc:
        raise RuntimeError("Local encoder inference failed") from exc
    if states.shape != (*ids.shape, DIMENSION):
        raise RuntimeError("Invalid encoder output shape")
    weights = mask[:, :, None].astype(np.float32)
    pooled = (states * weights).sum(axis=1) / weights.sum(axis=1)
    norms = np.linalg.norm(pooled, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or (norms < 1e-9).any():
        raise RuntimeError("Invalid encoder output norm")
    return (pooled / norms).tolist()


def encode(texts: list[str]) -> list[list[float]]:
    if not isinstance(texts, list) or not 1 <= len(texts) <= 128:
        raise ValueError("Expected a bounded batch of texts")
    tokenizer, session = _model()
    sequences = []
    for text in texts:
        if not isinstance(text, str) or not text.strip() or len(text) > 4096:
            raise ValueError("Expected bounded nonempty text")
        ids = tokenizer.encode(" ".join(text.split()), add_special_tokens=True).ids
        if not 2 < len(ids) <= MAX_TOKENS:
            raise ValueError("Empty or oversized encoder input. Split into coherent steps.")
        sequences.append(ids)
    return [vector for i in range(0, len(sequences), 8)
            for vector in _batch(session, sequences[i:i + 8])]
