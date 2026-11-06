"""Fetch the baseline revision, PyTorch safetensors only, for environment smoke."""
import hashlib
import json
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
REVISION = 'e8f8c211226b894fcb81acc59f3b34ba3efd5f42'
FILES = ['README.md', 'config.json', 'config_sentence_transformers.json',
         'modules.json', 'sentence_bert_config.json', '1_Pooling/config.json',
         'special_tokens_map.json', 'tokenizer.json', 'tokenizer_config.json',
         'sentencepiece.bpe.model', 'model.safetensors']
dest = ROOT / 'models' / 'minilm' / REVISION
dest.mkdir(parents=True, exist_ok=True)
with urllib.request.urlopen(f'https://huggingface.co/api/models/{MODEL}/revision/{REVISION}?blobs=true') as response:
    metadata = json.load(response)
assert metadata['sha'] == REVISION
upstream = {row['rfilename']: row for row in metadata['siblings']}
manifest = dict(model_id=MODEL, revision=REVISION, backend='torch',
                license=metadata['cardData']['license'], files=[])
for name in FILES:
    target = dest / name
    target.parent.mkdir(parents=True, exist_ok=True)
    url = f'https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}'
    if not target.exists():
        part = target.with_suffix(target.suffix + '.part')
        subprocess.run(['curl.exe', '-fsSL', '--retry', '2', '--connect-timeout', '20',
                        url, '-o', str(part)], check=True)
        part.replace(target)
    digest = hashlib.file_digest(target.open('rb'), 'sha256').hexdigest()
    expected = upstream[name].get('lfs', {}).get('sha256')
    if expected:
        assert digest == expected, f'Upstream LFS hash mismatch: {name}'
    manifest['files'].append(dict(path=name, bytes=target.stat().st_size,
                                 sha256=digest, upstream_lfs_sha256=expected))
    print(f'Cached {name}: {target.stat().st_size} bytes', flush=True)
output = ROOT / 'evidence/2026-11-05/P0-02/model-cache.json'
output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
