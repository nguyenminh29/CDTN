"""Canonical JSON hashing shared by commands and versioned configuration."""
import hashlib
import json


def canonical_hash(data: object) -> str:
    """Hash the same UTF-8 canonical JSON used by the existing commands."""
    payload = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
