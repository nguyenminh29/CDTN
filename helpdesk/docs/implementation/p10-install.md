# P10-02 — Cài mới, restore và bộ demo 10 ticket

**Run:** P10-02-20261120-01. **Quyết định phạm vi:** D-40, 20/11/2026. **Trạng thái:** DONE — **49/51** sau kiểm chứng D-40/D-41; G6 vẫn riêng. [File10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md) là nguồn trạng thái duy nhất.

**Cách đọc:** Mục 2–7 ghi lịch sử checkpoint01 chưa nghiệm thu lúc 08:39 UTC. Kết quả tiếp nối, phiên bản harness đã kiểm và hướng dẫn hiện hành ở mục 9; checkpoint, lỗi và frozen artifacts cũ được giữ nguyên.


## 1. Căn cứ và phạm vi

Người dùng duyệt [p10-report§8](p10-report.md#8-phạm-vi-p10-02-đề-nghị-để-duyệt--chưa-thực-hiện), bổ sung dữ liệu demo10, prepare-demo.py/demo-tickets.json/test_demo.py dưới evidence P10-02 và cập nhật [demo.md](../demo.md). Dependency P8-04 DONE có [verification](../../evidence/2026-11-19/P8-04/verification-final.json); P10-01/G5 đã nghiệm thu theo D-38/D-39. Đã đọc AGENTS workspace/mirror, research/BM02/dependency/source và báo cáo kiến trúc§7–9. Hiện trạng còn compatibility; đích D-01 và ARCH-01 không được triển khai thêm trong task này.

Được tạo bản cài/runtime/cache/log/private/backup trên D; chạy schema thử chính xác thuộc run, main chỉ đọc; cài lock offline, model pin, migrate/seed/reseed, backup logic/restore, API/UI/worker/model smoke và independent SQL. Không sửa production/source/config/lock/migration/frozen, baseline/threshold/candidate; không mở holdout hay thay số liệu nghiên cứu. G6, P10-03/04, Git commit/push và CodeGraph riêng.

## 2. Integrity và môi trường đầu phiên

[Baseline](../../evidence/2026-11-20/P10-02/baseline.json): P10-01 artifacts412/documents31/runtime167, prior protected5072, frozen244/candidate13 khớp. Kiểm đọc riêng xác minh model11file và71version package môi trường cũ; không gọi đó là cài backend mới. Inventory bảo vệ mới5682file; backup bytes trước sửa demo.md/runbook/file10 trong `.local/backups/p10-02-20261120-01/`.

Bản cài mới `.local/p10-02-20261120-01/installation/helpdesk`; temp/cache/log/private đều dưới runtime D. [Manifest bản sao](../../evidence/2026-11-20/P10-02/installation-source-manifest.json) ghi261file source/config/script/test,11model file pin revision `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`, archive Node24.22.2/MySQL8.4.13 và497file cache npm. Không sao chép venv/node_modules; không sao chép hoặc parse holdout. Venv mới đã tạo bằng base CPython3.12.14 hiện có; chưa đủ71package lock.

## 3. Artifact thiếu — đang chờ duyệt tải

Cache pip/uv dự án và mirror trống, không tìm thấy bộ wheel offline. Wheel pip25.0.1 đi kèm base Python không khớp SHA256 của wheel công bố trong metadata nên chưa dùng làm artifact lock đã xác minh. Không tái đóng gói site-packages và không lấy venv cũ làm bằng chứng cài sạch.

[Danh sách71wheel](../../evidence/2026-11-20/P10-02/artifact-download-proposal.md) và [JSON tên/URL/SHA256/bytes](../../evidence/2026-11-20/P10-02/artifact-download-proposal.json) được lập từ metadata PyPI chính thức và index Torch CPU. 136615515bytes đã biết, chưa gồm Torch CPU do index không có kích thước. Chỉ đọc metadata, **chưa tải wheel**; yêu cầu duyệt đã gửi. Không thay version hoặc dùng sdist/build dependency.

Sau phê duyệt cụ thể mới ghi receipt download-authorization.json pin SHA256 proposal; [downloader](../../evidence/2026-11-20/P10-02/download-artifacts.py) kiểm từng hash, tạo wheelhouse và requirements có hash. Cài backend bằng `--no-index --only-binary=:all: --require-hashes --no-deps`; đối chiếu71version và `pip check`. Không có phê duyệt hoặc hash lệch thì dừng bước phụ thuộc.

## 4. Kiểm tra đã thực chạy

| Kiểm | Kết quả mới | Bằng chứng/giới hạn |
| --- | --- | --- |
| Preflight/integrity/backup3file | PASS | baseline.json; không DB/API/worker/model |
| Bản sao source/model/tool/cache | PASS | installation-source-manifest.json; model11hash đúng; chưa inference |
| Venv mới | PASS tạo venv | install-bootstrap-01.json; chưa cài backend lock |
| npm ci offline Node24.22.2/npm11.19.1 | PASS,91package, exit0 | install-frontend-03.json và byte stdout/stderr; không đổi lock |
| Frontend build trên node_modules mới | PASS, exit0 | install-build-01.json và logs; chưa UI/API smoke |
| Cold backup main mới | PASS,250file | cold-backup-main-01.json; giữ toàn bộ handles chỉ đọc/no-sharing đồng thời, hash bản sao; không start/stop server |
| Demo static attempt01 | 5PASS/2SKIP | demo-static-01.xml; trước bổ sung guard/test |
| Demo static attempt02 hiện hành | 6PASS/4SKIP | demo-static-02.xml;4ca MySQL chưa chạy, không nhận nghiệm thu demo |

Cold backup mới được kiểm ownership/port rảnh tại thời điểm chạy, bảo toàn process MySQL không thuộc run; không sử dụng cold backup lịch sử làm chứng cứ hiện tại. Backup là private local, không đưa nội dung DB/credential vào source/report. Đường chính chỉ được mở READ, không khởi động DB hoặc migrate/seed trong phiên đến checkpoint này.

## 5. Bộ demo và tính chạy lại

[demo-tickets.json](../../evidence/2026-11-20/P10-02/demo-tickets.json) giữ nguyên10title/description từ `scripts/data/prepare-showcase.py:SAMPLES`, có SHA256 script/manifest showcase hiện có, field impact/urgency, category/skill được Supervisor xác minh và trạng thái ban đầu. Đây là synthetic showcase, không phải holdout hay evidence đánh giá NLP/engine. Bảy ticket có xác minh thủ công;9ticket qua model offline, ticket10 giữ chờ phân tích theo thiết kế trình diễn. Các bước đó **chưa được chạy trên bản cài P10-02**.

[prepare-demo.py](../../evidence/2026-11-20/P10-02/prepare-demo.py) sử dụng API/service public hiện hành, worker nguyên bản và audit của ứng dụng; không INSERT/UPDATE trạng thái nghiệp vụ trực tiếp. Resource giờ trực/capacity giả lập được cập nhật bằng API Manager có reason. Credential đọc từ private local, không nhúng source/result/log; worker giữ exact Popen handle, PID/creation/executable và dừng bằng stop file thuộc config riêng.

Chạy lại bản đã prepared chỉ xác minh bằng READ ONLY và so fingerprint toàn bộ row/DDL trước/sau, không tạo lại10ticket, không đặt lại status/nội dung/trao đổi đã được người chấm sửa. Có lock ngăn hai harness cùng chuẩn bị. Bản chuẩn bị dở sẽ fail closed, giữ journal/receipt để xem xét; không tự xóa/reset. Khởi tạo lại có kiểm soát nghĩa là tạo schema thử **mới** thuộc run sau khi kiểm ownership, không tái seed/xóa schema demo hiện có. Chưa có bằng chứng MySQL để nhận các bảo đảm này PASS.

[test_demo.py](../../evidence/2026-11-20/P10-02/test_demo.py) gồm provenance/invalid dataset/private path, real MySQL rerun giữ row/DDL, scope quyền/audit, thêm trao đổi bằng API rồi chạy lại vẫn giữ, và setup dở giải phóng lock. Bốn ca runtime bắt buộc hiện SKIP vì thiếu runtime backend sạch; phải chạy lại không SKIP trước DONE.

## 6. Phần nghiệm thu còn phải thực hiện

Sau khi có wheel được duyệt và xác minh: kiểm71package/pip check/model offline; chứng minh current server/port/datadir ownership và cleanup/finally trước start; tạo đúng hai schema cài/restore thuộc regex đã duyệt, migration đến p4_002/metadata tương đương và seed hai lượt không tăng row/hash. DB chính READ ONLY; không dùng script migrate-and-seed.py nguyên trạng.

Chạy demo10 và normal create→NLP→AUTO COMMITTED→accept/start/resolve/close qua API/UI/worker thật. Không dùng manual correction để nhận normal AUTO PASS. Dừng worker trước snapshot bộ trạng thái trình diễn, giữ ticket10 PENDING_ANALYSIS; nếu bật live worker thì trạng thái này được phép tiến triển. Ticket smoke phải được ghi mapping riêng và giữ lịch sử, không xóa thao tác để làm đủ mẫu.

Backup logic schema thử vào private backup, restore schema thử mới, so row/count/canonical hash và DDL/FK/index/generated/unique owner/dedupe/audit bằng SQL độc lập. Smoke API/UI/worker/model trên cả bản sạch và sau restore; kiểm quyền và test_demo đủ runtime, cleanup setup lỗi, PID/creation/executable/port/datadir, SQL main trước/sau. Ghi raw exit/log/failure, đóng writers, kiểm protected/frozen/candidate/model/old evidence và seal nghiệm thu riêng. Checkpoint hiện tại không thay các tiêu chí này.

## 7. Lỗi, khôi phục và giới hạn

Giữ install-offline-attempt-01.ps1 và log frontend01: Tee-Object LiteralPath không kết hợp Append trên PowerShell hiện tại. Attempt02 giữ raw log bị trộn encoding khi handler ghi lỗi; stderr npm warning đã làm PowerShell báo FAIL mặc dù npm debug exit0. Không sửa/xóa hai log hoặc đổi nhãn cũ thành PASS. Attempt03 dùng subprocess byte logs và exit code thật, npm ci chạy mới PASS. Cảnh báo install-script esbuild được giữ, không thay allowScripts/lock; build mới đã PASS. Error ledger ở evidence P10-02 ghi cả lỗi sandbox helper và khảo sát đường dẫn.

Verifier checkpoint01 FAIL khi gặp hai link AGENTS sai đã có trong file10 trước phiên này (mục2.3 và nhật ký lịch sử06/11). Giữ source/receipt/diff lần FAIL; không sửa các đoạn ngoài scope. [Đề nghị diff riêng](../../evidence/2026-11-20/P10-02/out-of-scope-links.md) chỉ đính chính destination hiện hành và thêm erratum, giữ dòng lịch sử, chờ duyệt riêng. Verifier02 ghi các link cũ riêng và bắt buộc link mới resolve đúng; AGENTS thực tế đã đọc từ đường workspace chuẩn.

Chưa có download, DB start, migration/seed/restore, model inference, live API/UI/worker, runtime demo hoặc teardown server để nghiệm thu. NLP-QUAL-01/ENGINE-QUAL-01 OPEN, INV-02 và ARCH-01 IN_PROGRESS, RQ-04 thiếu ablation giữ. Không gọi checkpoint là DONE hoặc cài backend sạch thành công.

[Checkpoint verification02](../../evidence/2026-11-20/P10-02/checkpoint-02-verification.json) PASS riêng integrity/diff/phạm vi/link mới và phần độc lập; hai link AGENTS lịch sử ghi riêng. [Writers](../../evidence/2026-11-20/P10-02/checkpoint-01-writers.json) xác nhận0process thuộc bản cài còn chạy, giữ identity MySQL không thuộc run. Manifest checkpoint pin artifacts/source tài liệu/runtime/backup hiện tại sau khi đóng writers; **không phải acceptance seal**, task vẫn IN_PROGRESS/48/51 và wheel chưa tải. Các bước runtime còn thiếu phải có evidence/seal nghiệm thu mới.

Khôi phục tài liệu chỉ theo backup bytes đã pin và kiểm current diff; không reset/clean Git. Runtime/evidence mới giữ riêng, không ghi đè lịch sử. Cold backup/private config không thuộc source bàn giao.

## 8. Phạm vi P10-03 bàn giao dự kiến — chỉ đề nghị, chưa triển khai

Chỉ mở P10-03 sau P10-01/P10-02 DONE và người dùng duyệt scope hữu hạn. Gói dự kiến gồm source hiện hành cùng lock/config/data được duyệt, Markdown năm chương/references/diagram sources/SVG, demo-tickets.json/prepare-demo.py/test_demo.py **phiên bản đã nghiệm thu**, demo.md/p10-install.md/runbook cùng script cài/chạy/dừng/backup-restore đã kiểm; manifest/hash/license/model revision/setup và lệnh test/evaluation trỏ đúng evidence seal.

Không đóng gói credential, `.local`, raw DB dump chứa password hashes, venv/node_modules/model binary như source, cache/log/profile cá nhân hoặc CodeGraph DB. Offline dependency/model artifacts là phần chuẩn bị runtime riêng có manifest/hash/license, cần phạm vi phát hành rõ. Khi P10-02 chưa đạt, chưa nhận demo/restore đã kiểm và chưa tạo archive/tag/commit/bản nộp. G6/P10-04/Git/CodeGraph tiếp tục theo duyệt riêng.


## 9. Nghiệm thu P10-02 tiếp nối — 20/11/2026

Đã hoàn tất D-40 và duyệt tải D-41. [Kiểm nghiệm thu](../../evidence/2026-11-20/P10-02/acceptance-verification.json), [writers đã đóng](../../evidence/2026-11-20/P10-02/writers-final-resume-03.json) và [manifest nghiệm thu](../../evidence/2026-11-20/P10-02/acceptance-manifest.json) là bộ bằng chứng mới, tách checkpoint01. File10 ghi P10-02 DONE49/51; P10-03/P10-04 và G6 chưa mở/đóng từ kết quả này.

| Nội dung | Kết quả và bằng chứng |
| --- | --- |
| Artifact được duyệt | Đúng71wheel, proposal SHA256 `64995575eb9653fb7607e8a0f0f04dda9c08ac7c3269493e7758243e43deb4a9`; tổng thực tế 263242800bytes, Torch 126627285bytes. Mọi SHA256 và kích thước công bố khớp; không sdist, đổi URL/version/hash hoặc package/host bổ sung. [Receipt](../../evidence/2026-11-20/P10-02/download-resume-01-receipt.json), [wheel inventory](../../evidence/2026-11-20/P10-02/wheelhouse-verified.json). |
| Downloader | Backup bytes/diff/preflight trước tải; ngoại lệ chỉ đúng Torch2.15.0+cpu và URL download-r2 đã trình. Checkpoint53artifact/4docs/22532runtime/257backup khớp trước sửa; một downloader được duyệt thay đổi, bản trước còn nguyên trong backup. |
| Backend sạch/offline | Venv bootstrap mới chỉ có pip, cài wheelhouse với `--no-index --only-binary=:all: --require-hashes --no-deps`; cài lại riêng pip đúng wheel công bố. Đủ71version/pip check PASS sau cài và sau runtime/restore; metadata101dependency khớp lock. [Backend](../../evidence/2026-11-20/P10-02/backend-resume-01-verification.json), [pip provenance](../../evidence/2026-11-20/P10-02/pip-provenance-resume-01.json). |
| Frontend | npm ci offline91package từ checkpoint của chính bản cài mới được giữ; build cuối Node24.22.2/npm11.19.1 exit0. `.env.local` chỉ trong bản cài riêng đặt `VITE_API_BASE_URL=http://127.0.0.1:8000`, vì Vite hiện chỉ proxy /health. Source/package-lock gốc không đổi. [Build cuối](../../evidence/2026-11-20/P10-02/install-build-resume-01.json). |
| Main và ownership | Cold backup mới251file với exclusive READ handles, so SHA256 trước copy/start; datadir runtime là clone nằm trong installation/.local/mysql-data. DB chính gốc không được start, migrate/seed/reset/restore hoặc ghi;251hash gốc sau run khớp. Bản sao helpdesk_dev được audit READ ONLY/ROLLBACK, row/DDL trước-sau bằng nhau. MySQL ngoài run6032/7472 giữ PID/creation. |
| Migrate/seed/reseed | Hai exact schema thử thuộc run; Alembic p4_002,21bảng/32FK/metadata không drift; gọi nguyên seed hai lượt, toàn bộ row/DDL hashes bằng nhau. [Migration](../../evidence/2026-11-20/P10-02/migration-seed-reseed-resume-03.json). |
| Demo10 và chạy lại | JSON giữ nguyên10text; model phân tích9ticket,7cờ manual information validation theo kịch bản; đây là synthetic showcase. Phiên bản đã kiểm là [prepare-demo-resume-03.py](../../evidence/2026-11-20/P10-02/prepare-demo-resume-03.py) và [test_demo-resume-03.py](../../evidence/2026-11-20/P10-02/test_demo-resume-03.py); bản checkpoint dùng nhầm tên bảng SQL được giữ riêng. Reentry chỉ đọc, fingerprint toàn bộ row/DDL trước-sau không đổi; comment người chấm qua API vẫn còn; partial setup fail closed và nhả lock. |
| Bốn ca MySQL từng SKIP | Cả10test PASS/0SKIP trên sạch và10PASS/0SKIP sau restore. Bốn ca runtime được thực thi ở cả hai lượt, không coi20lượt là20scenario độc lập. [JUnit sạch](../../evidence/2026-11-20/P10-02/demo-clean-resume-03.xml), [JUnit restore](../../evidence/2026-11-20/P10-02/demo-restore-resume-03.xml). |
| Normal AUTO thật | Ticket11 ở sạch và ticket12 mới ở restore; cùng development reference, NLP offline1analysis, solverOPTIMAL, AUTO/COMMITTED rồi accept/start/resolve/close. Không Supervisor review/manual validation. Ticket smoke nằm ngoài10demo, được giữ mapping/history riêng; restore có12ticket tổng, không phải12demo. [Sạch](../../evidence/2026-11-20/P10-02/normal-auto-clean-resume-03.json), [restore](../../evidence/2026-11-20/P10-02/normal-auto-restore-resume-03.json). |
| Backup/restore | Dump logic private 2350357bytes, SHA256 `04aa36e69c787d326f1ff6cb0335e81648464ab888afa75e20b6ba3ce3249a00`; restore schema mới.21bảng row/count/canonical SHA và DDL/FK/index/generated/unique/dedupe/audit khớp toàn bộ snapshot trước dump; metadata không drift. Không gọi là phục hồi server crash hoặc migration DB legacy. [So sánh](../../evidence/2026-11-20/P10-02/backup-restore-resume-03.json). |
| SQL độc lập | PyMySQL READ ONLY, không import app/solver/demo helper:21bảng/32FK, owner duy nhất, dedupe, mandatory skill, ca/phút/slots,10nội dung, CREATED một lần, comment người chấm và normal AUTO history PASS ở cả hai schema. [Review03](../../evidence/2026-11-20/P10-02/independent-sql-resume-03-review-03.json). |
| UI/API/worker/model | Edge headless/CDP profileD riêng sau CUA/Windows helper lỗi sandbox;5role trên sạch và5role sau restore,16PNG và DOM/API trace, không API4xx/5xx hoặc JS exception trong lượt kiểm. Requester pending reopen chặn close, Technician Assigned/workload, Supervisor review/reasons/resources, Manager report và Admin quyền đúng. Model warm-up1/worker,0failure; SLA_SCAN cố ý tắt trong smoke này nên không gọi pipeline_ready=false là nghiệm thu SLA mới. [UI sạch](../../evidence/2026-11-20/P10-02/ui-clean-resume-03.json), [UI restore](../../evidence/2026-11-20/P10-02/ui-restore-resume-03.json). |
| Cleanup |4ca setup lỗi chủ động ở created/migrated/seeded/API-started đều dọn đúng schema/process; runtime03 exit0, hai schema thử được drop sau kiểm, API/frontend/worker/MySQL clone và hai Edge profile process đã đóng;3307/8000/5173/9225rảnh. Chỉ dừng handle/tree của run sau PID/creation/executable checks. [Setup faults](../../evidence/2026-11-20/P10-02/setup-faults-resume-03.json), [exit](../../evidence/2026-11-20/P10-02/runtime-resume-03-exit.json). |

Ba file showcase `api.stderr.log`, `api.stdout.log`, `session.json` đã đổi trước continuation được ghi old/current SHA và backup bytes; không restore đè. PID10272/16724 trong session không hiện diện trong snapshot trước runtime; không dùng session cũ để dừng process. [Preflight](../../evidence/2026-11-20/P10-02/resume-01-preflight.json), [ownership showcase](../../evidence/2026-11-20/P10-02/showcase-ownership-review-01.json). Main có251file ở cold backup mới so với250ở checkpoint; độ lệch có trước run được ghi trong verification, không nhận main bytes bằng checkpoint cũ.

Giữ runtime01 FAIL do guard tính cả conhost, runtime02 FAIL vì SQL harness gọi assignments thay ticket_assignments, parser metadata01 và SQL oracle review01/02 FAIL; bản sửa/diff/traceback/exit riêng. Starlette deprecation với httpx được giữ; không cài httpx2 ngoài71wheel. Source/config/lock/migration/frozen244/candidate13/model11, evidence cũ và ba file showcase hiện trạng đều được kiểm; audit mạng chỉ bao phủ Python của run và browser API trace, không phải packet capture toàn máy. NLP-QUAL-01/ENGINE-QUAL-01 OPEN, INV-02/ARCH-01/RQ-04 giữ.

Các runner có run-id/schema/private/evidence cố định và mở file bằng chế độ không ghi đè; không chạy lại nguyên lệnh cũ sau seal. Lần nghiệm thu mới phải có run-id, schema và đích output mới trong phạm vi được giao. Snapshot private demo-backup.sql là trạng thái sạch sau smoke11ticket, trước kiểm restore; thao tác hậu restore có trace/JUnit/SQL evidence riêng. Không đưa credential/dump/password hash/venv/model binary/profile vào source bàn giao. P10-03 chỉ được đề nghị sau dependency và duyệt phạm vi riêng.
