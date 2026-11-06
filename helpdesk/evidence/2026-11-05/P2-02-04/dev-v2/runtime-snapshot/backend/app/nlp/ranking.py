"""Max-reference cosine; category runner-up, never the second reference row."""
import hashlib
import json
from pathlib import Path

import numpy as np

from app.schemas.contracts import CategoryScore
from app.schemas.enums import Category
from .preprocess import PREPROCESS_VERSION, TEMPLATE_VERSION, render


def digest_file(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def rank_categories(vector, references, embeddings) -> tuple[CategoryScore, ...]:
    scores = embeddings @ vector
    rows = []
    for category in sorted({r['category'] for r in references}):
        indices = [i for i, r in enumerate(references) if r['category'] == category]
        winner = max(indices, key=lambda i: (float(scores[i]), -i))
        # Only clamp floating point overshoot (e.g. 1.00000012), not negative cosine.
        score = float(np.clip(scores[winner], -1.0, 1.0))
        rows.append(CategoryScore(code=category, score=score,
                                  supporting_reference_ids=(references[winner]['reference_id'],)))
    return tuple(sorted(rows, key=lambda row: (-row.score, row.code)))


def reference_embeddings(encoder, reference_path: Path, cache_dir: Path):
    data = json.loads(reference_path.read_text(encoding='utf-8'))
    references = data['references']
    if not references or any(r['source_split'] != 'dev' or r['category'] == Category.OTHER for r in references):
        raise ValueError('Reference matching requires dev-only specialist references')
    if len({r['reference_id'] for r in references}) != len(references):
        raise ValueError('Duplicate reference ID')
    if len({r['category'] for r in references}) < 2:
        raise ValueError('At least two specialist categories required for a defined margin')
    metadata = {'model_id': encoder.lock['model_id'], 'model_revision': encoder.lock['revision'],
                'model_files': encoder.lock['files'], 'reference_version': data['version'],
                'reference_sha256': digest_file(reference_path),
                'preprocess_version': PREPROCESS_VERSION, 'template_version': TEMPLATE_VERSION,
                'normalized': True}
    canonical = json.dumps(metadata, sort_keys=True, separators=(',', ':'))
    key = hashlib.sha256(canonical.encode()).hexdigest()
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_dir / f'{key}.npz'
    hit = path.exists()
    if hit:
        with np.load(path, allow_pickle=False) as saved:
            embeddings = saved['embeddings']
            if str(saved['metadata']) != canonical or str(saved['vectors_sha256']) != hashlib.sha256(embeddings.tobytes()).hexdigest():
                raise ValueError('Reference cache integrity mismatch')
    else:
        texts = [render(r['title'], r['description']) for r in references]
        embeddings = encoder.encode(texts)
        temp = path.with_suffix('.tmp')
        with temp.open('wb') as stream:
            np.savez(stream, embeddings=embeddings, metadata=canonical,
                     vectors_sha256=hashlib.sha256(embeddings.tobytes()).hexdigest())
        temp.replace(path)
    if (embeddings.shape != (len(references), encoder.dimension) or embeddings.dtype != np.float32
            or not np.isfinite(embeddings).all()
            or not np.allclose(np.linalg.norm(embeddings, axis=1), 1, atol=1e-5)):
        raise ValueError('Invalid normalized reference vectors')
    return data, embeddings, {'key': key, 'path': str(path), 'cache_hit': hit, 'metadata': metadata,
                              'cache_sha256': digest_file(path)}
