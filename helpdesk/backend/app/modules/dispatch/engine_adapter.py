"""Bind an immutable DB policy to the unchanged engine; no solver implementation here."""
import hashlib
from pathlib import Path

import ortools

from app.assignment.engine import AssignmentEngine, DispatchResult, ENGINE_VERSION
from app.assignment.snapshot import fingerprint
from app.assignment.validator import validate_proposal_independently
from app.modules.dispatch.contracts import DispatchFailure, SnapshotBundle
from app.platform.config import APP_ROOT


class EngineAdapter:
    def propose(self, bundle: SnapshotBundle) -> DispatchResult:
        engine = AssignmentEngine(APP_ROOT / 'configs')
        engine.policy = bundle.policy
        engine.taxonomy = bundle.taxonomy
        engine.config_hash = bundle.policy_hash
        result = engine.propose(bundle.snapshot)
        if result.proposal is not None:
            # Validator keeps its own independent implementation.
            validation = validate_proposal_independently(result.proposal, bundle.snapshot)
            result.diagnostics['adapter_validation'] = validation
            if validation['hard_violations'] != 0:
                raise DispatchFailure('MODEL_INVALID')
        return result

    @staticmethod
    def fingerprint(bundle: SnapshotBundle) -> str:
        return fingerprint(bundle.snapshot)

    @staticmethod
    def versions() -> dict:
        folder = APP_ROOT / 'backend/app/assignment'
        paths = list(sorted(folder.glob('*.py'))) + [APP_ROOT / 'backend/requirements.lock.txt']
        return {'engine_version': ENGINE_VERSION, 'ortools_version': ortools.__version__,
                'source_sha256': {str(path.relative_to(APP_ROOT)).replace('\\', '/'):
                    hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}}
