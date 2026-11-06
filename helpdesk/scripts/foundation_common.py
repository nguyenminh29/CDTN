"""Construction helpers for versioned P0/P1 artifacts; never used by NLP runtime."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n'


def write_artifact(relative, value, *, jsonl=False):
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    content = ''.join(json.dumps(row, ensure_ascii=False, sort_keys=True) + '\n' for row in value) if jsonl else canonical(value)
    if path.exists():
        if path.read_text(encoding='utf-8') != content:
            raise ValueError(f'Immutable artifact already exists with different content: {relative}; create a new version')
        return hashlib.sha256(path.read_bytes()).hexdigest()
    path.write_text(content, encoding='utf-8')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_hash(relative):
    return hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
