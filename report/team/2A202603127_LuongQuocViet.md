# Báo cáo cá nhân · Day 28

- MSSV: `2A202603127`
- Họ và tên: Lương Quốc Việt
- Mã nhóm và vai trò: `TVA` — `P1 · Trưởng đánh giá`

## Việc đã thực hiện

- **Chuẩn bị & lấy mẫu:** Giải nén gói thực hành, kiểm tra môi trường bằng `check_setup.py` (`Sẵn sàng.`) và sinh mẫu cố định 40 episode cho mã nhóm `TVA` vào [ket-qua/sample40.json](../../ket-qua/sample40.json) (`19 id, 12 miss, 4 fp, 3 cls, 1 size, 1 yaw` trên tổng `1009` episode).
- **T2 · Tái lập số liệu:** Chạy `evalkit` cho cả `v1` và `v2`, đối chiếu khớp 100% với `model_report.json`, kiểm tra độ nhạy với `--iou 0.5` và `--consecutive-idsw` và ghi đầy đủ tử số/mẫu số vào [ket-qua/metrics_repro.md](../../ket-qua/metrics_repro.md).
- **T3 · Cắt lát và phân tích theo thời gian:** Tính toán và ghi nhận các lát khoảng cách, class, số điểm LiDAR `< 8`, gần khoảng đứt dữ liệu, lát chéo (`Class 5 & >= 8 điểm`, xe lớn `l >= 5,5 m`) và diễn biến theo phân đoạn frame vào [ket-qua/slices.md](../../ket-qua/slices.md).
- **T4 · Phân loại mẫu:** Đóng góp phần `#1–14` ban đầu trong [ket-qua/triage.json](../../ket-qua/triage.json) và tiếp nhận phản biện chéo của Ánh tại các mục `#2, #9, #13, #14` (trong bản hợp nhất `19 MDL, 13 SNS, 6 LBL, 2 PRC`).
- **T6 · Recall có trọng số theo class:** Tính toán và điền mục *Recall có trọng số theo class* với bộ trọng số `(1, 1, 1, 2, 2)` (ưu tiên nhóm VRU `class 4–5`) cùng số đếm IDSW tách riêng vào [report/team/group_report.md](group_report.md).

## Kiểm chứng và điều đã học

- **Kết quả đã kiểm chứng:** Dùng `evalkit` tái lập và cắt lát theo từng class kết hợp ngưỡng mật độ điểm LiDAR (`n_points >= 8`) cho thấy `Class 5` sụt từ `84,5% (441/522)` ở `v1` xuống `44,3% (231/522)` ở `v2` (`−40,2 điểm %`), và trên riêng nhóm đủ điểm `>= 8` vẫn giảm từ `94,5% (433/458)` xuống `49,1% (225/458)` (`−45,4 điểm %`). Khi áp bộ trọng số `(1, 1, 1, 2, 2)`, recall có trọng số giảm từ `83,5% (7231/8658)` xuống `78,1% (6762/8658)` (`−5,4 điểm %`), lớn hơn rõ rệt so với mức giảm recall thường `−3,6 điểm %` (`83,4% → 79,8%`).
- **Điều đã học:** Không được tin vào một chỉ số gộp duy nhất (`−3,6 điểm %`) vì nó che lấp sự sụt giảm cục bộ rất nghiêm trọng ở `Class 5` và nhóm VRU; ngoài ra qua phản biện chéo ở T4, cần luôn kiểm tra lại ID track thực tế ở cả hai phía khi đối chiếu trên `error_triage.html` để tránh trích sai số hiệu track trong bằng chứng.
