# P2-01 — MiniLM local có revision và bằng chứng chạy thật

**Version:** NLP-P2-01-20261105-v1. **Ngày:** 05/11/2026, Asia/Barnaul.

## Phạm vi và đầu vào đã kiểm tra

Tiếp tục trên source `helpdesk/` sau P0-01; P0-02 và P0-03 đã có artifact và được đối chiếu lại, không làm lại kiểm kê từ đầu. Trước buổi này ứng dụng chỉ có API health/UI khung; chưa có contract, policy, dataset, NLP service, engine, migration hoặc worker. Pilot/lab không được port vào ứng dụng và không thay bằng chứng nghiệm thu.

P2-01 chỉ phụ thuộc P0-02 nên đủ điều kiện triển khai. P2-02 cần thêm P0-04 và P1-03; P2-03 cần P0-05. Chưa tạo AnalysisRequest/AnalysisResult, reference/ranking, rules hoặc information gate trước các phụ thuộc đó. G0/G1 chưa đạt. Không mở dataset/test cuối hoặc chọn ngưỡng bằng mẫu smoke.

## Artifact và cách nạp

- Model: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.
- Revision: `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`; dùng cache thật từ P0-02, không tải lại weights không cần thiết.
- [Model lock](../../backend/app/nlp/model-lock.json) chứa 11 tên file, byte size, SHA-256, upstream LFS hash nếu có, model id/revision/license và nguồn provenance. Khai báo revision được đối chiếu với metadata upstream trong evidence P0-02; lần này hash lại toàn bộ cache trước khi nạp. Hash file nhỏ là hash của bản đã tải tại revision, không gọi là chữ ký upstream.
- Cache mặc định `models/minilm/<revision>/`, xác định từ root ứng dụng, không theo thư mục shell. Model cache vẫn bị loại khỏi Git; lock và [notice](../third-party/minilm-notice.md) lưu trong source.
- [LocalMiniLMEncoder](../../backend/app/nlp/encoder.py) kiểm hash trước deserialize, CPU/PyTorch/safetensors, `local_files_only=True`, `trust_remote_code=False`, vector chuẩn hóa 384 chiều, max sequence thực 128. Đếm tokenizer có special tokens; 128 được encode, 129 bị từ chối bằng `TextTooLongError`. Chưa biến exception thành AnalysisResult/gate; đó là P2-02.
- Chỉ nạp khi tạo instance rõ ràng; một worker sau này giữ một instance để dùng lại. Import API không import torch hoặc Sentence Transformers; không đổi health thành pipeline-ready từ kết quả prototype này.
- Cấu hình thử: 4 CPU threads, batch size tối đa 16. Đây là cấu hình chạy ban đầu, chưa validation hiệu năng vận hành.

License `apache-2.0` được đọc từ model card thực đã hash, không suy từ tên model. Không có huấn luyện/fine-tune, LLM/RAG hoặc API suy luận ngoài máy.

## Tái lập

Chạy từ `helpdesk/` bằng môi trường và lock của P0-02. Không chạy lại `cache-smoke-model.py` để ghi đè evidence P0-02.

```powershell
# Chuẩn bị rõ ràng: tải các file thiếu từ URL revision chính xác.
# Cache đủ thì chỉ kiểm hash; file có sẵn sai hash sẽ báo lỗi để kiểm tra.
./.venv/Scripts/python.exe scripts/cache-nlp-model.py

# Inference hoàn toàn local; lệnh dưới còn cấm Python socket trong tiến trình model.
# Dùng tên thư mục evidence mới cho mỗi lần chạy.
./.venv/Scripts/python.exe scripts/check-nlp-model.py --output evidence/2026-11-05/P2-01-rerun-01

./.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp=.local/pytest-nlp-rerun-01
```

Benchmark tự đặt `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, tắt telemetry trước khi import thư viện; audit hook từ chối `socket.connect`/`socket.getaddrinfo` trong tiến trình model. Không ghi mật khẩu vào evidence. DB audit dùng app account riêng của dự án, READ ONLY/ROLLBACK trước và sau inference. Script từ chối ghi đè thư mục evidence đã có.

Chỉ đo một lần load trong Python process mới, gồm ba phần riêng: verify cache, import thư viện, load model. OS disk cache không bị xóa; “cold” ở đây là fresh-process load, không phải cold disk. Đo encode batch 5 đầu tiên, sau đó 10 lần warm cho single và batch 5. Working set Windows sau inference là bộ nhớ cả tiến trình, không phải peak hay RAM riêng weights. Không có tiến trình test model khác chạy đồng thời trong lần benchmark nghiệm thu.

## Evidence và lỗi đã sửa

Kết quả đo trên CPU máy hiện tại (1 fresh process; warm mỗi chế độ 10 lần):

| Phép đo | Kết quả |
| --- | --- |
| Kiểm SHA-256 toàn cache | 1,074 s; 11 file, 484.798.061 byte |
| Import thư viện | 8,926 s |
| Load model sau import | 1,142 s |
| Khởi tạo tổng (verify + import + load) | 11,142 s |
| Encode batch 5 lần đầu | 59,6 ms |
| Warm single median (min–max) | 21,1 ms (17,9–27,2 ms) |
| Warm batch 5 median (min–max) | 39,3 ms (34,2–46,2 ms) |
| Process working set sau inference | 788.852.736 byte, khoảng 752 MiB; không phải peak |
| Output | `(5, 384)`, float32, finite, norm ≈ 1; tokenizer đếm 11/12/8/16/15 token |
| MySQL trước/sau | 8.4.13:3307, `helpdesk_dev`, `helpdesk_app@127.0.0.1`, datadir đúng dự án; tables `[]`, constraint/index = 0, không đổi |

Runtime thật: Sentence Transformers 5.7.0, Transformers 4.57.6, torch 2.15.0+cpu, NumPy 2.5.4; giữ nguyên dependency lock P0-02. **17 kiểm tra PASS trong 19,21 s** (7 health hiện có + 10 encoder), không warning ở lần nghiệm thu. Test hồi quy bao gồm API không import model, cache thiếu/sai hash bị từ chối, encode tiếng Việt thật và lặp lại ổn định, biên 128/129 token và input không hợp lệ. Không benchmark song song với pytest.

Bằng chứng nghiệm thu ở [P2-01-final/model-check.json](../../evidence/2026-11-05/P2-01-final/model-check.json), [pytest](../../evidence/2026-11-05/P2-01-final/pytest-verified.log), [verification](../../evidence/2026-11-05/P2-01-final/verification.json). JSON chứa input smoke tiếng Việt tự tạo, token count, embeddings thật, norm, timing từng lần, runtime, RAM, hash source và metadata DB trước/sau. Các câu smoke không có nhãn gold và không phải reference; không báo accuracy/coverage/selective error từ chúng.

Không có file trong `sources/` tại lần kiểm tra này (manifest trước/sau rỗng); không coi so hash rỗng là đã audit tài liệu đồng bộ chưa có trên máy. Các đặc tả được đọc từ `research/`; chỉ kế hoạch 10 được cập nhật theo yêu cầu, không sửa baseline 00–05/09.

Hai lần script evidence chưa hoàn tất vẫn được giữ riêng: [lần đầu](../../evidence/2026-11-05/P2-01/model-process.stderr.log) thiếu `psutil` (đã bỏ phụ thuộc, dùng Windows `Get-Process.WorkingSet64`); [lần hai](../../evidence/2026-11-05/P2-01-verified/model-process.stderr.log) stdout child dùng cp1252 (đã đặt UTF-8). Không dùng hai log này để đóng task. Đã đổi API dimension theo phiên bản Sentence Transformers được pin để hết deprecation warning. Kết nối DB lần đầu trong phiên hạn chế thất bại; tái kiểm bằng quyền phù hợp CONNECTED, không coi lỗi kết nối là DB rỗng.

Lần chạy riêng 10 kiểm tra NLP ban đầu PASS. Lần hồi quy toàn bộ trong phiên hạn chế bị treo, đã dừng đúng hai process launcher/interpreter mang marker `pytest-p201-final`; log còn ở `pytest.log`. Chạy lại bằng quyền truy cập local phù hợp, marker `pytest-p201-verified`, dùng [log nghiệm thu](../../evidence/2026-11-05/P2-01-final/pytest-verified.log). Không dùng run bị dừng để báo PASS.

## Bước tiếp theo

Ghi nhận lịch sử P2-01: tại lần làm model, bước tiếp theo là P0-04 → P0-05 → P1-01–03 rồi P2-02–04. Các phụ thuộc đã hoàn tất sau đó trong FOUNDATION-20261105-v1; lần tiếp tục P2 đã xác minh lại, không dùng kết luận thiếu đầu vào cũ. P2-02–04 và G1 hiện có bằng chứng tại [NLP Service](nlp-service.md); validation coverage chỉ 4/40, test cuối vẫn khóa. Max-reference, margin giữa hai category, OTHER fallback, Critical/review blockers và priority do policy giữ nguyên theo 01/03/09.
