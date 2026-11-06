"""Build a review-only Markdown report and a small reproducibility package."""
import csv,hashlib,importlib.metadata,json,shutil,zipfile
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parent.parent
OUT=Path('C:/Users/AD/Documents/Codex/2026-10-17/t/outputs/danh-gia-nlp-or-tools-20261017')
NAME='07_Phan_tich_kha_thi_NLP_OR_Tools_va_Sandbox_CHO_DUYET.md'
def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def pct(x):return f'{100*x:.2f}%'
def num(x):return f'{x:.2f}'
def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,row))+' |' for row in rows])+'\n'
def find(items,regime,algo):return next(x for x in items if x['regime']==regime and x['algorithm']==algo)

def build():
    OUT.mkdir(parents=True,exist_ok=True)
    nlp=read('nlp_results.json');engine=read('assignment_results.json');guard=read('guarded_assignment_results.json');queue=read('queue_candidate_results.json');pipe=read('pipeline_results.json')
    model=read('model_manifest.json');env=read('environment.json');verify=read('verification_results.json');verifyq=read('verification_queue_results.json')
    current_hashes={p.name:hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in sorted((PROJECT/'research').glob('*.md')) if not p.name.startswith('07_')}
    assert current_hashes==read('existing_document_hashes.json'),'Existing document changed'
    manifest=read('experiment_manifest.json')
    manifest['scripts']={p.name:hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in ROOT.glob('*.py')}
    manifest['recorded_at']=datetime.now(ZoneInfo('Asia/Barnaul')).isoformat(timespec='seconds')
    manifest['official_model_hash_verified']=model['official_lfs_hash_verified']
    (ROOT/'experiment_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    p=[]
    p.append(f'''# Phân tích phương án NLP + OR-Tools, kết quả sandbox và hướng đi tiếp theo

**Trạng thái:** ĐỀ XUẤT CHỜ DUYỆT — chưa thay thế các file 00–05.  
**Đề tài:** Nghiên cứu và xây dựng hệ thống điều phối yêu cầu hỗ trợ CNTT nội bộ: Phân công xử lý theo năng lực và công việc.  
**Phiên bản phân tích:** FEASIBILITY-20261017-v1.  
**Thời điểm xuất báo cáo:** {manifest['recorded_at']} — Asia/Barnaul, UTC+07:00.  
**Căn cứ:** Bộ thiết kế DOCSET-20261014-v1, 6 file 00–05; nội dung truy xuất được trong các chat của project; nguồn kỹ thuật chính thức ở cuối báo cáo.  
**Loại bằng chứng:** Chạy model và solver thật trên máy hiện tại với dữ liệu tự tạo; các chỉ số nghiệp vụ là kết quả mô phỏng, chưa phải kết quả triển khai doanh nghiệp.

## 1. Đề xuất chính và kết luận khả thi

Giữ hướng NLP + OR-Tools đã chốt. Hai lõi chạy được trên CPU trong quy mô nhỏ của đề tài. Điểm cần xử lý tiếp là chất lượng dữ liệu đầu vào, điều kiện cho phép tự động giao và cách phối hợp SLA với hàm mục tiêu. Chưa có căn cứ để coi cấu hình đang viết trong docs là sẵn sàng vận hành.

Đề xuất đưa **mean-top-3 vào vòng validation mới** và thử tiếp **ràng buộc deadline theo hàng đợi cố định trong solver**. Cả hai là ứng viên chờ duyệt. Kết quả test của báo cáo này đã được xem, nên phải dùng một holdout mới khi quyết định áp dụng các thay đổi phát sinh từ phân tích lỗi.

Các phát hiện ảnh hưởng trực tiếp đến hướng triển khai:

- Max-reference phân loại đúng 48/50 ticket test rõ nghĩa, nhưng cho lọt 1/10 trường hợp cần review. Gate dựa score và margin chưa đủ cho tự động giao rộng.
- Mean-top-3 đúng 47/50 ở phân loại thô; cho 43/60 ticket qua gate, không có lỗi trong nhóm được chấp nhận ở pilot. Đây là đánh đổi coverage/chất lượng, không phải chứng minh nó luôn tốt hơn max-reference.
- Mô hình OR gốc giao được nhiều hơn baseline trong các batch thử. Khi thêm cách chặn SLA trước/sau như bản diễn giải hiện tại, kết quả nhóm tải cao lại kém baseline ít tải nhất.
- Đưa điều kiện deadline theo queue cố định vào lúc giải khắc phục phần lớn việc loại ticket sau solver trên bộ mô phỏng. Giả định duration chính xác vẫn là giới hạn lớn.
- Trong thử pipeline, OR thỏa mọi ràng buộc trên skill do NLP suy ra nhưng vẫn có thể giao cho người thiếu skill theo nhãn chuẩn. Cần kiểm tra chất lượng ngữ nghĩa riêng với tính hợp lệ của solver.

## 2. Các file hiện tại có liên quan — chỉ đánh dấu

Sáu file hiện tại được giữ nguyên từng byte. Bảng dưới là cách đánh dấu liên quan cho lần rà soát này; không chèn nội dung vào file cũ, không sửa README hiện tại. Đối chiếu SHA-256 nằm trong gói sandbox.
''')
    p.append(table(['File hiện tại','Mục liên quan','Nội dung cần xem xét khi được duyệt','Đánh dấu'],[
      ['00_Muc_luc_va_Doi_chieu_BM02.md','0.1, 1.1, ADR-03/04/07','Liên kết nghiên cứu bổ sung; phân biệt PoC với hoàn thành hệ thống','LIÊN QUAN — CHƯA SỬA'],
      ['01_Nghiep_vu_Use_Case_UI_UX.md','4.3–4.5, 5.3, 6.7','Ý nghĩa ưu tiên; điều kiện auto; lý do giữ queue/review khi SLA không khả thi','LIÊN QUAN — CHƯA SỬA'],
      ['02_Kien_truc_Du_lieu_API.md','7, 10, 11, 13','Contract runtime/model; snapshot queue order; metadata mới nếu chấp nhận deadline constraint','LIÊN QUAN — CHƯA SỬA'],
      ['03_NLP_Service.md','8.3–8.5, 8.8','So sánh ba phép gộp; lỗi OOD; tiêu chí chọn gate cả category và skills','LIÊN QUAN — CHƯA SỬA'],
      ['04_Assignment_Engine_OR_Tools.md','9.6–9.7, 9.11','SLA proxy; weighted priority; ứng viên queue-deadline và giả định của nó','LIÊN QUAN — CHƯA SỬA'],
      ['05_Kiem_thu_Thuc_nghiem_Tien_do.md','15–16, 18–19','Kết quả pilot, protocol sau khi xem test, gate tích hợp và bằng chứng còn thiếu','LIÊN QUAN — CHƯA SỬA']]))
    p.append('''
Các câu mô tả kế hoạch trong bộ docs được dùng làm đối tượng phân tích. Chúng chưa được xem là bằng chứng chức năng đã hoàn thành. Thư mục `sources/` của project hiện trống; chưa đối chiếu trực tiếp file 06 chứa BM02 nguyên văn hoặc bản DOCX gốc. Khung 12 tuần và mốc ≥70% cuối tuần 9 vẫn giữ nguyên.

## 3. Tổ chức thử nghiệm và giới hạn của bằng chứng

### 3.1. Đã chạy những gì
''')
    p.append(table(['Nhóm','Thực thi'],[
      ['NLP','Model MiniLM đa ngôn ngữ thật; 3 cách gộp similarity; 36 cấu hình validation; test riêng 60 mẫu'],
      ['Engine gốc',f"{engine['snapshots']} snapshot = 9 ca kiểm soát + 60 snapshot giả lập; {engine['total_runs']} lượt thuật toán"],
      ['SLA gate',f"{guard['total_runs']} lượt trên cùng 60 snapshot, cùng quy tắc chặn cho 4 baseline và OR_full"],
      ['Ứng viên queue-deadline','69 lượt độc lập + 60 lượt qua gate; là đề xuất mới'],
      ['Kiểm tra tối ưu','30 bài nhỏ duyệt toàn bộ nghiệm cho OR_full và 30 bài cho queue-deadline; tất cả khớp'],
      ['Pipeline','3 batch tĩnh, mỗi batch tối đa 20 ticket; 3 phương án NLP + gold input, mỗi phương án thử với 3 engine'],
      ['Kiểm tra phụ','Đủ đồng thời nhiều kỹ năng/min-level; capacity 0; dữ liệu sai; UNKNOWN, INFEASIBLE, MODEL_INVALID']]))
    p.append('''
Mỗi snapshot độc lập dùng 8 technician, khoảng 10/16/20 ticket tương ứng nhóm bình thường/kỹ năng hiếm/tải cao. Required skill, availability, capacity phút, active slots, deadline và thứ tự ticket giống nhau giữa các thuật toán trên cùng snapshot. Random chạy 10 seed; các phương pháp còn lại một cấu hình cố định. Số lượt Random không phải số doanh nghiệp hay số snapshot độc lập.

Các giá trị tài nguyên đều giả lập: skill level 3–5; capacity 180/240/300 phút; tải ban đầu 0–120 phút; duration 30/45/60/90/120 phút; deadline 90–1440 phút; khoảng 12% profile unavailable. Nhóm kỹ năng hiếm hạn chế PRINTER_SUPPORT về một profile, profile này có thể không available. Đây là một phân phối chủ động thiết kế để kiểm tra cơ chế, chưa mô tả tổ chức thực tế.

### 3.2. Dataset NLP

150 mẫu tiếng Việt: 50 reference, 40 validation, 60 test. Reference có 10 câu cho mỗi nhóm NETWORK, HARDWARE, SOFTWARE, ACCOUNT_ACCESS, EMAIL_COLLAB. Validation gồm 30 ticket rõ nghĩa và 10 trường hợp review; test gồm 50 ticket rõ nghĩa, cân bằng 10 câu mỗi nhóm, cộng 10 trường hợp review. OTHER được dùng làm nhãn ngoài phạm vi/mơ hồ và route từ chối, không có một classifier OTHER được huấn luyện riêng.

Các câu và nhãn được viết trước inference. Không trùng nguyên văn hay `incident_group_id` giữa các split. Tuy vậy, cùng người tạo cả reference lẫn test, các mẫu cùng chủ đề nghiệp vụ có thể gần về cấu trúc. Group ID và kiểm tra trùng nguyên văn không tự chứng minh không còn tương đồng về template. Các nhãn chưa có chuyên gia độc lập thẩm định; mỗi ticket rõ nghĩa trong pilot chỉ có một required skill và min-level cố định 3. Chưa kiểm chứng độ khó của nhiều skill, phân biệt min-level hay chính sách doanh nghiệp bằng dataset NLP này.

Bộ dữ liệu 150 mẫu là pilot nhỏ hơn mục tiêu khoảng 200 trong docs. Không dùng số 150 để ngầm thay quy mô dataset đã dự kiến. Dữ liệu và mã gán nhãn nằm trong `dataset.json` và `build_dataset.py`.

### 3.3. Môi trường đã đo
''')
    p.append(table(['Thành phần','Giá trị ghi nhận'],[
      ['Python / OS',env['python']+' / '+env['platform']],
      ['CPU logic / luồng NLP',str(env['logical_cpus'])+' / 2 luồng ONNX; CP-SAT 1 search worker'],
      ['OR-Tools',env['packages']['ortools']],['ONNX Runtime',env['packages']['onnxruntime']],
      ['Tokenizer / NumPy',env['packages']['tokenizers']+' / '+env['packages']['numpy']],
      ['Model revision',model['revision']],
      ['File trọng số',f"onnx/model.onnx — {next(x['bytes'] for x in model['files'] if x['file']=='onnx/model.onnx'):,} byte; FP32"],
      ['Model SHA-256','10f7a088420252b26caf819236ca2c9d2987afd0fc06fec7553b542a5655a05a'],
      ['Kiểm tra tải xuống','Hash trọng số khớp LFS oid của revision chính thức'],
      ['Tải model vào session',num(nlp['runtime']['load_seconds'])+' giây, không gồm tải mạng'],
      ['NLP một mẫu đã warm',num(nlp['runtime']['single_warm_mean_ms'])+' ms trung bình; p95 '+num(nlp['runtime']['single_warm_p95_ms'])+' ms, n=20'],
      ['Encode 150 mẫu',num(nlp['runtime']['batch_encoding_seconds'])+' giây, batch 16, có 2 mẫu dài bị chặn auto']]))
    p.append('''
Thử nghiệm dùng model export ONNX chính thức và tự thực hiện masked mean pooling + L2 normalization bằng NumPy. Chưa chạy đối chiếu số học với backend PyTorch, vì vậy báo cáo xác nhận kết quả của cấu hình ONNX FP32 này. Chưa đo peak RAM, tải đồng thời, nhiều request API hoặc thời gian toàn hệ thống.

## 4. NLP trong phương án hiện tại: dữ liệu, phép toán và quyết định

### 4.1. Pipeline nghiệp vụ đề xuất trong docs

`title + description → chuẩn hóa → embedding → điểm từng category → score/margin → skill theo taxonomy/rule → gate thông tin → Policy Service → dữ liệu cho engine`.

Model đề xuất là `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. Model card ghi vector 384 chiều và Apache-2.0; cấu hình sentence encoder giới hạn 128 token. Đây là model embedding cần được đánh giá trên ticket của đề tài. [Model card chính thức](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2).

Input có dấu tiếng Việt, mã lỗi và phủ định được giữ lại. Bộ thử dùng Unicode NFC, không xóa stopword. Token được đếm bằng tokenizer thực. Mẫu quá 128 token được gắn TEXT_TOO_LONG; nếu vẫn encode bản cắt ngắn để xem gợi ý, nó không được qua luồng auto.

### 4.2. Tạo vector và cosine similarity

Với vector token `h_l` và attention mask `a_l`, dùng:

```math
v(t) = (Σ_l a_l h_l) / (Σ_l a_l)
e(t) = v(t) / ||v(t)||₂
cos(t,r) = e(t)ᵀ e(r)
```

Masked mean pooling bỏ phần padding; L2 normalization làm tích vô hướng bằng cosine. Cấu hình pooling của model chỉ bật mean tokens. [Pooling config](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/blob/e8f8c211226b894fcb81acc59f3b34ba3efd5f42/1_Pooling/config.json). Cosine là mức gần nhau trong không gian embedding; không có bước hiệu chuẩn xác suất trong pilot. Cơ sở sentence embedding/cosine có thể tham khảo [Sentence-BERT](https://aclanthology.org/D19-1410/).

Với `R_c` là các câu tham chiếu của category c, ba phương án được so sánh trên cùng embedding:

```math
Max-reference: q_c(t) = max_{r∈R_c} e(t)ᵀ e(r)
Mean-top-3:   q_c(t) = (1/3) Σ_{r trong top 3 của c} e(t)ᵀ e(r)
Centroid:     μ_c = normalize(Σ_{r∈R_c} e(r)); q_c(t) = e(t)ᵀ μ_c

c₁ = argmax_c q_c(t)
s₁ = q_{c₁}(t)
margin = s₁ − q_{c₂}(t), với c₂ là category đứng thứ hai
```

Max-reference là đề xuất chính ở mục 8.3, hai cách còn lại vốn được docs nêu như ablation. Max-reference có thể bị kéo bởi một câu gần tình cờ. Mean-top-3 yêu cầu nhiều bằng chứng gần nhau hơn, nhưng có thể giảm điểm cho ca ít ví dụ. Centroid nén mỗi nhóm thành một tâm, có thể làm mờ các tiểu nhóm như DNS/VPN trong Network. Những nhận xét này là giải thích cơ chế; mức ảnh hưởng thực tế phải dựa số đo.

Với 50 reference và vector float32, ma trận reference chỉ khoảng 75 KiB. Một ticket cần 50 tích vô hướng 384 chiều; trong quy mô này encode model mới là phần đáng đo, chưa cần hạ tầng tìm kiếm vector riêng.

### 4.3. Skill, priority và gate

Skill trong pilot được ánh xạ bằng rule dễ kiểm tra: VPN→WIFI_VPN; DNS/tên miền/phân giải→DNS_CONNECTIVITY; máy in→PRINTER_SUPPORT; Windows/hệ điều hành/driver→OS_SUPPORT; quyền/nhóm/thư mục trong category Account→PERMISSION_SUPPORT; Teams/lịch trong Email→COLLAB_SUPPORT. Trường hợp còn lại dùng skill nền của category. Bộ rule này là hiện thực hóa nhỏ của phương án ở docs, chưa phải toàn bộ bộ rule đã được xác nhận nghiệp vụ.

Min-level 3 là cấu hình prototype. Không coi score embedding là năng lực technician. Impact và urgency được người gửi cung cấp; priority vẫn do ma trận policy. Urgency/Critical flags trong pilot dùng rule; chưa đánh giá một mô hình học riêng cho urgency.

```math
nlp_pass = (s₁ ≥ τ_score) ∧ (margin ≥ τ_margin) ∧ không có blocker
information_pass = nlp_pass ∨ manual_validated_for_current_revision
auto_ready = information_pass ∧ policy hợp lệ ∧ chưa có Critical/review blocker
```

Sandbox chỉ chạy nhánh tự động và chặn review; không mô phỏng một Supervisor thực sự xác nhận. Các blocker gồm thiếu impact/urgency, mô tả mơ hồ, nhiều vấn đề, Critical, mâu thuẫn urgency và quá dài. Nhận diện bằng rule còn hạn chế về ngữ cảnh và phủ định; score cao không giải quyết được điểm yếu này.

### 4.4. Chọn ngưỡng và kết quả NLP

Thử đúng lưới đề xuất `τ_score∈{0.45,0.55,0.65,0.75}` và `τ_margin∈{0.03,0.07,0.12}`. Quy tắc chọn đã viết trước test: ưu tiên coverage validation cao nhất, yêu cầu không lọt mẫu review validation, selective category error ≤10% và ít nhất 10 mẫu được chấp nhận. Khi hòa, ưu tiên lỗi thấp rồi ngưỡng cao hơn. Cả ba cách chọn được 0.45 và 0.03 trên bộ validation này. Đây là kết quả chọn của pilot, chưa phải ngưỡng vận hành.

**Mẫu số:** accuracy/F1/skill dưới đây đo trên 50 ticket test rõ nghĩa. Coverage tính trên toàn bộ 60 test. Unsafe pass tính trên 10 mẫu gold yêu cầu review. Selective error là lỗi category trên số qua gate, có tính việc mẫu OTHER lọt qua. Số “đúng đủ” còn yêu cầu skill đúng và không thuộc nhóm review.
''')
    p.append(table(['Phép gộp','Accuracy rõ nghĩa','Macro-F1','Skill exact','Qua gate /60','Lỗi category trong nhóm qua','Review lọt /10','Đúng đủ qua gate'],[
      [method,f"{round(v['test']['raw_known_accuracy']*50)}/50",num(v['test']['known_macro_f1']),f"{round(v['test']['raw_known_skill_exact']*50)}/50",f"{v['test']['passed']}/60 ({pct(v['test']['coverage'])})",pct(v['test']['selective_error']),str(v['test']['unsafe_count'])+'/10',v['test']['valid_auto_count']]
      for method,v in nlp['variants'].items()]))
    p.append('''
Mean-top-3 và centroid không có lỗi trong nhóm được chấp nhận ở test pilot; số mẫu còn nhỏ và cùng một người xây dựng. Không diễn giải 0 lỗi là độ tin cậy 100%. Nếu chọn thay max-reference sau khi xem bảng này thì đó là quyết định phát triển tiếp, cần holdout mới để đánh giá.

Tiêu chí gate còn một lỗ hổng: trên validation, max-reference có category đúng ở 25/25 mẫu chấp nhận nhưng chỉ 23/25 đúng đủ skill; mean-top-3 là 22/24. Vì quy tắc chọn chỉ chặn lỗi category và mẫu review, nó vẫn cho phép lỗi requirement. Lần validation tiếp theo cần thêm tiêu chí skill/requirement và các lỗi nghiêm trọng, chưa sửa ngưỡng trên test hiện tại.

### 4.5. Ví dụ output thật và phân tích lỗi
''')
    examples=read('nlp_errors.json')
    p.append(table(['Ticket test','Gold','Max-reference output','Gate và ý nghĩa'],[
      ['P082: VPN báo tunnel connection failed','NETWORK / WIFI_VPN','score 0.8670; margin 0.4881; NETWORK / WIFI_VPN','Qua gate, đúng trong pilot'],
      ['P097: Ổ SSD không xuất hiện trong BIOS','HARDWARE / PC_HARDWARE','SOFTWARE / APP_SUPPORT; score 0.3992','LOW_SCORE chặn auto; gate đã chặn một sai phân loại'],
      ['P113: User báo disabled trên màn hình đăng nhập','ACCOUNT_ACCESS / IDENTITY_ACCESS','HARDWARE / PC_HARDWARE; score 0.5804; margin 0.0402','Qua gate nhưng sai; tín hiệu giao diện/thiết bị có thể lấn ý nghĩa tài khoản'],
      ['P142: Đăng ký nghỉ phép tuần sau','OTHER, phải review','ACCOUNT_ACCESS / IDENTITY_ACCESS; score 0.5025; margin 0.0916','Qua gate sai phạm vi; similarity cao tương đối vẫn có thể là OOD']]))
    p.append('''
Đề xuất phát triển tiếp: bổ sung nhóm phản ví dụ ngoài IT, thuật ngữ tài khoản Anh–Việt, thông tin phân biệt quyền với kết nối, kiểm tra đầy đủ requirement và kịch bản phủ định. Các lỗi test đã xem chỉ dùng làm dữ liệu phát triển ở vòng sau hoặc bài minh họa; không tiếp tục gọi cùng tập này là test chưa thấy.

## 5. OR-Tools trong phương án hiện tại: mô hình toán cụ thể

### 5.1. Snapshot, biến và ràng buộc bắt buộc

`I` là batch ticket đã qua thông tin/policy gate, chưa có owner; `J` là technician. `d_i` là phút ước lượng; `l_j` là remaining workload đang cam kết; `h_j` là capacity horizon; `n_j/N_j` là active count/limit. Tính `c_j=max(0,h_j−l_j)` và `b_j=max(0,N_j−n_j)`.

```math
x_ij ∈ {0,1}: ticket i giao cho technician j
u_i ∈ {0,1}: ticket i chưa giao

Σ_j x_ij + u_i = 1                    ∀i
Σ_i d_i x_ij ≤ c_j                    ∀j
Σ_i x_ij ≤ b_j                        ∀j
x_ij chỉ tồn tại khi đủ mandatory skill/min-level và availability
```

Assignment cũ không đưa vào tập quyết định; tải và active count của nó đã trừ trong snapshot. V1 không tự đảo người phụ trách cũ. Capacity là lượng việc cam kết, chưa tự xác định thời điểm start/finish. Mẫu OR-Tools về [assignment có kích thước công việc](https://developers.google.com/optimization/assignment/assignment_cp) là nền tham khảo; công thức đầy đủ ở đây là mô hình của đề tài.

Có `u_i` nên all-unassigned là nghiệm hợp lệ khi input/constraints nhất quán. Existing overload được clamp capacity mới về 0; không dùng nó để làm cả model vô nghiệm. Các phép toán solver dùng số nguyên; score/cost được scale về 0–1000. [Hướng dẫn CP-SAT](https://developers.google.com/optimization/cp/cp_solver).

### 5.2. Skill cost, cân bằng tải và SLA proxy

```math
fit_ij = [Σ_{k∈K_i} w_ik (level_jk/5)] / [Σ_{k∈K_i} w_ik]
s_ij   = round(1000 (1−fit_ij))
L_j    = l_j + Σ_i d_i x_ij
1000 L_j ≤ h_j z
r_ij   = min(1000, round(1000 max(0,l_j+d_i−A_ij)/240))
```

Chỉ chấm điểm sau khi đạt skill tối thiểu. Sandbox phần lớn dùng một required skill/ticket và importance 1; có ca phụ kiểm tra đồng thời hai mandatory skills với mức tối thiểu khác nhau. Tập tính z gồm technician available và h>0, kể cả không phù hợp skill batch. Miền z cho phép overload cũ, không giới hạn cứng 1000.

`z` là tải tương đối lớn nhất. Minimize tổng `L_j` riêng lẻ không có tác dụng cân bằng khi tổng việc giao cố định; z có thể phân biệt cách chia. Ví dụ A có 60/120 phút, B có 0/120, giao thêm ticket 60 phút: chọn A cho z=1000; chọn B cho z=500. Nếu cả hai skill level 4, s=200 và risk=0 thì phần chi phí `s+2z` là 2200 so với 1200, nghiêng về B.

Trong sandbox, `A_ij=min(due_minutes_i,h_j)` với giả định còn trong một cửa sổ làm việc liên tục. r là ước lượng backlog hiện có cộng riêng ticket i; không cộng các ticket khác mới giao cùng batch. Điểm mù này được kiểm tra ở mục 7.1.

### 5.3. Hàm mục tiêu gốc và ý nghĩa ưu tiên

```math
p_i = 9 cho P2, 3 cho P3, 1 cho P4; P1 đi review/manual route
U = Σ_i p_i u_i
V = α Σ_ij s_ij x_ij + β z + γ Σ_ij p_i r_ij x_ij
min F = M U + V

V_max = α |I| 1000 + β z_max + γ (Σ_i p_i) 1000
M = V_max + 1
```

Khi nghiệm tối ưu được chứng minh, giảm một đơn vị U luôn quan trọng hơn mọi cải thiện V trong miền đã chặn. Sau đó solver chọn nghiệm U tốt nhất có V thấp. Với time limit chỉ đạt FEASIBLE, không được khẳng định hai mức đã tối ưu. Cần kiểm tra miền số nguyên/overflow khi mở rộng batch và hệ số.

Ưu tiên trong U là theo tổng trọng số. Một P2 có weight 9 có thể nhường cho mười P4 weight 1 nếu tổng việc tranh cùng capacity. Đây là chính sách được biểu diễn đúng theo công thức, không phải lỗi solver.

### 5.4. Các biến thể đã chạy
''')
    p.append(table(['Biến thể','Mục tiêu / khác biệt','Vị trí trong đề xuất'],[
      ['OR_coverage_skill','α=1, β=0, γ=0; giảm U rồi ưu tiên skill','Ablation của công thức gốc'],
      ['OR_load','α=1, β=2, γ=0','Ablation để xem tác động tải'],
      ['OR_full','α=1, β=2, γ=2','Cấu hình mẫu chính của docs'],
      ['OR_lex_priority','Giảm số P2 chưa giao, cố định; rồi P3, P4; cuối cùng V','Thử tùy chọn ưu tiên tuyệt đối vốn được docs nhắc; chưa chọn mặc định'],
      ['OR_queue_deadline','Giữ OR_full và thêm deadline khả thi theo queue cố định','ĐỀ XUẤT MỚI CHỜ DUYỆT']]))
    p.append('''
Mọi baseline đều lọc đủ skill/availability/phút/active slots. Random dùng PRNG seed; Round-robin theo ID và cursor; Least workload dùng remaining phút, hòa theo utilization rồi ID; Skill first dùng fit, hòa theo workload rồi ID. Thứ tự ticket là priority → deadline → ID trong dữ liệu đồng thời này. Trong từng snapshot độc lập, cursor khởi tạo lại; chưa phải mô phỏng lịch nhiều batch có cursor tích lũy qua ngày.

## 6. Kết quả engine: phân biệt nghiệm thô với kết quả qua SLA gate

### 6.1. Nghiệm thô trước chặn SLA

Bảng đầu cố ý chưa bật pre/post SLA blocker cho mọi thuật toán, nhằm quan sát riêng objective/risk proxy. Đây chưa phải tỷ lệ auto assignment cuối cùng của policy đầy đủ. Mỗi ô là assigned rate trung bình trên 20 snapshot; Random còn trung bình 10 seed mỗi snapshot.
''')
    methods=['random','round_robin','least_workload','skill_first','OR_coverage_skill','OR_load','OR_full','OR_lex_priority']
    p.append(table(['Phương pháp','Bình thường: 10 ticket','Kỹ năng hiếm: 16 ticket','Tải cao: 20 ticket'],[
      [a]+[pct(find(engine['summary'],r,a)['assigned_rate']) for r in ['normal','scarce','overloaded']] for a in methods]))
    p.append('''
Weighted coverage cần đi kèm raw assigned rate, vì solver tối ưu tổng weight. Kết quả OR_full so với Least workload:
''')
    p.append(table(['Nhóm','Least workload: weighted','OR_full: weighted','OR_full: tổng ms trung bình /p95','OR_full: status'],[
      [r,pct(find(engine['summary'],r,'least_workload')['weighted_coverage']),pct(find(engine['summary'],r,'OR_full')['weighted_coverage']),num(find(engine['summary'],r,'OR_full')['total_ms'])+' / '+num(find(engine['summary'],r,'OR_full')['p95_total_ms']),str(find(engine['summary'],r,'OR_full')['statuses'])] for r in ['normal','scarce','overloaded']]))
    p.append(f'''
Tất cả {engine['total_runs']} lượt chính không có hard violation theo validator; các lượt CP-SAT chính đều OPTIMAL trong giới hạn 2 giây. Bài thăm dò time limit bằng 0 trả UNKNOWN và không lấy nghiệm. Bài mâu thuẫn chủ động trả INFEASIBLE; bài overflow chủ động trả MODEL_INVALID. Hai bài này là kiểm tra status, không phải tình huống thiếu người hợp lệ trong model có u_i.

Kiểm tra duyệt toàn bộ nghiệm trên {verify['exhaustive_cases']} bài nhỏ xác nhận objective tối ưu của OR_full. Việc này kiểm tra mô hình/cài đặt trong miền nhỏ, chưa thay cho kiểm thử API, transaction hoặc lịch vận hành.

### 6.2. Tác động riêng của skill, tải và risk
''')
    p.append(table(['Nhóm / cấu hình','Max utilization trung bình','Mean skill fit','Ticket giao dự kiến trễ / snapshot'],[
      [r+' / '+a,num(find(engine['summary'],r,a)['max_util']),num(find(engine['summary'],r,a)['mean_skill_fit']),num(find(engine['summary'],r,a)['projected_late_assigned'])]
      for r in ['normal','scarce','overloaded'] for a in ['OR_coverage_skill','OR_load','OR_full']]))
    p.append('''
Thành phần tải giảm max utilization rõ hơn ở nhóm bình thường/kỹ năng hiếm; ở nhóm tải cao, max utilization thường đã bằng 1 nên z ít phân biệt thêm được các nghiệm. Risk proxy có ích ở một số snapshot, nhưng không luôn làm projected late tốt hơn Least workload. Đánh đổi skill/tải/risk hiện ra trong mean fit; không nên chỉ nhìn skill score trung bình của nhóm được giao rồi tuyên bố phương pháp thắng.

### 6.3. Bật pre/post SLA gate theo cách cụ thể hóa hiện tại

Để chạy được gate còn chưa chốt số trong docs, sandbox chọn policy thử: trước giải, review khi quá hạn hoặc risk tốt nhất >250/1000; sau giải, xếp hàng từng technician theo priority→deadline→ID, giữ backlog cũ trước việc mới, kiểm tra finish≤due. Nếu có ticket trễ, chưa chốt proposal, đưa các ticket đó sang review và giải lại; tối đa 3 lần. Dùng cùng gate cho cả baseline và OR. Các số 250 và 3 là cấu hình thử, chưa được validation nghiệp vụ.

Nếu hết số lần mà proposal vẫn không đạt, không chốt proposal đó. Tỷ lệ cuối vẫn chia cho toàn bộ batch đầu vào, gồm cả ticket bị review/để lại. Bảng dưới là assigned rate **sau gate**:
''')
    p.append(table(['Phương pháp sau gate','Bình thường','Kỹ năng hiếm','Tải cao'],[
      [a]+[pct(find(guard['summary'],r,a)['assigned_rate']) for r in ['normal','scarce','overloaded']] for a in ['random','round_robin','least_workload','skill_first','OR_full']]))
    p.append('''
**Điểm yếu cần sửa trước khi tích hợp:** OR_full giảm mạnh sau gate trong nhóm tải cao, kém Least workload. Solver được tối ưu cho coverage trước, nhưng gate sau đó loại các ticket dự kiến trễ và không thử giữ cùng ticket để chọn technician khác. Việc tối ưu rồi loại ticket có thể phá lợi thế của nghiệm batch. Đây là kết quả thực nghiệm bất lợi cho cách ghép policy hiện tại, cần được giữ trong báo cáo.

Trong mô hình thời gian xác định này, gate làm projected late của các assignment cuối bằng 0 theo chính quy tắc loại của nó. Điều đó không đồng nghĩa tỷ lệ SLA toàn hệ thống bằng 0: ticket không giao/review còn tồn tại, chưa có finish time hoặc thời gian can thiệp của con người. Đây là queue projection trên snapshot, chưa phải simulator sự kiện rời rạc đầy đủ ở mục 16.6 trong docs.

## 7. Ba phản ví dụ quyết định chính sách

### 7.1. Risk riêng từng cặp không nhìn thấy cả batch

Một technician, capacity 120 phút, tải cũ 0; hai ticket cùng priority, mỗi việc 60 phút, deadline sau 90 phút. Với từng cặp, `l+d−A=0+60−90<0`, nên r=0. Solver gốc giao cả hai vì tổng 120 vừa capacity. Khi xử lý tuần tự, finish=60 và 120; ticket thứ hai trễ 30 phút.

Sandbox tái hiện đúng: OR_full giao 2/2, projected late=1. Gate sau giải phải bỏ một ticket và giải lại để còn 1/2. Cần làm rõ hoàn thành đúng deadline trong khung lịch nào trước khi gọi capacity/SLA là ràng buộc bảo đảm thời gian.

### 7.2. Ưu tiên trọng số khác với ưu tiên tuyệt đối

Một người có 100 phút, một P2 cần 100 phút, mười P4 mỗi việc 10 phút; active limit 11. OR_full chọn mười P4: coverage 10/11 và weighted coverage 10/19. OR_lex_priority chọn P2: coverage 1/11 và weighted coverage 9/19. Cả hai hợp lệ theo chính sách tương ứng. Cần người thực hiện xác nhận ý nghĩa nghiệp vụ mong muốn, không chọn chỉ vì tỷ lệ giao của một cách cao hơn.

### 7.3. Tự động giao đúng model vẫn có thể sai nghiệp vụ

P113 bị NLP hiểu thành Hardware thay vì Account; engine chọn người thỏa PC_HARDWARE. Ràng buộc model đều đúng nhưng gold requirement IDENTITY_ACCESS không được đáp ứng. P142 là nghỉ phép ngoài phạm vi, vẫn có thể được nhận như yêu cầu tài khoản. Điều kiện hợp lệ dựa trên requirement suy ra và chất lượng requirement thật phải được đo riêng.

## 8. Đề xuất mới: deadline theo hàng đợi cố định ngay trong solver

**Trạng thái:** CHỜ DUYỆT. Phần này chưa có như một constraint trong file 04 hiện tại. Động cơ là khắc phục ca ở mục 7.1 và việc loại ticket sau giải làm mất coverage ở mục 6.3.

Giả định một technician xử lý tuần tự; thứ tự việc mới cố định theo priority→due→ID, backlog cũ coi như đứng trước tất cả việc mới. Gọi `k≼i` là các ticket mới đứng trước hoặc bằng i trong thứ tự đó:

```math
x_ij = 1 ⇒ l_j + Σ_{k≼i} d_k x_kj ≤ A_ij
```

Nếu i được giao cho j, tổng việc trước nó cộng chính nó phải vừa số phút làm việc có thể có trước deadline. Khi i không giao cho j, constraint đó không bắt buộc. CP-SAT hỗ trợ ràng buộc có điều kiện; phần hiện thực dùng `only_enforce_if(x_ij)`. [Google — Channeling constraints](https://developers.google.com/optimization/cp/channeling).

Ứng viên giữ nguyên skill, availability, capacity, active slots, ownership và objective OR_full. Nó không chọn thứ tự tối ưu hoặc tạo lịch start/end; nó kiểm tra deadline theo một thứ tự đã chọn trước. Có thêm khoảng một constraint cho mỗi cặp ticket–technician có thể giao. Điều kiện chỉ có ý nghĩa khi A_ij và thứ tự xử lý thật khớp giả định.

### 8.1. Kết quả so sánh sau cùng một gate
''')
    p.append(table(['Nhóm','Least workload sau gate','OR_full sau gate','Queue-deadline sau gate','Queue-deadline weighted coverage','ms trung bình qua gate'],[
      [r,pct(find(guard['summary'],r,'least_workload')['assigned_rate']),pct(find(guard['summary'],r,'OR_full')['assigned_rate']),pct(q['guarded_assigned_rate']),pct(q['guarded_weighted_coverage']),num(q['guarded_mean_ms'])]
      for r in ['normal','scarce','overloaded'] for q in queue['summary'] if q['regime']==r]))
    p.append(f'''
Ứng viên đạt projected late=0 và hard violation=0 trên 69 snapshot đã chạy, với duration được coi là chính xác. {verifyq['exhaustive_cases']} bài nhỏ có kiểm tra duyệt toàn bộ nghiệm đều khớp objective tối ưu. Ca hai ticket deadline 90 phút được giải đúng thành chỉ giao một ticket.

Đây là kết quả chọn mô hình trên cùng bộ scenario đã dùng phát hiện vấn đề, có thiên lệch phát triển. Cần tập scenario mới để xác nhận. Mức tăng coverage không phải chứng minh phương án tổng quát hơn cho lịch nhiều ca, nghỉ lễ, preemption hoặc đội nhiều công đoạn.

### 8.2. Độ nhạy với sai số duration

Giữ nguyên assignment cuối, giả sử backlog và thời lượng thật cùng tăng 25% so với estimate. Projected late lại xuất hiện:
''')
    p.append(table(['Nhóm','Least workload: số trễ TB','OR_full: số trễ TB','Queue-deadline: số trễ TB'],[
      [r,num(find(guard['summary'],r,'least_workload')['mean_late_if_25pct_longer']),num(find(guard['summary'],r,'OR_full')['mean_late_if_25pct_longer']),num(q['guarded_mean_late_if_25pct_longer'])]
      for r in ['normal','scarce','overloaded'] for q in queue['summary'] if q['regime']==r]))
    p.append('''
Queue-deadline có thể nhận nhiều việc gần hạn nên số ticket trễ tuyệt đối khi estimate sai cũng cao hơn. Muốn so sánh tỷ lệ cần báo cùng denominator và cả coverage; không dùng riêng count này để kết luận phương án tệ hơn. Cần bổ sung phân phối duration thực, khoảng an toàn hoặc thử độ nhạy có kiểm soát; buffer không nên được chọn tùy ý từ test đã xem.

Đề xuất áp dụng cho v1 nếu được duyệt: ghi rõ queue order và giả định backlog; hard deadline constraint chỉ vận hành theo policy đã xác nhận; vẫn hiển thị “dự kiến/nguy cơ” và theo dõi SLA thật. Nếu dữ liệu duration chưa đáng tin, triển khai chế độ shadow để quan sát proposal trước khi mở rộng tự giao. Quy tắc Critical, thông tin thiếu và người không đủ skill vẫn chặn theo thiết kế hiện tại.

## 9. Mô phỏng chất lượng output toàn pipeline

60 ticket test được xáo trộn cố định và chia 3 batch độc lập. Mỗi batch có 5 specialist theo domain, một profile flex, capacity 240 phút/profile; ticket 60 phút, deadline 480 phút. Tài nguyên reset giữa các batch; chưa mô phỏng tiến độ thực theo thời gian. Nhánh gold input dùng đúng requirement/review label để xem giới hạn nguồn lực khi hiểu ticket hoàn hảo. Cùng resource snapshot cho mọi phương án.

“Đúng đủ được giao” đòi hỏi ticket không cần review theo gold, category/skill suy ra đúng và technician đáp ứng gold skill. Hard violation suy ra đo theo requirement mà NLP đưa cho engine. Hai loại đo này không thay thế nhau.
''')
    p.append(table(['NLP / engine','Qua gate','Được giao','Đúng đủ được giao /60','Review gold vẫn giao','Thiếu gold skill','Hard violation theo input'],[
      [x['method']+' / '+x['algorithm'],x['gate_passed'],x['assigned'],str(x['correct_auto_assigned'])+'/60',x['review_required_but_assigned'],x['gold_skill_violation'],x['hard_violations_inferred']]
      for x in pipe if x['algorithm'] in ['least_workload','OR_full']]))
    p.append('''
Trong nhánh max-reference + OR_full, các constraint theo dữ liệu suy ra đều hợp lệ nhưng có ticket review bị giao và người thiếu skill theo gold. Least workload tình cờ không giao mẫu review đó vì nguồn lực đã được dùng theo thứ tự khác; điều này không có nghĩa baseline hiểu OOD tốt hơn. Engine không sửa được sai ngữ nghĩa của NLP.

Ở pipeline này OR_full cũng không vượt baseline ở nhánh gold input vì cấu trúc nguồn lực đơn giản; đây là một kết quả tương đương cần báo. Ưu thế batch phải được chứng minh ở kịch bản cạnh tranh tài nguyên phù hợp, không mặc định thắng mọi batch.

Mean-top-3 giảm tự động hóa còn 43/60 nhưng các assignment của nó đúng đủ trong pilot. Kết quả này gợi ý kiểm tra tiếp một gate thận trọng hơn; chưa đủ bằng chứng chọn cấu hình cuối cùng.

## 10. Đánh giá tính khả thi
''')
    p.append(table(['Mặt đánh giá','Kết luận từ bằng chứng hiện có','Điều kiện / rủi ro'],[
      ['Chạy NLP local','Khả thi về runtime trong pilot; warm inference cỡ vài chục ms trên CPU máy thử','Chưa đo peak RAM/tải đồng thời; khoảng 470 MB trọng số, cần cache model cho demo'],
      ['NLP đúng nghiệp vụ','Có tín hiệu tốt ở ticket rõ nghĩa; gate hiện tại chưa đủ tin cậy','OOD, thuật ngữ Anh–Việt, rule/skill, nhãn cùng người viết; cần holdout và người rà nhãn độc lập'],
      ['OR-Tools quy mô đề tài','Khả thi với batch 10–20 và 8 technician, nghiệm tối ưu ở các lượt chính','Chưa chứng minh cho quy mô lớn; kiểm soát integer domain/time limit'],
      ['SLA proxy + gate hiện tại','Chưa nên giữ nguyên để khẳng định hiệu quả auto assignment','Counterexample và nhóm tải cao cho thấy policy sau solver có thể phá coverage'],
      ['Queue-deadline mới','Khả thi trong giả định queue cố định; đáng đưa vào thử nghiệm tiếp','Nhạy estimate, backlog/thứ tự thật, thời gian trôi trong lúc giải; chưa duyệt'],
      ['Backend/DB an toàn','Thiết kế có hướng xử lý; sandbox chưa xác nhận','Chưa thử MySQL unique guard/transaction/lease/idempotency/restart/RBAC'],
      ['Khối lượng cá nhân','Phù hợp nếu ưu tiên dataset, hai PoC và pipeline tối thiểu','UI/KB/Vendor không được làm mất thời gian kiểm chứng lõi; chưa thể kết luận đạt rubric 70%'],
      ['Đóng góp nghiên cứu','Có câu hỏi và phép đối chứng cụ thể','Không chỉ báo accuracy hoặc status OPTIMAL; phải phân tích tradeoff và trường hợp thua baseline']]))
    p.append(r'''
Phương án NLP + OR-Tools đáng tiếp tục vì có hai bài toán rõ: chuyển ngôn ngữ thành requirement và phân bổ tài nguyên theo policy. Bằng chứng hiện tại ủng hộ khả năng hiện thực hóa, đồng thời bác bỏ việc xem cấu hình SLA mẫu như một giải pháp đã được chứng minh. Các vấn đề phát hiện nằm ở dữ liệu/policy và sự ghép các bước, không thể khắc phục chỉ bằng gọi solver lâu hơn.

## 11. Hướng đi tiếp theo đề xuất để duyệt

### 11.1. Các quyết định cần chốt trước khi sửa docs cũ

| Mã | Quyết định cần duyệt | Đề xuất sau pilot | Bằng chứng / giới hạn |
| --- | --- | --- | --- |
| D-01 | Phép gộp NLP mặc định | Giữ max-reference làm mốc, đưa mean-top-3 vào validation vòng mới; chọn dựa coverage và cả lỗi skill/OOD | Không chuyển ngay chỉ vì test pilot đẹp hơn |
| D-02 | Ý nghĩa priority | Giữ weighted priority nếu chấp nhận tradeoff 9/3/1; dùng lexicographic khi nghiệp vụ đòi ưu tiên tuyệt đối | Ca một P2 so với mười P4 buộc phải chốt rõ |
| D-03 | Cách xét SLA | Thử queue-deadline với giả định cố định, so cùng gate; chưa chốt OR_full + chặn sau làm mặc định | 77% so với 54.25% assigned sau gate ở nhóm tải cao của pilot |
| D-04 | Nguồn requirement và duration | Xây task-policy tối thiểu, có rubric xác nhận skill và duration; bổ sung mẫu khó | NLP không tự đánh giá skill technician; min-level 3/duration mẫu chưa phải số đo thật |
| D-05 | Cơ chế mở tự giao | Hoàn tất luồng thật và kiểm tra shadow/gate trước khi mở rộng auto | Chưa có bằng chứng worker/DB/RBAC trong sandbox này |

IT Manager vẫn là một vai trò trong docs hiện tại. Việc gộp với Supervisor là một quyết định phạm vi riêng, chưa tự thay đổi trong phân tích này.

### 11.2. Thứ tự công việc có đầu ra kiểm tra được

| Bước | Việc làm | Đầu ra / điều kiện hoàn thành |
| --- | --- | --- |
| 1 | Duyệt ba quyết định lõi D-01/D-02/D-03 và các giả định | Biên bản quyết định/ADR; enum, queue order, ngưỡng chọn bằng validation; chưa sửa docs khi chưa duyệt |
| 2 | Audit source/schema hiện có và dữ liệu nghiệp vụ | Mapping DB cũ→mới, schema thật; danh mục skill/task/duration có người xác nhận; không suy từ con số 13 bảng trong chat cũ |
| 3 | Dataset vòng mới và rubric | Mở rộng khoảng 200 mẫu hoặc mức được chốt; tách incident family phù hợp; phần test mới khóa trước thay đổi; có người rà một phần nhãn |
| 4 | Đóng gói hai lõi thành module cùng contract | NLP result có model/ref/rule/revision; engine nhận snapshot/return proposal; validator riêng; baseline tái sử dụng cùng input |
| 5 | Tích hợp một luồng thật | Create ticket+job→NLP→gate→batch→revalidate→commit→technician resolve→requester close; một owner, không mất job |
| 6 | Hoàn tất ngoại lệ và kiểm thử MySQL | Critical, low score, no capacity, unable/reassign, stale snapshot, key lặp, restart, RBAC, SLA warning có expected/actual |
| 7 | Đánh giá lại và viết chương thực nghiệm | NLP/engine/end-to-end riêng; raw và qua gate; số không giao/review, estimate sensitivity; không bỏ các trường hợp thua baseline |

Đặt các đầu ra vào đúng nhóm tuần 5–6, 7–8, 9 và 10–12 của khung BM02 theo tiến độ thực tế, không tự xác định đang ở tuần nào và không chuyển lịch thành 8 tuần. Hoàn thành sandbox này chưa đồng nghĩa hoàn thành hai PoC đã tích hợp hoặc đạt ≥70% chức năng.

### 11.3. Những thay đổi chỉ thực hiện sau duyệt

Nếu D-01 được chấp thuận, cập nhật đồng bộ mục 8.3–8.5 trong file 03, experiment protocol ở 05 và metadata ở 02. Nếu D-03 được chấp thuận, cập nhật mô hình/giả định/validator ở 04, SLA/exception ở 01, snapshot contract và reason codes ở 02, acceptance cases ở 05, rồi mục lục/ADR ở 00. Lý do chưa giao cần dựa bằng chứng: thiếu skill, thiếu capacity, cạnh tranh batch hay không khả thi theo deadline/queue; không gộp tất cả thành lỗi solver.

## 12. Những gì sandbox chưa chứng minh

- Chưa truy cập database thật, chưa xác nhận migration từ DB đang dùng hoặc cập nhật source ứng dụng.
- Chưa chạy transaction cạnh tranh, unique active assignment, claim/lease recovery, version revalidation, phân quyền API hoặc thông báo thật.
- Chưa mô phỏng full arrival stream, lịch nhiều ca/ngày nghỉ, manual review delay, thay đổi availability trong lúc giải hoặc nhiều vòng reassign.
- Chưa chứng minh skill/rubric/duration do doanh nghiệp xác nhận, hoặc NLP đủ tốt trên dữ liệu thật.
- Chưa chứng minh reliability OOD, Critical signals và phủ định bằng 10 mẫu review; không có xác suất hiệu chuẩn.
- Chưa đo chất lượng với nhiều mandatory skill trên dataset NLP hoặc mức tối thiểu do model suy ra.
- Các số SLA là projected completion trên snapshot, không được gọi là SLA thực tế, tỷ lệ toàn hệ thống hoặc cam kết đáp ứng.
- Chưa có dữ liệu giảng viên duyệt BM02 trong workspace; nội dung đề xuất này chờ người thực hiện duyệt trước khi nhập vào bộ docs.

## 13. Bằng chứng và cách chạy lại

Gói `sandbox/` đi kèm báo cáo chứa dataset, raw outcomes, validation grid, locked config, environment/model manifest, các kết quả kiểm chứng và script. Có bảng CSV để mở bằng Excel. Model và thư viện không đóng vào ZIP; script tải đúng revision và kiểm tra hash.

Các file kết quả chính:

| File trong sandbox | Nội dung |
| --- | --- |
| dataset.json / experiment_manifest.json | Mẫu, nhãn, split, provenance, checksum script và docs |
| nlp_results.json / nlp_predictions.json / nlp_errors.json | Metric, từng output và lỗi đã phân tích |
| nlp_validation_grid.json / locked_nlp_config.json | 36 cấu hình validation và lựa chọn trước test |
| model_manifest.json / environment.json | Revision, backend, file hash và package version |
| assignment_snapshots.json / assignment_outcomes.json | Nguồn lực đầu vào và 1.173 lượt chính |
| assignment_results.json / engine_metrics.csv | Metric nghiệm thô, controlled cases, trạng thái solver |
| guarded_assignment_results.json / guarded_assignment_outcomes.json | Kết quả và 840 lượt pre/post gate |
| queue_candidate_results.json / queue_candidate_*outcomes.json | Ứng viên đề xuất mới |
| duration_sensitivity.json | Projection khi duration/backlog nhân 0.75/1/1.25/1.5 |
| pipeline_results.json / pipeline_outcomes.json | Gold/NLP qua cùng tài nguyên và các engine |
| verification_results.json / verification_queue_results.json | 30+30 bài duyệt hết nghiệm |
| edge_verification_results.json | Min-level đồng thời, capacity 0, input không hợp lệ |
| existing_document_hashes.json | Dấu vân tay file hiện tại; xác nhận không đổi |

Trong thư mục sandbox đã giải nén, dùng Python 3.12 và PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-sandbox.txt
$env:PYTHONUTF8 = '1'
$env:PYTHONHASHSEED = '0'
.\.venv\Scripts\python.exe fetch_model.py
.\.venv\Scripts\python.exe nlp_experiment.py
.\.venv\Scripts\python.exe assignment_experiment.py
.\.venv\Scripts\python.exe guard_experiment.py
.\.venv\Scripts\python.exe queue_candidate_experiment.py
.\.venv\Scripts\python.exe pipeline_and_verify.py
.\.venv\Scripts\python.exe edge_verification.py
.\.venv\Scripts\python.exe verify_queue.py
```

Model/OS/package/hardware khác có thể làm thay đổi timing hoặc nghiệm hòa điểm. So sánh tính hợp lệ, objective và metric; không yêu cầu technician ID giống hệt khi có nhiều nghiệm tối ưu. Script NLP chạy lại cùng dataset để tái lập không tạo ra một test độc lập mới. Bản xuất báo cáo là snapshot kết quả của lần nghiên cứu này.

## 14. Nguồn kỹ thuật được đối chiếu

Ngày đối chiếu: 17/10/2026. Nguồn xác nhận primitive kỹ thuật; các nhận xét so sánh và chỉ số trong báo cáo được tính từ sandbox của dự án.

- [Google OR-Tools — CP-SAT Solver](https://developers.google.com/optimization/cp/cp_solver): số nguyên, status và cách chỉ đọc nghiệm hợp lệ.
- [Google OR-Tools — Assignment with Task Sizes](https://developers.google.com/optimization/assignment/assignment_cp): nền mô hình phân công có capacity theo lượng việc.
- [Google OR-Tools — Channeling Constraints](https://developers.google.com/optimization/cp/channeling): conditional constraint dùng trong ứng viên queue-deadline.
- [Sentence Transformers — Model card MiniLM đa ngôn ngữ](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2): model gốc và cấu hình.
- [Model revision dùng thử](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42): trọng số và tokenizer được pin.
- [Sentence Transformers — Semantic Textual Similarity](https://sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html): phép tương đồng sentence embedding.
- [Sentence Transformers — Efficiency](https://sbert.net/docs/sentence_transformer/usage/efficiency.html): lựa chọn backend ONNX.
- [Reimers & Gurevych — Sentence-BERT, 2019](https://aclanthology.org/D19-1410/): cơ sở sentence embedding.

**Chốt trạng thái tài liệu:** Bản phân tích mới có kết quả thực thi và đề xuất cần duyệt. Không có thay đổi nội dung nào được nhập vào sáu file 00–05 trong lần này.
''')
    report='\n'.join(p)
    (OUT/NAME).write_text(report,encoding='utf-8')
    (PROJECT/'research'/NAME).write_text(report,encoding='utf-8')
    # Export selected human-usable evidence; omit virtualenv, temp, model and logs.
    sandbox=OUT/'sandbox';sandbox.mkdir(exist_ok=True)
    for path in ROOT.iterdir():
        if path.suffix in ['.json','.npy'] or path.suffix=='.py' and path.name!='build_report.py':
            shutil.copy2(path,sandbox/path.name)
    def writecsv(name,rows):
        if not rows:return
        keys=[k for k in rows[0] if not isinstance(rows[0][k],(dict,list))]
        with (sandbox/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(rows)
    writecsv('engine_metrics.csv',engine['summary']);writecsv('guarded_metrics.csv',guard['summary'])
    writecsv('queue_candidate_metrics.csv',queue['summary']);writecsv('pipeline_metrics.csv',pipe)
    writecsv('nlp_metrics.csv',[dict(method=key,**value['test']) for key,value in nlp['variants'].items()])
    (sandbox/'requirements-sandbox.txt').write_text('\n'.join(f'{k}=={v}' for k,v in env['packages'].items())+'\n',encoding='utf-8')
    (sandbox/'verify_queue.py').write_text("import json\nfrom pipeline_and_verify import exact_check,ROOT\nd=exact_check('OR_queue_deadline')\n(ROOT/'verification_queue_results.json').write_text(json.dumps(d,indent=2),encoding='utf-8')\nprint('Matched',d['exhaustive_cases'],'cases')\n",encoding='utf-8')
    (sandbox/'README.md').write_text('''# Sandbox nghiên cứu — chờ duyệt

Đọc báo cáo 07 ở thư mục cha để hiểu mẫu số, giả định và cách chạy lại.

Đây là dữ liệu tự tạo và các script chạy model/solver thật. Chưa phải source ứng dụng Helpdesk.
Các file JSON/CSV hiện có là bằng chứng của lần chạy 17/10/2026. Nên sao lưu chúng trước khi chạy lại.
Model không đi kèm ZIP; fetch_model.py tải revision đã pin và đối chiếu SHA-256 chính thức.
Dataset gồm 50 reference, 40 validation và 60 test. Tập test đã được dùng cho pilot này.
Mọi thay đổi NLP/policy từ việc phân tích lỗi cần được đánh giá trên holdout mới.

existing_document_hashes.json chứa checksum sáu file và README đã có. Script pipeline
sẽ kiểm tra sự tồn tại thư mục research; trong gói độc lập nó chỉ ghi manifest cho các file tham chiếu có sẵn,
không sửa hay tự tạo lại các tài liệu gốc.
''',encoding='utf-8')
    approval=dict(status='PENDING_USER_REVIEW',new_file=NAME,existing_files_modified=False,
        related_files=list(current_hashes),decisions=['D-01 NLP aggregator/gate','D-02 priority semantics','D-03 SLA queue model','D-04 reference skills/duration','D-05 integration/auto rollout'])
    (OUT/'TRANG_THAI_DUYET.json').write_text(json.dumps(approval,ensure_ascii=False,indent=2),encoding='utf-8')
    zip_path=OUT.parent/'Danh_gia_NLP_OR_Tools_Sandbox_20261017_CHO_DUYET.zip'
    with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
        for path in OUT.rglob('*'):
            if path.is_file():z.write(path,path.relative_to(OUT))
    assert current_hashes=={p.name:hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in sorted((PROJECT/'research').glob('*.md')) if not p.name.startswith('07_')}
    print(json.dumps(dict(report=str(OUT/NAME),project_copy=str(PROJECT/'research'/NAME),zip=str(zip_path),report_bytes=len(report.encode('utf-8')),report_lines=len(report.splitlines()),zip_bytes=zip_path.stat().st_size,existing_files_unchanged=True),indent=2))

if __name__=='__main__':build()
