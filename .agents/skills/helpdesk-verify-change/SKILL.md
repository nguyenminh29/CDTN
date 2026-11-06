---
name: helpdesk-verify-change
description: "Chọn và thực hiện kiểm chứng cho thay đổi đã được phép trong IT Helpdesk: tài liệu, contract, NLP, engine, API/MySQL hoặc frontend. Dùng khi chuẩn bị test, review diff hoặc bàn giao; không tự khởi động DB, mở holdout cuối, chạy thực nghiệm P9 hay sửa baseline để làm test PASS."
---

# Kiểm chứng thay đổi IT Helpdesk

Chứng minh hành vi trong phạm vi được giao và bảo toàn artifact lịch sử. Phân biệt kiểm tra mới chạy với bằng chứng có sẵn.

## Đọc tác động trước khi chạy

Đọc [AGENTS](../../../AGENTS.md), trạng thái/task/gate/decision hiện tại trong [file 10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md), đặc tả liên quan và [runbook](../../../helpdesk/docs/runbook.md) theo checklist đầu phiên. Kiểm diff và untracked; nếu chưa có HEAD thì git diff rỗng không chứng minh file chưa đổi. Dùng baseline/hash đã đọc hoặc bản trước được phép tạo để đối chiếu.

Tìm source/test thực có bằng rg --files; [bản đồ](../../../.codex/README.md) chỉ giúp định vị. Đọc fixture, import và đường ghi của runner trước khi chọn lệnh. Kiểm lại các vị trí sau mỗi lát cắt ARCH-01.

| Phạm vi | Kiểm chứng phù hợp | Tác dụng cần xác định trước |
| --- | --- | --- |
| Rule/skill/tài liệu | Diff, link, task/decision, đường dẫn, cú pháp YAML/TOML/rules nếu có | Không cần chạy API, DB, model hoặc build ứng dụng |
| DTO/config nền | helpdesk/tests/test_foundation_contracts.py | Không chạy prepare/codegen để sửa artifact chỉ vì test lệch |
| NLP | test_nlp_encoder.py, test_nlp_service.py và candidate runtime/config hashes | Có test nạp model offline và tạo cache; thresholds dev trong test không thay kiểm guard candidate production |
| Engine | test_assignment.py; validator và oracle độc lập | CP-SAT thật, hard constraints/status/baseline; không đổi objective/deadline để né counterexample |
| API/auth/command/persistence | test_health.py và phần liên quan test_p4_mysql.py | Fixture P4 tạo/migrate/seed rồi xóa schema MySQL riêng; health có probe kết nối |
| Frontend | Build hiện có, kiểm hành vi UI khi thay tương tác | Build ghi frontend/dist/cache; dùng Node portable và runner giữ realpath/junction |
| Worker/pipeline/lifecycle | Source/test đã được tạo trong task được giao | Không suy đã tồn tại từ worker_jobs, proposal hoặc health; G3+ cần nghiệm thu chuỗi thật |

## Bảo vệ phần dễ bị ghi nhầm

- Đọc [candidate](../../../helpdesk/configs/nlp-candidate-v1.json), đối chiếu SHA256 với file tính từ helpdesk/; không import NLPService để chỉ kiểm hash. Giữ hash/threshold và guard nếu chưa được duyệt version/revalidation.
- Holdout helpdesk/datasets/foundation-v1/test/ chỉ kiểm bytes/hash khi protocol cho phép; không parse input/nhãn, predict, tune hoặc đưa vào fixture/reference trước P9/protocol được duyệt.
- Không chạy nguyên trạng verify-nlp-stage.py, verify-assignment-stage.py, verify-p4-stage.py hoặc script finalize-*/update-p4-plan.py như kiểm tra vô hại: chúng có đường ghi evidence/nghiên cứu; một số redaction còn sửa log cũ. Đọc đích ghi và quyền trước. Rerun dùng artifact/run-id mới đã được phép; không ghi đè snapshot cũ.
- Không sửa schema_v1.py, p4_001.py, p4_002.py, lock dependency hoặc seed lại DB chính để làm check PASS. Test locking/transaction/unique/capacity cần MySQL thật trên schema test riêng, không thay bằng SQLite.

## Thực thi trong quyền đã có

Với build/test được phép, chạy từ helpdesk/ của workspace trên D:, trong cùng phiên PowerShell/lệnh trước runtime:

    . ./scripts/use-project-storage.ps1 | Out-Null

Dùng ./.venv/Scripts/python.exe -m pytest cùng đường test đã chọn; pytest.ini hiện đặt pythonpath=backend, testpaths=tests. Chạy focused tests rồi regression đủ phạm vi. Tránh pytest không chỉ định test nếu chỉ được giao kiểm tra không dùng DB: nó sẽ thu cả test P4. Basetemp/log/artifact mới phải ở vùng D: đã cho phép và tên lần chạy riêng. Pytest có thể dọn basetemp, không tái sử dụng thư mục có dữ liệu cần giữ.

Frontend build dùng Node/npm portable theo runbook/package hiện hành, qua npm --prefix frontend run build. Không tự dùng Node toàn máy hoặc nâng lock. Nếu đổi module/test path, kiểm APP_ROOT, imports, discovery và wrapper CLI trước khi dùng đường đích mới.

Quyền sửa source không mặc định là quyền reset/start DB, migrate/seed, chạy worker, tải model hoặc ghi evidence cũ. Khi task đã cho phép rõ kiểm thử và tác dụng ghi tương ứng thì chạy, không xin lại; nếu thiếu quyền, hoàn tất phần độc lập đã được phép và nêu chính xác bước cần duyệt.

## Báo kết quả

Ghi lệnh/phạm vi thực chạy, PASS/FAIL, số test thực tế nếu có, version/artifact, tác dụng ghi và phần chưa kiểm. Đối chiếu hash/phần bảo vệ trước/sau nếu thuộc phạm vi. Không nhận 217 PASS lịch sử là kết quả mới, không đóng NLP-QUAL-01/ENGINE-QUAL-01 hoặc G3+ từ unit test. Chỉ cập nhật file 10 nếu được phép và đủ tiêu chí task; nếu chưa, bàn giao nội dung nhật ký trong trao đổi.
