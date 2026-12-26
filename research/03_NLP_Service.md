# Thiết kế NLP Service

**Bộ tài liệu:** IT Helpdesk — Nghiệp vụ và thiết kế kỹ thuật  
**Đề tài:** Nghiên cứu và xây dựng hệ thống điều phối yêu cầu hỗ trợ CNTT nội bộ: Phân công xử lý theo năng lực và công việc  
**Sinh viên:** Nguyễn Quang Minh — A44189  
**Giảng viên hướng dẫn:** Nguyễn Trung Thực  
**Phiên bản:** 1.0 — DOCSET-20261014-v1  
**Ngày, giờ tạo nội dung file:** 14/10/2026, 21:14:12 (UTC+07:00; Asia/Barnaul)  
**Timestamp ISO 8601:** `2026-10-14T21:14:12+07:00`  
**Trạng thái:** Thiết kế để triển khai, chưa phải kết quả đã cài đặt/thực nghiệm.  
**Căn cứ:** BM02 bản cập nhật 14/10/2026, version 1; kế hoạch đã chuẩn bị và các điều chỉnh mới nhất.

[Mục lục và nguồn nghiên cứu](00_Muc_luc_va_Doi_chieu_BM02.md) · [BM02 nguyên văn đối chiếu](06_BM02_Nguyen_van_Doi_chieu.md)

## 8. Thiết kế NLP Service

### 8.1. Phương án v1 và giới hạn

Chọn thử `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. Model card mô tả embedding 384 chiều, cấu hình 128 token và Apache 2.0 [T05]; tài liệu multilingual có tiếng Việt [T06]. Đó là cơ sở chọn ứng viên, chưa phải bằng chứng chất lượng trên dataset ticket. Không dùng model như một IT classifier đã có sẵn. Ghi rõ pipeline là **embedding-based category classification kết hợp rule/taxonomy để suy ra skill và urgency**.

Giới hạn nghiên cứu lựa chọn model trong 1–2 ngày làm việc. Nếu model chạy nhưng phân loại kém, trước tiên sửa taxonomy/reference trên dev, kiểm tra lỗi và tăng review. Chỉ thử một ứng viên thay thế nếu có lý do và thời gian; không mở thành cuộc so sánh nhiều model lớn.

### 8.2. Input và preprocessing

`AnalysisRequest`: ticket_id, input_revision, title, description, impact, urgency_reported, locale, taxonomy_version, reference_version, rule_version, model_revision.

1. Chuẩn hóa Unicode và khoảng trắng; giữ tiếng Việt có dấu, mã lỗi, tên ứng dụng, địa chỉ thiết bị cần thiết và các thuật ngữ CNTT.
2. Không xóa toàn bộ stopword/negation: “không đăng nhập được” khác “đăng nhập được”. Không loại dấu tiếng Việt theo mặc định.
3. Kiểm tra title/description rỗng hoặc quá chung, nhiều vấn đề, nội dung ngoài phạm vi.
4. Kiểm tra token thực bằng tokenizer của revision được pin. Không lấy số ký tự hoặc số từ thay cho token.
5. Nếu vượt max sequence: v1 đặt `TEXT_TOO_LONG` để review và lưu flag truncation nếu encode bản rút gọn phục vụ gợi ý. Gợi ý đó không được tự giao. Chunking/aggregation chỉ thêm sau khi đánh giá riêng.
6. Ghép title và description theo template cố định; lưu template version. Không lấy comment nội bộ hoặc solution tương lai làm input.

V1 suy luận local sau khi tải model. Ticket không phải gửi sang API LLM bên ngoài. Chuẩn bị cache model cho demo; lưu model id, revision commit thực và license notice. Không ghi một revision giả trong tài liệu; điền revision sau PoC.

### 8.3. Category matching

Mỗi category có tập câu tham chiếu cùng rubric, lấy từ dev/reference split. Khởi đầu khoảng 10 câu cho mỗi category chuyên môn, số lượng tương đương để giảm thiên lệch mật độ. Bao gồm các cách diễn đạt khác nhau và các cặp dễ nhầm.

Với embedding chuẩn hóa `e(t)` của ticket và `e(r)` của câu tham chiếu:

\[
q_c(t)=\max_{r\in R_c} e(t)^T e(r)
\]

\[
c_1=\arg\max_c q_c(t),\quad s_1=q_{c_1}(t),\quad
m=s_1-s_2
\]

Trong đó `s2` là score của **category đứng thứ hai**, không phải câu tham chiếu thứ hai cùng category. Max-reference là phương án đơn giản đề xuất; mean-top-k hoặc centroid là ablation sau lõi. Cache reference embeddings bằng key model revision + reference version + preprocessing version.

Nếu chỉ có một category chuyên môn đang active, margin hai category không xác định: phải sửa taxonomy hoặc dùng review, không gán margin giả bằng 1.0.

Lưu top categories, top supporting references, raw similarity score và margin. Cosine có thể âm; không ép raw score thành [0,1] rồi gọi xác suất. `OTHER` ở v1 là route fallback khi score/margin hoặc scope check không đạt; dataset vẫn có nhãn OTHER để đánh giá. Không giả định mô hình có thể phát hiện mọi OOD.

### 8.4. Skill extraction và urgency suggestion

Skill extraction v1 gồm hai nguồn rõ ràng:

- Requirement mặc định theo category/task policy, với bộ kỹ năng tối thiểu phù hợp công việc.
- Rule từ điển có evidence trong mô tả, ví dụ VPN hoặc DNS; rule được version hóa, xét phủ định và ngữ cảnh để tránh thêm skill vô lý.

Không có evidence task cụ thể thì dùng skill cơ bản của category; nếu bộ skill quá rộng/mâu thuẫn, mở review. Không được gán mọi skill của category cho mọi ticket. Output chỉ chứa skill_id hợp lệ; min_level và mandatory lấy từ policy, không dựa trên score embedding để tùy ý nâng mức.

Urgency suggestion dùng rule dễ kiểm tra: đang bị chặn, không có workaround, ảnh hưởng nghiêm trọng được khai báo. Mỗi suggestion có evidence và `source=RULE`; thiếu bằng chứng thì null. NLP không suy ra impact từ nghề nghiệp “phòng kế toán” hoặc “giám đốc” theo mặc định.

### 8.5. Gate và chọn ngưỡng

**Bổ sung D-50 — 02/12/2026:** Với policy intake đã kích hoạt, nguồn `STRUCTURED_INTAKE` có thể đáp ứng gate thông tin bằng proof revision-bound được xác minh độc lập với raw cosine; tiếp tục mọi blocker Critical/P1/độ dài/lỗi NLP/urgency conflict và gate nguồn lực/SLA. Raw NLP v1 vẫn chạy và được lưu nguyên, không nâng score hoặc tạo marker `MANUAL_VALIDATED`. Công thức v1 dưới đây tiếp tục áp dụng nguyên cho policy/ticket v1. Hash v1 không phụ thuộc version intake; chỉ policy hash intake chính xác mới thêm identity candidate. Nghiệm thu trước trên bản sao; chưa kết luận tăng chất lượng NLP hoặc cho phép chuyển main chỉ từ fixture PASS.

```text
manual_validated_for_current_revision = xác thực bởi Supervisor có audit
nlp_pass = score >= tau_score AND margin >= tau_margin
           AND không thiếu dữ liệu AND không có flag chặn
information_pass = manual_validated_for_current_revision OR nlp_pass
auto_ready = information_pass AND dữ liệu policy hợp lệ
             AND priority != P1 AND không có Critical chưa giải quyết
             AND không có review blocker
```

Ngưỡng demo ban đầu có thể thử `tau_score` trong {0.45, 0.55, 0.65, 0.75} và `tau_margin` trong {0.03, 0.07, 0.12}; **không coi các giá trị này đã được chứng minh phù hợp**. Chọn trên validation bằng coverage và lỗi trong phần được gate chấp nhận, đồng thời kiểm tra các lỗi nghiêm trọng/nhầm category. Nếu validation quá nhỏ, báo số lượng mẫu và không diễn giải tỷ lệ như bảo đảm vận hành.

Các flag blocker gồm: thiếu impact/urgency, category OTHER, unknown skill, mô tả quá dài, mơ hồ/nhiều vấn đề, Critical chưa xử lý, urgency conflict. Score cao không được bỏ qua blocker. Gate thông tin và gate nguồn lực/SLA thuộc hai bước khác nhau; “đạt NLP gate” chưa đồng nghĩa “đã giao thành công”.

### 8.6. Contract JSON đầu ra

Ví dụ **minh họa**, score và ID không phải kết quả đo thật:

```json
{
  "ticket_id": 101,
  "input_revision": 1,
  "category": {"id": 3, "code": "NETWORK"},
  "category_ranking": [
    {"code": "NETWORK", "score": 0.78},
    {"code": "ACCOUNT_ACCESS", "score": 0.64}
  ],
  "classification_score": 0.78,
  "score_type": "cosine_max_reference",
  "margin": 0.14,
  "required_skills": [
    {"skill_id": 11, "code": "LAN_TCPIP", "min_level": 3,
     "mandatory": true, "importance": 1.0,
     "source": "CATEGORY_POLICY", "evidence": null}
  ],
  "urgency_suggestion": {"value": "HIGH", "source": "RULE",
                         "evidence": "công việc đang bị chặn"},
  "flags": [],
  "review_required": false,
  "review_reasons": [],
  "model_id": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
  "model_revision": "<revision thực được pin sau PoC>",
  "reference_version": "ref-v1",
  "rule_version": "nlp-rule-v1",
  "taxonomy_version": "taxonomy-v1",
  "analyzed_at": "2026-10-14T14:00:00Z"
}
```

`priority`, `estimated_minutes`, `due_at`, `information_source` và `policy_version` nằm trong kết quả chuẩn hóa của Policy Service sau NLP. Nếu endpoint tổng hợp trả chúng cùng một response thì dùng nhóm `policy_result`, không mô tả tất cả là dự đoán của model. Tránh trường `confidence` không định nghĩa; nếu giữ để tương thích phải ghi chính xác `score_type` và không gọi là probability.

### 8.7. Interface và pseudocode

```python
class NLPService:
    def analyze(self, request: AnalysisRequest) -> AnalysisResult:
        ...

def analyze(request):
    text, flags = preprocess_and_validate(request)
    embedding = encoder.encode(text, normalize_embeddings=True)
    ranking = rank_categories(embedding, cached_references)
    requirements = infer_catalog_requirements(ranking, text, taxonomy, rules)
    urgency = suggest_urgency_with_evidence(text, rules)
    gate = evaluate_information_gate(ranking, requirements, flags, request)
    return build_analysis_result(request, ranking, requirements, urgency, gate)
```

Phần inference không tự ghi assignment. API/service validation từ chối skill không có trong taxonomy và metadata version thiếu. Output analysis là immutable record; correction của Supervisor là effective data riêng.

### 8.8. Dữ liệu, metric và nghiệm thu NLP

Ban đầu khoảng 200 ticket: dev/reference khoảng 100, validation khoảng 40, test khoảng 60, có thể điều chỉnh khi quá tải. Tách theo `incident_group_id`; câu paraphrase cùng sự cố ở một split. Dev dùng xây reference/rule, validation dùng chọn ngưỡng, test chỉ chạy khi đã khóa cấu hình. Không gọi dev là tập training của model nếu không huấn luyện.

Nhãn gồm category, bộ mandatory skills/min_level, impact, urgency, Critical/review reason và nguồn gốc. Với nội dung không đủ xác định, nhãn cần review; không ép một category chắc chắn. Rà soát một phần bởi người hiểu CNTT nếu có điều kiện; ghi ai gán nhãn, rubric và bất đồng.

Nghiệm thu chức năng NLP: model tải thật trên máy demo; phân tích nhiều câu tiếng Việt; output hợp lệ; skill catalog đúng; priority qua policy; gate chặn các tình huống thiếu tin cậy; revision/model/reference/rule được ghi. Không dùng JSON hardcode thay inference để nhận điểm lõi.

## Ghi nhận xuất bản tài liệu

- Phiên bản nội dung: `DOCSET-20261014-v1`.
- Ngày/giờ tạo file được ghi ở đầu tài liệu theo UTC+07:00.
- Chưa có số đo thực nghiệm hoặc bằng chứng phần mềm đã chạy trong lần nghiên cứu tài liệu này.

[T01]: https://developers.google.com/optimization/cp/cp_solver "Google OR-Tools — CP-SAT Solver"
[T02]: https://developers.google.com/optimization/assignment/assignment_cp "Google OR-Tools — Assignment with Task Sizes"
[T03]: https://developers.google.com/optimization/cp/cp_tasks "Google OR-Tools — Setting solver limits"
[T04]: https://aclanthology.org/D19-1410/ "Reimers & Gurevych, Sentence-BERT, EMNLP-IJCNLP 2019"
[T05]: https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 "Sentence Transformers — MiniLM multilingual model card"
[T06]: https://www.sbert.net/docs/sentence_transformer/pretrained_models.html "Sentence Transformers — Pretrained Models"
[T07]: https://sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html "Sentence Transformers — Semantic Textual Similarity"
[T08]: https://fastapi.tiangolo.com/advanced/events/ "FastAPI — Lifespan Events"
[T09]: https://fastapi.tiangolo.com/tutorial/background-tasks/ "FastAPI — Background Tasks"
[T10]: https://docs.sqlalchemy.org/en/20/orm/session_basics.html "SQLAlchemy 2.0 — Session Basics"
[T11]: https://docs.sqlalchemy.org/en/20/orm/session_transaction.html "SQLAlchemy 2.0 — Transactions and Connection Management"
[T12]: https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html "MySQL 8.4 — Locking Reads"
[T13]: https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-isolation-levels.html "MySQL 8.4 — Transaction Isolation Levels"
[T14]: https://dev.mysql.com/doc/refman/8.4/en/create-table-generated-columns.html "MySQL 8.4 — CREATE TABLE and Generated Columns"
[T15]: https://dev.mysql.com/doc/refman/8.4/en/create-index.html "MySQL 8.4 — CREATE INDEX"
[T16]: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/ "FastAPI — OAuth2, password hashing and JWT"
[T17]: https://alembic.sqlalchemy.org/en/latest/tutorial.html "Alembic — Tutorial"
[T18]: https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html "scikit-learn — GroupShuffleSplit"
[T19]: https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html "scikit-learn — f1_score"
[T20]: https://ant.design/components/table/ "Ant Design — Table"
[T21]: https://ant.design/components/form/ "Ant Design — Form"
[T22]: https://www.manageengine.com/products/service-desk/itsm/itsm-software.html "ManageEngine — ITSM platform"
[T23]: https://www.manageengine.com/products/service-desk/self-service/it-knowledge-base-software.html "ManageEngine — IT knowledge base software"
[T24]: https://help.servicedeskplus.com/requests/submit-for-approval.html "ManageEngine — Submit for Approval"
