# Tài liệu tham khảo và nguồn bằng chứng

Nguồn web dưới đây được mở và kiểm nội dung liên quan ngày **20/11/2026**. Không lấy phiên bản hiện tại của website thay package/model revision trong artifacts. Nội dung là diễn giải, không sao chép dài tài liệu. Hồ sơ [source-reference-check.json](../../evidence/2026-11-20/P10-01/source-reference-check.json) ghi URL, claim hỗ trợ và giới hạn kiểm.

## Nguồn học thuật và tài liệu chính thức

| Mã | Thông tin thư mục / liên kết | Nội dung dùng và giới hạn |
| --- | --- | --- |
| S01 | Nils Reimers, Iryna Gurevych (2019). [Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks](https://aclanthology.org/D19-1410/). EMNLP-IJCNLP, tr.3982–3992. DOI:10.18653/v1/D19-1410 | Abstract và metadata đã kiểm; sentence embeddings/cosine. Chưa đọc toàn bộ PDF trong P10-01; không lấy benchmark bài báo làm kết quả Helpdesk |
| S02 | Sentence Transformers. [paraphrase-multilingual-MiniLM-L12-v2 — model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) | 384 chiều, max_seq_length128, Apache-2.0; revision ứng dụng pin riêng trong protocol, model card web không tự là nghiệm thu tiếng Việt |
| S03 | Sentence Transformers. [Semantic Textual Similarity](https://sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html) | Encode và similarity; max-reference/gate cụ thể là thiết kế dự án |
| S04 | Google. [OR-Tools — CP-SAT Solver](https://developers.google.com/optimization/cp/cp_solver) | Integer model và năm status; không suy tối ưu thực tế từ status |
| S05 | Google. [Assignment with Task Sizes](https://developers.google.com/optimization/assignment/assignment_cp) | Tổng task sizes dưới capacity; model skill/load/risk của dự án còn đặc tả riêng |
| S06 | Oracle. [MySQL8.4 Reference Manual — Locking Reads](https://dev.mysql.com/doc/refman/8.4/en/innodb-locking-reads.html) | FOR UPDATE trong transaction, release khi commit/rollback; không tự chứng minh lock order code đúng |
| S07 | SQLAlchemy. [2.0 Documentation — Working with Engines and Connections](https://docs.sqlalchemy.org/en/20/core/connections.html) | Connection/Engine.begin transaction boundary. Runtime dự án pin SQLAlchemy2.1.8; nguồn2.0 chỉ dùng khái niệm API đã đối chiếu source, không claim toàn bộ phiên bản giống nhau |
| S08 | Oracle. [MySQL8.4 — CREATE TABLE and Generated Columns](https://dev.mysql.com/doc/refman/8.4/en/create-table-generated-columns.html) | Cột generated; biểu thức ownership/UNIQUE cụ thể đối chiếu migration/source dự án |
| S09 | SQLAlchemy/Alembic. [Alembic Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html) | Chuỗi migration/script quản lý thay đổi; không thay kiểm restore/migrate thực của P10-02 |
| S10 | FastAPI. [Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/) | Việc sau response và caveat tính toán nặng; MySQL durable queue là quyết định dự án, không yêu cầu thêm Celery |
| S11 | scikit-learn. [f1_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html) | Công thức TP/FP/FN, macro/micro, zero division; protocol dự án pin cách xử lý null/support riêng |
| S12 | scikit-learn. [GroupShuffleSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupShuffleSplit.html) | Tỷ lệ theo nhóm và khả năng overlap giữa split lặp; project kiểm manifest/assertions độc lập |

ITIL4 (AXELOS,2019) và ISO/IEC20000-1:2018 chỉ là nền tảng dự kiến được research nhắc lại; chưa đọc toàn văn trong lần này, không dùng để đưa ra điều khoản hay tuyên bố tuân thủ. Video/UI platform từng được tham khảo trong research cũng không được trình bày như nguồn khảo sát doanh nghiệp hoặc hình đã kiểm từng màn hình.

## Nguồn thiết kế nội bộ

| Mã | Nguồn | Cách dùng |
| --- | --- | --- |
| R00 | [Mục lục/đối chiếu BM02](../../../research/00_Muc_luc_va_Doi_chieu_BM02.md) | Tên đề tài, sinh viên/giảng viên, phạm vi, RQ và nguyên tắc; BM02 nguyên bản/file06 chưa được xác minh độc lập trong workspace |
| R01 | [Nghiệp vụ/Use Case/UI](../../../research/01_Nghiep_vu_Use_Case_UI_UX.md) | Actor, FR/BR, lifecycle/gate/blocker/reopen; dữ liệu vận hành giả định |
| R02 | [Kiến trúc/dữ liệu/API](../../../research/02_Kien_truc_Du_lieu_API.md) | Transaction, persistence, ownership và command; phân biệt endpoint thiết kế và thực có |
| R03 | [NLP Service](../../../research/03_NLP_Service.md) | Max-reference, skill/rule, preprocessing, gate |
| R04 | [Assignment Engine](../../../research/04_Assignment_Engine_OR_Tools.md) | Biến, constraint, objective/bound, SLA proxy/projection và solver status |
| R05 | [Kiểm thử/thực nghiệm/bàn giao](../../../research/05_Kiem_thu_Thuc_nghiem_Tien_do.md) | Ba tầng, bốn baseline, metrics/simulator, AT/rubric, mapping năm chương |
| R09 | [Kỹ thuật chi tiết PoC](../../../research/09_Thiet_ke_Ky_thuat_Chi_tiet_PoC.md) | Stack, contracts, workload/reopen, triển khai |
| R10 | [File10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md) | Nguồn trạng thái/dependency/quyết định duy nhất; D-01, D-33–39 và gate G5 |
| RD01 | [Báo cáo kiến trúc, mục7–9](../../../outputs/codegraph-review-20261106/BAO_CAO_KIEN_TRUC_VA_TEMPLATE_FOLDER.md) | Đích D-01/ARCH-01; không coi toàn báo cáo là baseline và không coi đích đã hoàn tất |

## Bằng chứng cài đặt và số liệu

| Mã | Nguồn / source-run | Vai trò |
| --- | --- | --- |
| N | [P9-02 manifest](../../evidence/2026-11-19/P9-02/manifest.json), run `P9-02-20261119-evaluation-01` | Synthetic NLP holdout60mẫu/30nhóm; raw/metrics/errors/latency |
| E | [P9-03 manifest](../../evidence/2026-11-20/P9-03/manifest.json), run `P9-03-20261120-evaluation-01` |16development gold+2counterexample; không phải engine holdout mới |
| P | [P9-04 manifest](../../evidence/2026-11-20/P9-04/manifest.json), run `P9-04-20261120-evaluation-01` | Pipeline/SLA synthetic,14simulation,NO_MANUAL_INTERVENTION/zero NLP delay |
| F | [P8-04 seal](../../evidence/2026-11-19/P8-04/verification-final.json), `P8-04-20261119-01/regression02` | Chức năng MySQL/API/UI/worker lịch sử,29AT; subset RQ-05 là10AT/19mapping |
| A | [P9-05 manifest](../../evidence/2026-11-20/P9-05/manifest.json), aggregate `P9-05-20261120-aggregate-02`, figures04 |14cặpCSV/JSON,5hình/RQ/provenance; nguồn trực tiếp cho Chương4 |
| C | [Source survey](../../evidence/2026-11-20/P10-01/source-survey.json), [schema survey](../../evidence/2026-11-20/P10-01/schema-survey.json) | Kiểm mới P10-01: source read-only, metadata/migration trong bộ nhớ; không rerun chức năng hoặc DB |

P9-05 manifest và evidence lịch sử giữ nguyên bytes. Câu đảo P10-02/P10-03 ở cuối mục8 của `p9-results.md` được đính chính có phê duyệt sau seal; [correction record](../../evidence/2026-11-20/P10-01/p9-results-correction.json) giữ old/new SHA256 và backup bytes. Các tài liệu runbook/file10 cũng thay theo phạm vi phê duyệt mới; không diễn giải hash tài liệu hiện tại khác seal lịch sử là đã reseal P9-05.
