# P10-01 — Báo cáo năm chương và sơ đồ cuối

**Phiên bản:**REPORT-P10-01-20261120-v1. **Run:**P10-01-20261120-01. **Quyết định:**D-38 nghiệm thu G5 và D-39 scope P10-01 ngày20/11/2026.  
**Trạng thái:**DONE — 48/51, sau kiểm chứng nội dung/sơ đồ và evidence seal PASS; manifest bàn giao pin bản cuối. Nguồn trạng thái duy nhất: [file10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md).

## 1. Phạm vi và dependency

P9-05 là dependency trực tiếp, DONE47/51 và có seal. Đầu phiên kiểm443artifact P9-05,3tài liệu pin,8runtime,4source seal,4620prior protected,244frozen và13candidate hashes đều khớp; [baseline mới](../../evidence/2026-11-20/P10-01/baseline.json) ghi kết quả và5072file bảo vệ. [Authorization](../../evidence/2026-11-20/P10-01/authorization.json) giới hạn đúng scope p9-results.md§8, runbook/file10 và câu đính chính đã duyệt. Không dựa vào trạng thái văn bản đơn thuần.

Đã đọc AGENTS workspace/mirror, không có AGENTS con qua inventory; START_HERE/README/00 và BM02 mapping/RQ; file10 mục1–5/ARCH-01/nhật ký/blocker/quyết định; research01–05/09 theo phạm vi; toàn bộ báo cáo kiến trúc mục7–9; source/config/migration/lock/runbook/evidence liên quan. File06/BM02 nguyên bản chưa được xác minh độc lập, giới hạn được ghi trong báo cáo. Source hiện tại còn compatibility, NLP/assignment/model registry tập trung; ARCH-01 IN_PROGRESS.

Nguồn chuẩn là research đã xác nhận và D-01/D-33–39. File07/lab08 ngoài baseline. Task không thay API/DB/schema/solver/model/policy/candidate hash hoặc experiment; không khởi động DB/API/worker/model. Git và CodeGraph để phạm vi riêng.

## 2. File và thao tác đã duyệt

| Nhóm | Thao tác | Căn cứ và giới hạn |
| --- | --- | --- |
| docs/report/ | Tạo README, năm chương01–05, references | Nguồn Markdown, không Word/PDF/template trường |
| docs/report/diagrams/ | Tạo10nguồn.mmd và10SVG | Functional/use-case/activity normal-exception/sequence create-auto-reassign/architecture current-target/ERD |
| docs/implementation/p10-report.md | Tạo hồ sơ này | Mapping/kiểm chứng/giới hạn/P10-02 scope đề nghị |
| docs/implementation/p9-results.md | Chỉ đính chính câu đảo task cuối§8 | Backup bytes; old/new SHA256; giữ mọi đoạn khác và P9-05 manifest/evidence |
| docs/runbook.md | Thêm mục P10-01 | Các mục lịch sử không sửa |
| research10 | G5/control/P10-01/nhật ký11.2/quyết định13 | D-38/D-39; không đổi baseline/dependency/taskP10 khác/lịch sử |
| evidence/2026-11-20/P10-01/ | Tạo harness/survey/crosswalk/render/QA/provenance/diff/check/seal | Run-id mới; giữ lỗi/source snapshots, không ghi P9 evidence |
| .local/ | Backup `backups/p10-01-20261120-01`;runtime/temp/cache `p10-01-20261120-01` | Trên D, không giao secret/venv/model binary thành source |

## 3. Mapping BM02/năm chương và evidence

Theo [research05§19.1](../../../research/05_Kiem_thu_Thuc_nghiem_Tien_do.md):

| Đầu ra | Nội dung và nguồn | Evidence kiểm |
| --- | --- | --- |
| [Chương1](../report/01-mo-dau.md) | Tên đề tài, bối cảnh giả định/mục tiêu/phạm vi/RQ/phương pháp;research00/01 | Câu hỏi có kết luận Chương5; không bịa khảo sát doanh nghiệp |
| [Chương2](../report/02-co-so-ly-thuyet.md) | Embedding/gate/CP-SAT/transaction/metrics;research03/04/05/09;12nguồn chính thức | [Reference check](../../evidence/2026-11-20/P10-01/source-reference-check.json); nguồn library khác đóng góp |
| [Chương3](../report/03-phan-tich-thiet-ke.md) | Actor/quyền/lifecycle/API/schema/10sơ đồ;source hiện hành/D-01 | Source survey117file/44route declarations;metadata/migration20business tables/32FK;semantic/visual QA |
| [Chương4](../report/04-cai-dat-thuc-nghiem.md) | Cài đặt/test lịch sử,config/environment;ba tầng/P9-05/RQ/provenance |11bảngP9 giữ nguyên cell/prose kết quả,5hình nguồn+3screenshot chức năng;[content crosswalk](../../evidence/2026-11-20/P10-01/chapter4-content-crosswalk.json) |
| [Chương5](../report/05-ket-luan.md) | Từng RQ có đạt/phần thiếu;giới hạn/hướng phát triển;P10 còn lại | Không đóng NLP-QUAL-01/ENGINE-QUAL-01/INV-02/ARCH-01;RQ-04 thiếu ablation;F chức năng tách P no-manual |
| [README/references](../report/README.md) | Mục lục/bảng/hình/cách đọc/trích dẫn/bằng chứng | Link/caption/numbering/UTF-8/source-run-count-denominator-support-unit |

## 4. Số liệu và trích dẫn

N=`P9-02-20261119-evaluation-01`:60synthetic mẫu/30nhóm,defined56/null4;primary routed7/60,macro-F1.1236897,skill micro-F1.1694915,auto5/review55,selective0/5/unsafe0/10. E=`P9-03-20261120-evaluation-01`:16development gold+2known counterexample,26ticket instances/85weight;OR11/26 và51/85 so RR/Least13/26 và45/85. P=`P9-04-20261120-evaluation-01`:14simulation,60ID,5/60assigned/29/324weighted/53/58missed mô phỏng/55pending,2missingdeadline/6missingduration. F là evidence P8-04 lịch sử,subsetRQ-05=10AT/19mapping. Source-run/count/denominator/support/unit trong bảng và figure metadata gốc được giữ.

Random0–9 mean/population std đúngscenario/suite/simulation; không pool3022export rows thành số mẫu.11bảng Markdown P9-05 được giữ nguyên từng cell; đầy đủ14cặpCSV/JSON và5hình nguồn vẫn liên kết trực tiếp. Các con số latency/runtime/fit/util/by-priority/error/missing/support được dẫn cùng phạm vi. RQ-04 không thêm ablation, RQ-05 không suy human effect từ NO_MANUAL_INTERVENTION.

References web được mở/kiểm nội dung ngày20/11/2026, không dựa vào URL tồn tại đơn thuần. Chỉ dùng metadata/abstract SBERT đã đọc, model card/official docs cho claim tương ứng; không nhận đã đọc toàn văn ITIL/ISO hoặc PDF chưa đọc. Package environment theo artifact/lock, không theo latest web. Nguồn SQLAlchemy2.0 chỉ dùng API concept có đối chiếu source runtime2.1.8.

## 5. Sơ đồ và kiểm hiện trạng

ERD dựa metadata/schema_v1+p4_002 trong bộ nhớ, so cột/type/null/FK/unique/CHECK/index;20bảngbusiness/32FK,thêm Alembic là21bảng trong evidence DB lịch sử. Không query DB mới/cũ, không thêm bảng giả từ JSON. `department_id` scalar, availability/policy JSON; generated active guard và lịch sử ownership giữ. Current architecture khác đích D-01;candidate13hash không đổi.

Use Case có5actor business; NLP/solver nội bộ;normal auto không supervisor approve. Permission matrix ghi Supervisor không có report.read mặc định; lifecycle xử lý theo current owner/Own. Các service/worker còn exact test-schema guard, không quảng bá production. Sequence phân biệt create201/job,compute ngoài write/COMPUTED,whole-batch fresh revalidation/COMMITTED/ACK vàold-newreassignatomic. Pending reopen giữrequested_at/hạn/owner,trước reservation mới phải có remaining>0 và kiểm nguồn lực.

SVG flow/ERD bố trí bằng Graphviz WASM vàsequence bằng native renderer từ Mermaid source subset;không cài/chạy Mermaid.js. Bản render01 có self-message sequence-auto bị cắt nhãn;giữ SVG/PNG/source/receipt và sửa renderer02 căn nhãn về phía trong. [Render02](../../evidence/2026-11-20/P10-01/render-02/render-receipt.json),[semantic review](../../evidence/2026-11-20/P10-01/diagram-semantic-review.json),[visual QA](../../evidence/2026-11-20/P10-01/visual-qa.json). Đã đối chiếu cả source,không dùng graph thiếu cạnh làm bằng chứng độc lập.

## 6. Đính chính, lỗi và cách khôi phục

[Correction record](../../evidence/2026-11-20/P10-01/p9-results-correction.json) và [diff](../../evidence/2026-11-20/P10-01/p9-results-correction.diff) ghi duy nhất clause cuối§8: P10-02 cài mới/seed/modelcache/migration/backup-restore;P10-03 đóng gói source/data-config/hướng dẫn/bản nộp. Old SHA256 `5a61d91bb2d6c0dcddf4969b3ec81707c588ad0919234c14a7c0831147032706`;new `d8b5756429e3a85a524ea47df0390f4b55572676527ab4c81e0a160211d68275`. Reverse byte replacement khôi phục nguyên bản;backup bytes so khớp trước sửa. Các câu trạng thái “chờ duyệt G5/P10” khác trong p9-results vẫn là nội dung lịch sử chưa sửa. P9-05 manifest tiếp tục pin bytes gốc,không reseal lịch sử.

Giữ lỗi tool preparation sandbox helper,tool-source SyntaxError trước write vàgovernance01 guard đếm cột trước mọi ghi. Governance02 sửa guard,kiểm backup/hash rồi ghi D-38/D-39;log/source/exit1 của01 giữ. Render01 QA lỗi có bản02,không xóa artifact. [Error ledger](../../evidence/2026-11-20/P10-01/errors.json) và [addendum](../../evidence/2026-11-20/P10-01/errors-addendum-01.json) phân biệt lỗi công cụ/harness/trình bày với lỗi nghiên cứu.

Khôi phục chỉ trong quyền được duyệt: đối chiếu backup3file rồi restore đúng bytes từng file, hoặc đảo đúng clause correction; các output mới dùng inventory/hash để xác định,không `git reset/clean` vàkhông xóa evidence lịch sử. Không tự restore DB hoặc dừng tiến trình khác.

## 7. Kiểm chứng và seal

[Content/provenance check cuối](../../evidence/2026-11-20/P10-01/content-check-final.json),[numeric crosswalk](../../evidence/2026-11-20/P10-01/numeric-provenance.json),[scope/diff/integrity](../../evidence/2026-11-20/P10-01/integrity-final.json),[writers](../../evidence/2026-11-20/P10-01/writers-final.json),[evidence seal](../../evidence/2026-11-20/P10-01/evidence-seal.json),[manifest](../../evidence/2026-11-20/P10-01/manifest.json). Chỉ báo PASS/số lượng theo kết quả chạy thực vàđóng writers trướcseal;kiểm mới là tài liệu/static metadata,không chạy regression ứng dụng/DB/model. Historical evidence được kiểm hash/provenance,không gọi là test mới.

## 8. Phạm vi P10-02 đề nghị để duyệt — chưa thực hiện

Theo file10,P10-02 phụ thuộc **P8-04 DONE**,không nhầm với P10-03 đóng gói. Đầu ra là thử **cài mới,seed,model cache,migration vàbackup/restore** trên môi trường sạch/DB thử,có runbook/log/hash;không cần mạng sau khi chuẩn bị dependency/model. INV-02 giữ: chỉ thử migration DB cũ nếu thực sự có nguồn/kết nối/backupcloneđượcduyệt.

Danh sách file/thao tác đề nghị hữu hạn:

- Tạo `helpdesk/docs/implementation/p10-install.md`;thêm mụcP10-02 trong `helpdesk/docs/runbook.md`;sửa file10 đúngcontrol/taskP10-02/nhật ký11.2/quyết định13. Không sửa các chương/sơ đồ/P9/source/config/lock/migration lịch sử.
- Tạo `helpdesk/evidence/<ngày-run>/P10-02/` gồm prepare/invoke/install-migrate-seed/modelcache/backup-restore/smoke/oracle/cleanup/hashes/scope/manifest;backup/runtime/cache/temp/log/private config riêng dưới `helpdesk/.local/backups/<p10-02-run-id>/` và `helpdesk/.local/<p10-02-run-id>/` trên D. Không chạy đè tên run đã có.
- Tạo bản cài sạch trong runtime riêng,copy đúng source/config/lock cần chạy có manifest; tạo venv/node dependencies từ lock/offline artifacts có sẵn và model cache đúng revision11filepin. Không coi copy nguyên venv/node_modules là bằng chứng clean dependency install. Trước chạy kiểm đủ wheel/npm/model inventory;thiếu artifact phải báo rõ,gửi đề nghị tải cụ thể nếu cần,không tự nâng lock hoặc dùng mạng.
- Chạy MySQL8.4 portable riêng chỉ khi chứng minh port/datadir ownership/rảnh;có coldbackup mới vàguardsetupfinally trướcstart. Giữ port3307/regextestschema hiện có;chỉ tạo/migrate/seed/drop exact schemas `helpdesk_p5_test_<12hex>` thuộc run (một schema cài,một schema restore),main chỉ đọc;không sửa guard để dùng production schema. Credential chỉ private runtime,không evidence.
- Dùng harnessP10-02 gọi Alembic connection đã xác định/seed nguyên hàm với output mới. **Không chạy nguyên trạng `scripts/migrate-and-seed.py`**:script này pin `helpdesk_dev`,datadirchính vàghi evidenceP4 cũ. Không đổi script lịch sử để néguard. Tái seed trên đúng schema thử để kiểm không nhân đôi,không resetmain. So metadata/migration/table/FK/index/unique/generated/UTC với SQL thật.
- Backup logic chỉ schema thử run,restore vào schema thử mới rồi so row/count/hash/DDL/FK/index/activeowner/dedupe/audit;kiểm source/application cùng bản saurestore. Không gọi đây là phục hồi server crash hoặc migrate DB cũ nếu chưa làm. Giữ raw logs/exit/statuskểcảlỗi,không in dump có credential/password hash vào report.
- Khởi động đúng API/worker/frontend của bản cài thử,model offline;smoke normalcreate→AUTOcommit→accept/start/resolve/close vàđọc SQL độc lập saurestore;kiểm command key/version/oneowner/phút-slots,theo guard test. Build Nodeportablepin;teardown/finally cleanup cảsetupfail vàshutdown chỉ PID+creation+executable+port/datadirthuộcrun;không dừng unknown process. Đóng writers,kiểm protected/frozen/candidate/evidence lịch sử trướcseal/DONE49/51.

Nếu phát hiện lỗi production source/đường dẫn hoặc cần file ngoài danh sách,chuẩn bị diff vàkiểm chứng rồi đợi duyệt riêng,tiếp tục phần độc lập đã được phép. P10-03 chỉ đóng gói sau P10-01/P10-02;P10-04 slide/diễn tập,G6,Gitcommit/push vàCodeGraph tiếp tục riêng. Chưa tạo môi trường P10-02,chưastartDB hoặc chạyinstall/seed/restore trong P10-01.
