# NLP-v2 — experiment cô lập theo D-44

Run `NLP-V2-20261126-01`, phê duyệt trực tiếp ngày26/11/2026. **Hoàn tất nhánh không có ứng viên đạt:**24/24cấu hình v2 đã đánh giá,eligible0,giữ v1 và dừng trước test mới. P10-04 giữ IN_PROGRESS/50–51 vì phần bổ sung; D-43/G5-v1 và bản ứng dụng v1 bảo toàn. Chưa nghiệm thu tích hợp hoặc chất lượng vận hành.

Nguồn chuẩn: research03§8.2–8.8,05§16.2/16.4/16.7,01BR-04/05/10/14,09§5/7,D-00/01/02/44; experiment theo D-01, app không import experiment. Model/revision/preprocessing/template/max-reference/128token/taxonomy/mapping skill-min-level/policy/engine không đổi.

Phạm vi file hữu hạn tại [scope.json](../../evidence/2026-11-26/NLP-V2-20261126-01/scope.json); backup ba tài liệu trước sửa tại `.local/backups/nlp-v2-20261126-01/`. Không move/delete, DB/API/worker/Git/CodeGraph hoặc tích hợp ứng dụng. Candidate v1 không thay bytes/hash. Wrapper start-demo/stop-demo có old/current hash và diff tại [preflight](../../evidence/2026-11-26/NLP-V2-20261126-01/preflight.json); chỉ launcher ngoài đường NLP, không chạy chúng. Frozen inventory không được nhận244/244 khi có hai drift; không sửa manifest cũ.

Protocol máy đọc [protocol-v2.json](../../experiments/nlp-improvement-v2/config/protocol-v2.json) chốt grid/tiêu chí/tie trước validation. Hai bundle chung reference dev≤16/category/80 tổng, khác rule v1 so rule rà soát từ dev. Bundle khóa trước viết evaluation. Validation60/30 và test100/50, tổng160/80; hai paraphrase/nhóm không là sự cố độc lập. Bộ nhãn do codex_assistant_synthetic tạo/gán, chưa có chuyên gia/người giữ test độc lập; khóa hash/reader/audit là thủ tục, không mã hóa hay nhãn mù với tác giả.

Lựa chọn chỉ validation, tối đa24cấu hình; không đạt thì giữ v1 và không mở test. Nếu đạt, freeze đúng một v2 và v1 .75/.12, seal đủ predictions/failure100ID/method trước mở nhãn mới. Metric/oracle/replay tách implementation, count/denominator/support/null và tốt-bằng-kém phải công bố đầy đủ. Mục tiêu hữu hạn không bảo đảm vận hành; NLP-QUAL-01 và các giới hạn P9 giữ OPEN.

Sau nghiệm thu experiment mới trình riêng phương án app/worker, năm chương/Word/PDF/archive/slide/diễn tập. Experiment không tự đóng P10-04/G6 hoặc thay nghiệm thu D-43.

## Kết quả thực chạy

[Phụ lục đầy đủ](../report/appendix-nlp-v2.md) trình grid12điểm/bundle, overall/category/normal-safety, count/denominator/support/null, lỗi và tốt-bằng-kém. [Metrics](../../experiments/nlp-improvement-v2/runs/NLP-V2-20261126-01/metrics.json), [grid](../../experiments/nlp-improvement-v2/runs/NLP-V2-20261126-01/grid.csv), [selection](../../experiments/nlp-improvement-v2/runs/NLP-V2-20261126-01/selection.json), [replay](../../experiments/nlp-improvement-v2/runs/NLP-V2-20261126-01/replay.json).

|Checkpoint|Bằng chứng thực chạy|
|---|---|
|Dev bundles|80reference/16category,50nguyên+30dev;8pattern additions cópositive/negative IDs; bundle khóa trước authoring|
|Dữ liệu|160/80 đúng quota; thay26draft family do trùng/rủi ro trước prediction; giữ lossless old/new/screen/lýdo trongcommands ledger|
|Encoding|Một draft PowerShell mấtUnicode; sửaUTF8trực tiếp, thêmguard trước freeze; rawdraftlỗi giữ; không đổi bundle/tiêu chí|
|Leakage|PASS,0exact,719pairreview/80familyreview,6longinput fullreview; old input only, single-author và giới hạn semantic công bố|
|Tests cuối|31focusedPASS;59regressionPASS/48,28s; giữ lỗiNUL,parenttmp,fixturePROJECT,finalizerimport/log/XML trước freeze|
|Freeze|165code/config/environment files,lock_id5dea84ee01866053ea880225710b63961eadf12e30e41f02afa388cbc35746fb trướcvalidation; source/config/data không sửa saufreeze|
|Validation|Một run,v1fixed+24v2,1500records/60sample/30group,0inferencefailure; không nội dung test cho lựa chọn|
|Kết quả|V1auto2/60,routed6/60,skill6/56; cùng.75/.12 v2auto4/60,routed10/60,skill10/56 nhưng chỉ2nhóm/hai category; không đủ tiêu chí|
|Rủi ro|.45/.03auto30/60 có4composite errors và1/20goldreview lọtauto; .55/.07 còn1composite error; không nhận coverage tăng là thành công|
|Oracle/replay|PASS25config/250slices,3750comparisonrows/912diagnostics; independent implementation, chưa reviewer con người độc lập|
|Test mới|Không chạy,không testselected-lock/predictionseal/label-open receipt; nhãn từng tạo/kiểm trước khóa nên không gọiblindhuman test|

Commands chứa lossless draft authoring được chặn khỏivalidation/inference/replay; ledgerPID/testXML riêng không chứa nhãn. Nhánh khôngeligible hoàn tất đúngprotocol và khôngmởrộngsearch. Hai bundle cócùngmetric nghiệmthu trênmọiđiểm, chưa bằngchứngrulethêmhữuíchởvalidationnày. Min-level/priority/policy/engine/app/candidatev1 giữ.

Seal mới [manifest](../../evidence/2026-11-26/NLP-V2-20261126-01/manifest.json)/[seal](../../evidence/2026-11-26/NLP-V2-20261126-01/seal.json) yêu cầu47721protected files/candidate13/model11/frozen/archive/backup nguyên vàownedwriters0. Haiwrapper old/currenthash/diff giữ; không sửa244inventoryhash để làmPASS. Chỉ ba tài liệu hiện có sửa; sourceproduction/config/lock/migration/history nguyên.

Khôi phục đúngbackupbytes ba tài liệu ở`.local/backups/nlp-v2-20261126-01`, chỉrestore khi currenthash còn là bản lượt này ghi, tránh đè edit mới. Khônggitreset/clean,xóa lỗi/artifact lịch sử. Nếu hủy, thêm đính chính mục11/13 thay xóaD-44. Bàn giao kếtquảâm đểngườidùngnghiệmthu; chưa cóv2đủtiêuchí đểđềnghịtíchhợp. App/worker/nămchương/WordPDF/archive/slide/diễntập phải trình riêng.

Lần seal đầu đã kiểm đủ 47.721 hash và tạo `protected-after.json`, sau đó dừng ở guard chỉ so số PID: `[19304, 21076]`. Đối chiếu định danh cho thấy PID19304 nay là `svchost.exe` tạo08:46:51UTC, sau writer cũ kết thúc08:09:09UTC; PID21076 không còn tồn tại. Cả21 process lệnh đều đã thoát, không dừng process lạ. Giữ nguyên lỗi, snapshot và source đã freeze; finalizer evidence độc lập, ghi đầy đủ trong `commands.jsonl`, tiếp tục từ snapshot đã PASS và kiểm PID cùng thời điểm tạo. Không nhận `seal.py` lần đầu là PASS, không sửa hash/guard/source để vượt kiểm tra. Manifest cuối pin cả lỗi và bằng chứng định danh trong `writers.json`.

Finalizer evidence còn có hai lượt dừng do giả định sai về nhãn dòng G5 và vị trí D-44 trong bảng; bộ kiểm đã sửa để so nguyên dòng G5 với backup và tìm đúng dòng quyết định D-44. Một dry-run dừng vì giả định không có sự kiện socket: audit thực tế giữ5 lần `socket.bind` bị chặn (3leakage,1focused,1validation), không có `connect`/`getaddrinfo`. Guard đã từ chối cả5, không tắt hoặc sửa guard. Audit không lưu stack/arguments nên chưa xác định caller; không quy chúng thành kết nối thành công. Các lỗi/dry-run/nguồn finalizer được giữ trong ledger; kiểm pre-seal cuối PASS, không thay predictions/metric/lựa chọn. Snapshot47721 được kiểm08:49:08UTC và giữ nguyên; code/data/bundle/environment được kiểm lại khi finalize.
