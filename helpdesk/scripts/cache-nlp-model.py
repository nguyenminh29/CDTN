"""Explicit preparation only: fetch missing pinned files; never rewrite old evidence."""
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.nlp.encoder import DEFAULT_CACHE, MODEL_ID, MODEL_REVISION, model_lock, verify_cache


def main():
    DEFAULT_CACHE.mkdir(parents=True, exist_ok=True)
    for entry in model_lock()["files"]:
        path = DEFAULT_CACHE / entry["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest != entry["sha256"] or path.stat().st_size != entry["bytes"]:
                raise RuntimeError(f"Existing file differs from lock; inspect before replacing: {entry['path']}")
            continue
        part = path.with_suffix(path.suffix + ".part")
        url = f"https://huggingface.co/{MODEL_ID}/resolve/{MODEL_REVISION}/{entry['path']}"
        subprocess.run(["curl.exe", "-fsSL", "--retry", "2", "--connect-timeout", "20",
                        url, "-o", str(part)], check=True)
        with part.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != entry["sha256"] or part.stat().st_size != entry["bytes"]:
            raise RuntimeError(f"Downloaded checksum mismatch: {entry['path']}")
        part.replace(path)
    verify_cache()
    print(f"Verified {MODEL_ID}@{MODEL_REVISION}; no historical evidence changed")


if __name__ == "__main__":
    main()
