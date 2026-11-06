"""P2-01: real offline CPU inference and cache/length failure behavior."""
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from app.nlp.encoder import LocalMiniLMEncoder, ModelCacheError, TextTooLongError, verify_cache


@pytest.fixture(scope="module")
def encoder():
    # Must be set before importing the inference libraries in this process.
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    return LocalMiniLMEncoder()


def test_api_import_keeps_heavy_model_libraries_unloaded():
    backend = Path(__file__).resolve().parents[1] / "backend"
    env = {**os.environ, "PYTHONPATH": str(backend)}
    subprocess.run([sys.executable, "-c", "import sys; import app.main; "
                    "assert 'sentence_transformers' not in sys.modules; "
                    "assert 'torch' not in sys.modules"], env=env, check=True)


def test_missing_cache_fails_without_download(tmp_path):
    with pytest.raises(ModelCacheError, match="cache is missing"):
        LocalMiniLMEncoder(tmp_path / "missing")


def test_modified_cache_is_rejected_before_model_load(tmp_path):
    (tmp_path / "README.md").write_text("tampered model card", encoding="utf-8")
    with pytest.raises(ModelCacheError, match="checksum mismatch: README.md"):
        verify_cache(tmp_path)


def test_real_vietnamese_encoding_is_normalized_and_repeatable(encoder):
    texts = ["Không đăng nhập được vào VPN nội bộ.",
             "Máy in không nhận lệnh in từ máy tính.", "Outlook không gửi được thư."]
    vectors = encoder.encode(texts)
    assert vectors.shape == (3, 384)
    assert vectors.dtype == np.float32
    assert np.isfinite(vectors).all()
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)
    assert np.allclose(encoder.encode(texts), vectors, atol=1e-6)
    assert encoder.max_seq_length == 128
    assert encoder._model.device.type == "cpu"


def test_exact_sequence_limit_and_overflow_use_actual_tokenizer(encoder):
    # VPN has one token under this revision; specials count toward the limit.
    at_limit = "VPN " * 126
    over_limit = "VPN " * 127
    assert encoder.token_count(at_limit) == 128
    assert encoder.token_count(over_limit) == 129
    assert encoder.encode([at_limit]).shape == (1, 384)
    with pytest.raises(TextTooLongError, match="TEXT_TOO_LONG"):
        encoder.encode(["Đăng nhập VPN thất bại.", over_limit])


@pytest.mark.parametrize("texts", [[], "plain string", [""], ["  "], [None]])
def test_invalid_input_is_rejected(encoder, texts):
    with pytest.raises(ValueError):
        encoder.encode(texts)
