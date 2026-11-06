import hashlib,json,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
MODEL='sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
REVISION='e8f8c211226b894fcb81acc59f3b34ba3efd5f42'
def fetch():
    target=ROOT/'model'; target.mkdir(exist_ok=True)
    with urllib.request.urlopen('https://huggingface.co/api/models/'+MODEL+'/revision/'+REVISION,timeout=60) as r:
        meta=json.load(r)
    sha=meta['sha']; assert sha==REVISION
    with urllib.request.urlopen(f'https://huggingface.co/api/models/{MODEL}/tree/{sha}/onnx',timeout=60) as r:
        tree=json.load(r)
    official=next(entry for entry in tree if entry['path']=='onnx/model.onnx')
    records=[]
    for name in ['config.json','tokenizer.json','tokenizer_config.json','sentence_bert_config.json','1_Pooling/config.json','README.md','onnx/model.onnx']:
        dest=target/name; dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():
            url=f'https://huggingface.co/{MODEL}/resolve/{sha}/{name}?download=true'
            print('Downloading',name,flush=True)
            partial=dest.with_suffix(dest.suffix+'.part')
            for attempt in range(4):
                size=partial.stat().st_size if partial.exists() else 0
                request=urllib.request.Request(url,headers={'Range':f'bytes={size}-'} if size else {})
                try:
                    with urllib.request.urlopen(request,timeout=30) as r:
                        append=bool(size and r.status==206)
                        if not append:size=0
                        with partial.open('ab' if append else 'wb') as f:
                            last=time.monotonic()
                            while chunk:=r.read(64*1024):
                                f.write(chunk);size+=len(chunk)
                                if time.monotonic()-last>15:
                                    print(name,round(size/1024/1024,1),'MiB',flush=True);last=time.monotonic()
                    break
                except (TimeoutError,OSError) as exc:
                    print('Retry',attempt+1,name,type(exc).__name__,flush=True)
                    if attempt==3:raise
            partial.rename(dest)
        records.append({'file':name,'bytes':dest.stat().st_size,'sha256':hashlib.file_digest(dest.open('rb'),'sha256').hexdigest()})
    local=next(entry for entry in records if entry['file']=='onnx/model.onnx')
    assert local['bytes']==official['size'] and local['sha256']==official['lfs']['oid']
    result=dict(model_id=MODEL,revision=sha,backend='onnxruntime CPU FP32; exported model.onnx',files=records,official_lfs_hash_verified=True)
    (ROOT/'model_manifest.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':fetch()
