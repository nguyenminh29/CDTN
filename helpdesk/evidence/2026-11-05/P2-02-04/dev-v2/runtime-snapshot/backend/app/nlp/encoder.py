"""Pinned, offline MiniLM encoder; one instance owned by the future worker.

This is an embedding component, not the P2-02 analyze contract or a classifier.
Never download a missing model at inference time or silently truncate input.
"""
import hashlib
import json
from pathlib import Path
from time import perf_counter

from app.core.config import APP_ROOT

MODEL_ID = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MODEL_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
LOCK_PATH = Path(__file__).with_name("model-lock.json")
DEFAULT_CACHE = APP_ROOT / "models/minilm" / MODEL_REVISION


class ModelCacheError(RuntimeError):
    """Cache is missing or differs from the source-controlled model lock."""


class TextTooLongError(ValueError):
    """Caller must route this input to review; no truncated embedding returned."""


def model_lock() -> dict:
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    if (lock["model_id"], lock["revision"], lock["license"]) != (
        MODEL_ID, MODEL_REVISION, "apache-2.0"
    ):
        raise ModelCacheError("Model lock identity differs from the pinned baseline")
    return lock


def verify_cache(cache_path: Path = DEFAULT_CACHE) -> dict:
    """Hash all required files before allowing the library to deserialize them."""
    cache_path = Path(cache_path).resolve()
    lock = model_lock()
    if not cache_path.is_dir():
        raise ModelCacheError("Pinned model cache is missing; run cache-nlp-model.py")
    for entry in lock["files"]:
        path = (cache_path / entry["path"]).resolve()
        path.relative_to(cache_path)
        if not path.is_file():
            raise ModelCacheError(f"Missing model file: {entry['path']}")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if path.stat().st_size != entry["bytes"] or digest != entry["sha256"]:
            raise ModelCacheError(f"Model checksum mismatch: {entry['path']}")
    return lock


class LocalMiniLMEncoder:
    """Load once explicitly, then reuse for every batch. API never instantiates it."""

    def __init__(self, cache_path: Path = DEFAULT_CACHE, *, cpu_threads: int = 4):
        if type(cpu_threads) is not int or cpu_threads < 1:
            raise ValueError("cpu_threads must be a positive integer")
        started = perf_counter()
        self.lock = verify_cache(cache_path)
        self.timings = {"verify_cache_seconds": perf_counter() - started}

        # Heavy imports remain outside the API's import/startup path.
        started = perf_counter()
        import torch
        from sentence_transformers import SentenceTransformer
        self.timings["library_import_seconds"] = perf_counter() - started
        torch.set_num_threads(cpu_threads)
        self.cpu_threads = cpu_threads

        started = perf_counter()
        self._model = SentenceTransformer(
            str(Path(cache_path).resolve()), device="cpu", backend="torch",
            local_files_only=True, trust_remote_code=False,
            model_kwargs={"use_safetensors": True},
        )
        self.timings["model_load_seconds"] = perf_counter() - started
        self.dimension = self._model.get_embedding_dimension()
        self.max_seq_length = self._model.max_seq_length
        if self.dimension != 384 or self.max_seq_length != 128:
            raise ModelCacheError("Unexpected embedding dimension or sequence limit")
        if self._model.device.type != "cpu":
            raise ModelCacheError("Baseline requires CPU inference")

    def token_count(self, text: str) -> int:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Encoder requires non-empty text")
        return len(self._model.tokenizer(
            text, add_special_tokens=True, truncation=False, verbose=False,
            return_attention_mask=False, return_token_type_ids=False,
        )["input_ids"])

    def encode(self, texts: list[str]):
        """Return unit vectors; reject oversize input before library truncation.

        Text is unchanged here: preprocessing/template/review flags belong to
        P2-02. A worker must translate TextTooLongError into TEXT_TOO_LONG there.
        """
        if not isinstance(texts, list) or not texts:
            raise ValueError("encode requires a non-empty list of text strings")
        counts = [self.token_count(text) for text in texts]
        if any(count > self.max_seq_length for count in counts):
            raise TextTooLongError("TEXT_TOO_LONG: input exceeds 128 tokens including special tokens")
        vectors = self._model.encode(
            texts, batch_size=16, normalize_embeddings=True,
            convert_to_numpy=True, show_progress_bar=False,
        )
        import numpy as np
        if vectors.shape != (len(texts), self.dimension) or not np.isfinite(vectors).all():
            raise RuntimeError("Invalid embedding output")
        if not np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-5):
            raise RuntimeError("Embeddings are not unit normalized")
        return vectors
