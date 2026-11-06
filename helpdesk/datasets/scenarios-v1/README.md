# Scenario phát triển — P1-04

`scenarios.json` có 24 input/expected outcome phủ S-01–12 trong file 05. Chúng tách khỏi dữ liệu NLP foundation-v1, pilot và bộ kiểm thử engine cuối. Mọi snapshot dùng contract-v1, policy/config hash, UTC, revision, resources và assignment cũ rõ ràng.

Phủ: normal/existing fixed; kỹ năng hiếm; capacity và priority; một ticket không skill/tập nguồn lực rỗng; ngoài ca/nghỉ/unavailable; thiếu phút/slot; deadline gần/quá hạn; information blocker/resource retry; Critical; unable/reassign fail; stale version/key lặp/hết ca; overload/WAITING_REQUESTER; reopen thiếu nguồn lực/resume hợp lệ.

Expected mô tả điều cần chứng minh, không phải log ứng dụng. `verify-foundation.py` kiểm schema, owner cũ và với case dispatch nhỏ kiểm số học eligibility/phút/slot bằng enumeration fixture; không gọi OR-Tools, không cung cấp production validator hay baseline. Case command/review/commit mới được kiểm hợp đồng input/expected; phải chạy API/MySQL/worker thật ở các task sau. Không ghi 24 AT PASS hoặc đóng P3/P4/P5/P7/P8 từ artifact này.

Duration và deadline một số scenario được chủ động thay so với category default để kiểm biên; nguồn là giả định fixture, không phải thời lượng đo. F-S02 dùng hai ticket 60 phút để tái hiện ví dụ kỹ năng hiếm. F-S06 phân biệt pair risk và queue projection; deadline là risk/review gate, không phải hard constraint solver. F-S12 giữ owner, attempt và hạn gốc trong expected, chưa chạy transaction reopen thật.
