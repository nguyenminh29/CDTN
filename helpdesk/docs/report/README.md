# Bản nguồn báo cáo chuyên đề IT Helpdesk

**Bổ sung NLP-v2 theo D-44,26/11/2026:** [Phụ lục experiment cô lập](appendix-nlp-v2.md) và [hồ sơ kiểm chứng](../implementation/nlp-improvement-v2.md). Bản ứng dụng, năm chương và archive/slide đã nghiệm thu vẫn là v1; kết quả bổ sung không thay số liệu P9 hoặc tự tích hợp vào app. Trạng thái P10-04 hiện tại theo file10 được mở lại IN_PROGRESS/50–51; nghiệm thu D-43/G5-v1 bảo toàn.

**Đề tài:** Nghiên cứu và xây dựng hệ thống điều phối yêu cầu hỗ trợ CNTT nội bộ: Phân công xử lý theo năng lực và công việc.  
**Sinh viên:** Nguyễn Quang Minh — A44189. **Giảng viên hướng dẫn:** Nguyễn Trung Thực.  
**Phiên bản:** REPORT-P10-01-20261120-v1. **Ngày:**20/11/2026.  
Bản nguồn Markdown năm chương để review; chưa xuất Word/PDF theo mẫu trường và chưa là archive bản nộp. Trạng thái task/dependency/gate duy nhất ở [file10](../../../research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md). [Hồ sơ triển khai/kiểm chứng/P10-02 đề nghị](../implementation/p10-report.md).

## Mục lục

1. [Mở đầu](01-mo-dau.md): bối cảnh có nhãn giả định, mục tiêu/phạm vi/RQ và phương pháp.
2. [Cơ sở lý thuyết và công nghệ](02-co-so-ly-thuyet.md): embedding/gate, model CP-SAT, transaction/queue và phép đo; nguồn chính thức đã kiểm.
3. [Phân tích và thiết kế](03-phan-tich-thiet-ke.md): actor/quyền/lifecycle, ba sequence, kiến trúc hiện trạng/đích D-01, API và ERD vật lý.
4. [Cài đặt, kiểm thử và thực nghiệm](04-cai-dat-thuc-nghiem.md): source/lock/test/evidence, ba tầng N/E/P từ P9-05 seal và chức năng F lịch sử.
5. [Kết luận và hướng phát triển](05-ket-luan.md): từng RQ có đạt/chưa đạt, phần thiếu, giới hạn và công việc bàn giao còn lại.

[Tài liệu tham khảo và bằng chứng](references.md). Mapping theo research05§19.1; BM02 nguyên bản/file06 chưa được xác minh độc lập, không dựng bìa/trang xác nhận trường chưa có nguồn.

## Danh mục bảng và hình

Bảng đánh số theo chương: Bảng1.1 câu hỏi nghiên cứu; Bảng3.1–3.4 quyền/trạng thái/độ lệch/API; Bảng4.1–4.13 môi trường, kiểm thử và11 bảng số liệu từ P9-05; Bảng5.1 kết luận RQ. [Caption crosswalk](../../evidence/2026-11-20/P10-01/content-check-final.json) kiểm số thứ tự và liên kết trong bản cuối.

| Hình | Nội dung | Nguồn có thể sửa | SVG để xem/phóng to |
| --- | --- | --- | --- |
|3.1|Phân rã chức năng|[Mermaid](diagrams/functional-decomposition.mmd)|[SVG](diagrams/functional-decomposition.svg)|
|3.2|Use Case/năm actor|[Mermaid](diagrams/use-case.mmd)|[SVG](diagrams/use-case.svg)|
|3.3|Activity thường|[Mermaid](diagrams/activity-normal.mmd)|[SVG](diagrams/activity-normal.svg)|
|3.4|Activity ngoại lệ|[Mermaid](diagrams/activity-exception.mmd)|[SVG](diagrams/activity-exception.svg)|
|3.5|Sequence create|[Mermaid](diagrams/sequence-create.mmd)|[SVG](diagrams/sequence-create.svg)|
|3.6|Sequence auto|[Mermaid](diagrams/sequence-auto.mmd)|[SVG](diagrams/sequence-auto.svg)|
|3.7|Sequence reassign|[Mermaid](diagrams/sequence-reassign.mmd)|[SVG](diagrams/sequence-reassign.svg)|
|3.8|Kiến trúc hiện trạng|[Mermaid](diagrams/architecture-current.mmd)|[SVG](diagrams/architecture-current.svg)|
|3.9|Đích D-01, ARCH-01 chưa hoàn tất|[Mermaid](diagrams/architecture-target-d01.mmd)|[SVG](diagrams/architecture-target-d01.svg)|
|3.10|ERD20bảng nghiệp vụ/32FK|[Mermaid](diagrams/erd-physical.mmd)|[SVG](diagrams/erd-physical.svg)|

Hình4.1–4.3 là screenshots chức năng P8-04 đã kiểm; Hình4.4–4.8 tái dùng đúng5 hình P9-05/figures04. PNG/SVG của cùng một hình không phải hai phép đo. Hình lịch sử không được chụp lại hoặc thay bytes trong task này. Nguồn caption nêu run, phạm vi, đơn vị/support; mở Chương4 để đọc đầy đủ denominator.

## Quy ước số liệu và giới hạn

N là synthetic NLP holdout60mẫu/30nhóm, E là engine development gold16scenario+2counterexample đã biết, P là SLA mô phỏng tái dùng predictions N và F là chức năng lịch sử. Các tầng không gộp thành một accuracy. Random dùng10seed; population std theo scenario/suite/simulation, không phải CI. Null/0/missing/pending và source-run/count/denominator/support/unit được giữ.

G5 đã được người dùng nghiệm thu ở mức có kết quả nghiên cứu được kiểm chứng theo D-38. NLP-QUAL-01/ENGINE-QUAL-01 OPEN; RQ-04 thiếu controlled ablation; INV-02 và ARCH-01 IN_PROGRESS giữ nguyên. Guard test schema và phạm vi triển khai được nêu rõ. G6 chưa nghiệm thu; P10-02 cài mới/restore, P10-03 đóng gói và P10-04 slide/diễn tập cần duyệt riêng.

## Sửa và kiểm bản nguồn

Các diagram flow/ERD được bố trí bằng Graphviz WASM có sẵn, sequence bằng native SVG từ source Mermaid; không cài Mermaid.js và không tuyên bố đã chạy CLI Mermaid. [Render receipt](../../evidence/2026-11-20/P10-01/render-02/render-receipt.json), [semantic/source crosswalk](../../evidence/2026-11-20/P10-01/diagram-semantic-review.json), [visual QA](../../evidence/2026-11-20/P10-01/visual-qa.json). Sửa nguồn cần render/check phiên bản mới trong scope được duyệt; tránh chạy đè evidence đã seal.

P10-01 có runtime/backup riêng trên D, bảo toàn P9-05 và frozen/candidate. [Manifest bàn giao](../../evidence/2026-11-20/P10-01/manifest.json) pin đúng bản cuối; [đính chính câu scope P9](../../evidence/2026-11-20/P10-01/p9-results-correction.json) giải thích old/new hash, không sửa manifest lịch sử. Kiểm mới là tài liệu/provenance/diagram/integrity; các test ứng dụng trong Chương4 được dẫn là kết quả lịch sử.
