# P8-04 — Nghiệm thu chức năng lõi

19/11/2026 — ACCEPTANCE-P8-04-20261119-v1. **P8-04 DONE —42/51; G4 đạt chức năng,75/100 và6/6gate.** Người dùng duyệt đúng phạm vi trong p8-recovery.md; D-32 ghi tại mục13 file10. Dependency P8-03 DONE/41 và P3-05 DONE được đối chiếu; P8-03 manifest/artifact/source, candidate runtime/config hashes khớp. Căn cứ research05 §16.8 AT-01–29/§17 rubric+sáu gate, invariant01, persistence/API02 và contract09; D-01/D-02 giữ, ARCH-01 IN_PROGRESS.

Run mới `P8-04-20261119-01`; [baseline](../../evidence/2026-11-19/P8-04/baseline.json), backup `.local/backups/p8-04-20261119-01`, runtime `.local/p8-04-20261119-01`, basetemp `.local/tmp/p8-04-20261119-*` trên D:. Cold backup mới215/215 hash PASS; startup kiểm executable/defaults/tree/listener hiện hành, main DB chỉ READ ONLY. Business writes chỉ exact schema được tạo trong run; fixture có finally cleanup cả setup lỗi. Model MiniLM revision pin CPU offline, dev/reference; holdout chỉ SHA256 byte-only, không parse/predict/tune.

## Phạm vi thực hiện

- Tạo `backend/tests/integration/test_p8_acceptance_mysql.py`, `docs/test-report.md` và hồ sơ này; sửa runbook/file10 đúng phần điều hành/P8-04/G4/log11.2/D-32. Evidence/harness/backup/runtime mới thuộc run đã duyệt.
- Không sửa production/backend/frontend source/schema/migration/candidate/config-lock/NLP/engine/dependency/AGENTS/skills/research00–09; bảo toàn dirty/untracked từ chặng trước và evidence lỗi/lịch sử. Không Git commit/push hoặc CodeGraph query/reindex/process handling.
- Test bổ sung: clean schema migration/metadata/generated unique/AUTO đến close; thiếu impact bị contract trả422 trước ticket/job; text dài qua NLP thật vào review. Fixture chỉ schema/seed/resources/clock, transition qua HTTP/worker contract. SQL oracle literal và phép cộng độc lập.
- Mapping29 AT có file/test/line/assertion nguyên văn/source SHA và node JUnit, tách current/historical. Regression cuối thêm NLP/contract nền cùng engine/API/worker/MySQL P3–P8. G3/browser ngoại lệ/quyền chạy mới, Node24.22.2 TypeScript strict/noEmit và Vite build ghi cache/dist riêng run.

## Kết quả và lỗi giữ lại

Focused01:2 PASS/1 FAIL vì test mới kỳ vọng impact=null được tạo; contract hiện hành bắt buộc impact nên trả422. Sửa test để kiểm422/0ticket/0job, không đổi production. Focused03 bị runtime-root assertion trước pytest do harness đổi tên sai, main DB giữ nguyên. Focused04 cuối3 PASS; regression02 cuối1058 PASS trên cùng testSHA. [Lượt01](../../evidence/2026-11-19/P8-04/pytest-runtime-attempt-01.xml), [harness03](../../evidence/2026-11-19/P8-04/runtime-tests-attempt-03.json), [focused04](../../evidence/2026-11-19/P8-04/pytest-runtime-attempt-04.xml). Preparation chạy lặp bị existing-backup guard từ chối, không ghi đè; ghi tại preparation-outcomes.json.

Kết luận được chốt sau regression/G3/browser, cleanup/current ownership/shutdown/writers checks và đối chiếu integrity; seal manifest cuối xác nhận hồ sơ cùng phiên bản. Giữ NLP-QUAL-01/ENGINE-QUAL-01 OPEN: chức năng không chứng minh chất lượng vận hành. INV-02 giới hạn DB legacy còn ghi nhận; clean test schema không tự thay nghiệm thu môi trường cài mới/restore P10-02. ARCH-01 tiếp tục theo dõi riêng, không thay mẫu số51.

## Kết quả cuối và evidence

3focused04/1058regression02 cùng testSHA cuối PASS;29AT mapping/assertion/version,6/6gate,75/100 theo25+25+10+10+5;G3/UI/API/worker/MySQL/browser ngoại lệ-quyền/Node pin build mới PASS. 27process/10crash/49raw SQL stages recovery kiểm độc lập;4setupfault/103schema cleanup/main READ ONLY/cold215/215/shutdown/writers-seal. [Test-report](../test-report.md), [29AT assertion mapping](../../evidence/2026-11-19/P8-04/acceptance-map-reviewed-v2.json), [verdict/rubric](../../evidence/2026-11-19/P8-04/acceptance-verdict.json), [independent SQL/process proof](../../evidence/2026-11-19/P8-04/independent-sql-proof.json), [manifest seal](../../evidence/2026-11-19/P8-04/verification-final.json).

Sáu gate được đánh giá riêng, không đóng bằng tỷ lệ task. Điểm từng mục có evidence trong verdict/test-report, giữ max nhóm25/30/15/15/10/5 và lõi25/25/10/10/5=75. Phần sau lõi chưa nhận25điểm. Browser G3 mới có một AUTO assignment, MiniLM warm1, CP-SAT COMMITTED, accept/start/progress/resolve/close và SQL snapshot từng bước; exception browser mới kiểm low score/Critical/no-skill/no-capacity/unable-reassign/reopen/SLA và INTERNAL, requester2 scope/memory session. Không Supervisor duyệt normal case.

Verifier lỗi01 giữ tại [record](../../evidence/2026-11-19/P8-04/verifier-error-01.json) và source snapshot: giả định non-crash đều exit0 sai với API replay cleanup chủ đích exit78. Verifier cuối kiểm crash77/API78/worker0 theo source, đủ27identity→exit và10marker crash,49rawSQL stages; không thay test/production. Mọi lỗi focused01/harness03/verifier01/preparationguard giữ, không cộng vào kết quả cuối. DB chính DDL/logic không đổi; MySQL run đóng êm sau recheck executable/config/tree/creation/listener/SQL datadir, protected instances giữ. Writers được kiểm PID+creation, port trống và log read handles chặn ghi trước seal; audit giới hạn các process run, không audit toàn máy.

Chưa có lỗi chặn invariant còn mở qua bộ nghiệm thu cuối. NLP-QUAL-01/ENGINE-QUAL-01 vẫn OPEN, ARCH-01 IN_PROGRESS và INV-02 giữ. G4 là chức năng; G5/G6/P9/chất lượng vận hành chưa đạt. Không production/baseline changes, Git commit/push, nội dung holdout hoặc CodeGraph.

Browser exceptions01/03 lỗi harness nhầm projection theo actor,02 nhầm endpoint; giữ3report/calls/screenshot/ticket và sửa chỉ helper của run. Browser04 cuối19checks PASS; permission8checks PASS gồm role grant/revoke/account401 và restore user test. Version verifier01 sai encoding logUTF16LE được giữ riêng, bản cuối BOM-aware PASS. AT-23 chỉ PASS scope new DB; legacy clone NOT_VERIFIED theoINV-02 và chưaP10-02/G6. [Scope mapping cuối](../../evidence/2026-11-19/P8-04/acceptance-map-reviewed-v2.json).

## Phạm vi P9-01 bàn giao để duyệt

Chỉ đề nghị; **chưa triển khai P9 hoặc mở holdout**. Dependency theo file10: P8-04 và P3-05; chỉ đủ khi P8-04 có nghiệm thu cuối/G4. P9-01 khóa protocol/config/version, không chạy đánh giá test cuối thuộc P9-02–04.

- Tạo `docs/implementation/p9-protocol.md` và thí nghiệm mới `experiments/p9-evaluation-v1/{README.md,src/,config/,manifests/}` theo D-01; chỉ tạo file thực cần dùng, không folder rỗng. Đề nghị `src/{freeze.py,check_leakage.py,run_nlp.py,run_engine.py,run_pipeline.py,simulate_sla.py,summarize.py}`, `config/protocol-v1.json`, `manifests/frozen-v1.json` cùng test protocol/oracle mới `backend/tests/unit/test_p9_protocol.py`; danh sách chi tiết/nội dung cần chốt sau preflight P9-01 trước ghi.
- Protocol giữ ba tầng NLP/engine-gold/pipeline, bốn baseline cùng policy/gate/resource/order/tie; Random≥10 seed; khóa model/reference/rule/policy/threshold/weights/horizon/time-limit/search-workers/simulator event order/ca/non-preemption/censored/denominator/runtime environment. Ghi quality blockers và counterexamples, không sửa model/solver hoặc tune theo test.
- Đề nghị quyền cập nhật runbook và file10 đúng ô điều hành/P9-01/log11.2/decision13; evidence/backup/runtime mới theo ngày/run-id P9-01 trên D. Tái kiểm dev/validation theo protocol đã duyệt; mọi thay candidate/hash hoặc production/baseline phải trình diff riêng.
- Leakage trước mở test cuối chỉ current dev/reference + audit/hash khóa; một yêu cầu riêng phải cấp quyền parse/predict final holdout/P9-02 trở đi. Git commit/push và CodeGraph tiếp tục cần phê duyệt riêng. Không coi đề nghị này là quyền triển khai hoặc cam kết nội dung artifact chưa khảo sát.
