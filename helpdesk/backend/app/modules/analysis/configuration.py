"""Immutable config fingerprints only; no model or solver is imported."""
import hashlib

from app.platform.config import APP_ROOT
from app.shared.hashing import canonical_hash


def analysis_hash(policy_hash):
    files=['configs/nlp-candidate-v1.json','configs/nlp-rules-v1.json','configs/references-v1.json','configs/taxonomy-v1.json','backend/app/nlp/model-lock.json']
    values = {'files': {f: hashlib.sha256((APP_ROOT/f).read_bytes()).hexdigest() for f in files},
              'policy': policy_hash}
    # Legacy tickets/jobs keep the exact v1 fingerprint, independent of intake releases.
    from app.modules.analysis.intake.contracts import identity, intake_policy_hash
    if policy_hash == intake_policy_hash():
        values['intake'] = identity()
    return canonical_hash(values)
