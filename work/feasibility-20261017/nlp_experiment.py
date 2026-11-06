import hashlib,json,time,unicodedata,platform,importlib.metadata
from pathlib import Path
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from build_dataset import build,CATEGORIES

ROOT=Path(__file__).resolve().parent
BASE_SKILL={'NETWORK':'NET_BASIC','HARDWARE':'PC_HARDWARE','SOFTWARE':'APP_SUPPORT',
            'ACCOUNT_ACCESS':'IDENTITY_ACCESS','EMAIL_COLLAB':'EMAIL_SUPPORT'}

def dump(name,obj):
    (ROOT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

class Encoder:
    def __init__(self):
        start=time.perf_counter()
        self.tok=Tokenizer.from_file(str(ROOT/'model/tokenizer.json'))
        opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1
        self.session=ort.InferenceSession(str(ROOT/'model/onnx/model.onnx'),sess_options=opts,providers=['CPUExecutionProvider'])
        self.load_seconds=time.perf_counter()-start
        self.input_names=[i.name for i in self.session.get_inputs()]
        self.tok.enable_padding(pad_id=1,pad_token='<pad>')
        self.tok.enable_truncation(max_length=128)
    def lengths(self,texts):
        self.tok.no_padding();self.tok.no_truncation()
        lengths=[len(x.ids) for x in self.tok.encode_batch(texts)]
        self.tok.enable_padding(pad_id=1,pad_token='<pad>');self.tok.enable_truncation(max_length=128)
        return lengths
    def encode(self,texts,batch_size=16):
        outputs=[]
        for start in range(0,len(texts),batch_size):
            entries=self.tok.encode_batch(texts[start:start+batch_size])
            values={
                'input_ids':np.array([e.ids for e in entries],dtype=np.int64),
                'attention_mask':np.array([e.attention_mask for e in entries],dtype=np.int64),
                'token_type_ids':np.array([e.type_ids for e in entries],dtype=np.int64)}
            raw=self.session.run(None,{k:values[k] for k in self.input_names})[0]
            if raw.ndim==3:
                mask=values['attention_mask'][...,None].astype(np.float32)
                raw=(raw*mask).sum(axis=1)/np.maximum(mask.sum(axis=1),1e-9)
            assert raw.shape[1]==384
            outputs.append(raw/np.maximum(np.linalg.norm(raw,axis=1,keepdims=True),1e-9))
        return np.concatenate(outputs)

def skill(category,text):
    text=text.lower()
    if category=='NETWORK':
        if 'vpn' in text or 'đường hầm' in text:return 'WIFI_VPN'
        if any(k in text for k in ['dns','tên miền','phân giải']):return 'DNS_CONNECTIVITY'
    if category=='HARDWARE' and any(k in text for k in ['máy in','paper jam']):return 'PRINTER_SUPPORT'
    if category=='SOFTWARE' and any(k in text for k in ['windows','hệ điều hành','driver']):return 'OS_SUPPORT'
    if category=='ACCOUNT_ACCESS' and any(k in text for k in ['quyền','nhóm','thư mục']):return 'PERMISSION_SUPPORT'
    if category=='EMAIL_COLLAB' and any(k in text for k in ['teams','lịch họp','lịch làm việc','chia sẻ lịch']):return 'COLLAB_SUPPORT'
    return BASE_SKILL.get(category)

def input_flags(row,length):
    text=row['description'].lower();flags=[]
    if row['impact'] is None or row['urgency'] is None:flags.append('INCOMPLETE_INFO')
    if len(text.strip())<18 or any(k in text for k in ['chưa rõ','không biết','nhờ xem giúp','kiểm tra giúp tôi']):flags.append('INCOMPLETE_INFO')
    if any(k in text for k in ['toàn công ty','toàn bộ dịch vụ','nghi mất dữ liệu']):flags.append('CRITICAL')
    if row['impact']=='HIGH' and row['urgency']=='HIGH':flags.append('CRITICAL')
    if 'đồng thời' in text:flags.append('POSSIBLE_MULTI_ISSUE')
    if 'không gấp' in text and row['urgency']=='HIGH':flags.append('URGENCY_CONFLICT')
    if length>128:flags.append('TEXT_TOO_LONG')
    return sorted(set(flags))

def macro_f1(golds,preds,labels):
    scores=[]
    for lab in labels:
        tp=sum(a==lab and b==lab for a,b in zip(golds,preds))
        fp=sum(a!=lab and b==lab for a,b in zip(golds,preds))
        fn=sum(a==lab and b!=lab for a,b in zip(golds,preds))
        scores.append(2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0)
    return sum(scores)/len(scores)

def evaluate(rows,predictions):
    known=[(r,p) for r,p in zip(rows,predictions) if not r['gold_review']]
    passed=[(r,p) for r,p in zip(rows,predictions) if p['auto_pass']]
    nreview=sum(r['gold_review'] for r in rows)
    errors=sum(p['category']!=r['category'] for r,p in passed)
    unsafe=sum(r['gold_review'] for r,p in passed)
    return dict(n=len(rows),known_n=len(known),review_gold_n=nreview,
        raw_known_accuracy=sum(r['category']==p['raw_category'] for r,p in known)/len(known),
        known_macro_f1=macro_f1([r['category'] for r,p in known],[p['raw_category'] for r,p in known],CATEGORIES),
        raw_known_skill_exact=sum(r['gold_skills']==p['skills'] for r,p in known)/len(known),
        passed=len(passed),coverage=len(passed)/len(rows),selective_error=errors/len(passed) if passed else None,
        unsafe_count=unsafe,unsafe_rate=unsafe/nreview if nreview else None,
        valid_auto_count=sum(not r['gold_review'] and r['category']==p['category'] and r['gold_skills']==p['skills'] for r,p in passed))

def run():
    rows=build();texts=[unicodedata.normalize('NFC',r['description']).strip() for r in rows]
    enc=Encoder();lengths=enc.lengths(texts)
    start=time.perf_counter();emb=enc.encode(texts);elapsed=time.perf_counter()-start
    np.save(ROOT/'embeddings.npy',emb)
    refidx={c:[i for i,r in enumerate(rows) if r['split']=='reference' and r['category']==c] for c in CATEGORIES}
    variants={}
    for method in ['max_reference','mean_top3','centroid']:
        scores=[]
        for c in CATEGORIES:
            refs=emb[refidx[c]];sims=emb@refs.T
            if method=='max_reference':s=sims.max(axis=1)
            elif method=='mean_top3':s=np.sort(sims,axis=1)[:,-3:].mean(axis=1)
            else:
                center=refs.mean(axis=0);center/=np.linalg.norm(center);s=emb@center
            scores.append(s)
        variants[method]=np.array(scores).T
    def predict(i,method,ts,tm):
        scores=variants[method][i];order=np.argsort(-scores);top=order[0];margin=float(scores[top]-scores[order[1]])
        category=CATEGORIES[top];flags=input_flags(rows[i],lengths[i])
        if scores[top]<ts:flags.append('LOW_SCORE')
        if margin<tm:flags.append('LOW_MARGIN')
        return dict(id=rows[i]['id'],split=rows[i]['split'],raw_category=category,
            category=category if scores[top]>=ts and margin>=tm else 'OTHER',
            score=float(scores[top]),margin=margin,skills=[skill(category,texts[i])],
            flags=flags,auto_pass=not flags,tokens=lengths[i],gold_category=rows[i]['category'],
            gold_review=rows[i]['gold_review'],gold_skills=rows[i]['gold_skills'])
    validx=[i for i,r in enumerate(rows) if r['split']=='validation']
    testidx=[i for i,r in enumerate(rows) if r['split']=='test']
    grid=[];configs={}
    # Rule fixed before test: maximize accepted volume subject to zero unsafe validation
    # passes and <=10% selective category error, at least ten accepted validation rows.
    for method in variants:
        options=[]
        for ts in [.45,.55,.65,.75]:
            for tm in [.03,.07,.12]:
                preds=[predict(i,method,ts,tm) for i in validx]
                metrics=evaluate([rows[i] for i in validx],preds)
                item=dict(method=method,tau_score=ts,tau_margin=tm,**metrics)
                grid.append(item)
                if metrics['unsafe_count']==0 and metrics['passed']>=10 and metrics['selective_error']<=.1:options.append(item)
        if options:
            best=sorted(options,key=lambda m:(-m['passed'],m['selective_error'],-m['tau_score'],-m['tau_margin']))[0]
        else:
            best=dict(method=method,tau_score=2.,tau_margin=2.,selection_failed=True)
        configs[method]=best
    dump('locked_nlp_config.json',dict(selection='validation only; max coverage; unsafe=0; error<=0.10; accepted>=10',variants=configs))
    results={};predout=[]
    for method,config in configs.items():
        preds=[predict(i,method,config['tau_score'],config['tau_margin']) for i in testidx]
        results[method]=dict(config=config,test=evaluate([rows[i] for i in testidx],preds))
        predout.extend(dict(method=method,**p) for p in preds)
    # Sensitivity is reported for validation only, never selected on test.
    dump('nlp_validation_grid.json',grid);dump('nlp_predictions.json',predout)
    lats=[]
    enc.encode([texts[testidx[0]]])
    for i in testidx[:20]:
        t=time.perf_counter();enc.encode([texts[i]]);lats.append((time.perf_counter()-t)*1000)
    result=dict(model=json.loads((ROOT/'model_manifest.json').read_text()),
        runtime=dict(backend='ONNX CPU FP32',threads=2,load_seconds=enc.load_seconds,
            batch_encoding_seconds=elapsed,batch_size=16,total_encoded=len(rows),
            single_warm_n=len(lats),single_warm_mean_ms=float(np.mean(lats)),single_warm_p95_ms=float(np.percentile(lats,95)),
            output_dimension=384,max_tokens=128,python=platform.python_version(),platform=platform.platform()),
        sample_counts=dict(reference=50,validation=40,test=60),variants=results,
        dataset_sha256=hashlib.file_digest((ROOT/'dataset.json').open('rb'),'sha256').hexdigest())
    dump('nlp_results.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':run()
