import ast,csv,hashlib,json,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parent.parent
OUT=Path('C:/Users/AD/Documents/Codex/2026-10-17/t/outputs/danh-gia-nlp-or-tools-20261017')
NAME='07_Phan_tich_kha_thi_NLP_OR_Tools_va_Sandbox_CHO_DUYET.md'
expected=json.loads((ROOT/'existing_document_hashes.json').read_text())
observed={n:hashlib.file_digest((PROJECT/'research'/n).open('rb'),'sha256').hexdigest() for n in expected}
assert expected==observed
report=(OUT/NAME).read_text(encoding='utf-8')
assert report==(PROJECT/'research'/NAME).read_text(encoding='utf-8')
assert '\ufffd' not in report
assert all(ord(c)>=32 or c in '\n\r\t' for c in report)
assert report.count('```')%2==0
for n in range(1,15):assert f'## {n}.' in report
json_count=0
for path in (OUT/'sandbox').glob('*.json'):
    json.loads(path.read_text(encoding='utf-8'));json_count+=1
for path in (OUT/'sandbox').glob('*.py'):
    ast.parse(path.read_text(encoding='utf-8'))
for path in (OUT/'sandbox').glob('*.csv'):
    with path.open(encoding='utf-8-sig',newline='') as f:assert len(list(csv.DictReader(f)))>0
zip_path=OUT.parent/'Danh_gia_NLP_OR_Tools_Sandbox_20261017_CHO_DUYET.zip'
with zipfile.ZipFile(zip_path) as z:
    assert z.testzip() is None
    assert NAME in z.namelist()
    assert all('.venv' not in name and not name.endswith('.onnx') and not name.endswith('.part') for name in z.namelist())
    files=len(z.namelist())
checks=dict(existing_documents=len(expected),existing_unchanged=True,report_copies_identical=True,
    report_lines=len(report.splitlines()),json_files_valid=json_count,zip_files=files,zip_crc_valid=True,
    no_model_or_environment_in_zip=True)
(OUT/'KIEM_TRA_BAN_GIAO.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
print(json.dumps(checks,indent=2))
