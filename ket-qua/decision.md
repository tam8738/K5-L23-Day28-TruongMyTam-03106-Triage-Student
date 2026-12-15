# Quyết định — Nhóm TVA

Release = đủ tốt để dùng tiếp; Hold = chưa đủ bằng chứng, nêu phép đo cần làm; Rework = lỗi đã xác nhận, nêu phần phải làm lại và ai làm.

| Đối tượng (bản mô hình / sequence) | Quyết định | Lý do (kèm số liệu) | Điều kiện / việc cần làm |
| --- | --- | --- | --- |
| Mô hình v2 | **Rework** | Recall gộp giảm từ 83,4% (5683/6816) xuống 79,8% (5438/6816). Trên cùng nhãn và cùng frame, v2 mất 245 hộp mà v1 đã khớp và không khớp thêm hộp nào; 210/245 hộp mất là class 5, trung vị 50 điểm LiDAR. Recall class 5 giảm từ 84,5% (441/522) xuống 44,3% (231/522). IDSW tăng từ 49 lên 94 | Đội mô hình sửa phần nhận diện class 5 và bước liên kết track. Cho phát hành lại khi, đo bằng cùng giao thức (BEV IoU 0,3, khớp tham lam, không xét class): recall class 5 không thấp hơn v1 quá 2 điểm, IDSW không cao hơn 49, và recall gộp không thấp hơn 83,4% |
| Mô hình v1 | Giữ dùng tạm | Là bản tốt hơn v2 trên cả 5 sequence: recall cao hơn 1,7–5,2 điểm ở từng sequence, IDSW 49 so với 94 | Dùng tiếp đến khi v2 sửa xong đạt các điều kiện ở dòng trên |
| Bộ nhãn sequence_01 và sequence_05 | **Rework** (một phần) | Có nhãn trùng trên cùng vật (IoU 0,88–0,96, cùng số điểm) và có class sai theo kích thước. Các lỗi này làm cả v1 lẫn v2 đổi ID | Trưởng sửa nhãn áp các thao tác trong `fixes.csv`. Đội nhãn thêm kiểm tra nhãn chồng (IoU > 0,8 trong cùng frame) trước khi đóng job |
| Dữ liệu sequence_03, frame 22–30 (sau khoảng đứt ở frame 21) | **Rework** quy trình | Nhãn lệch một frame so với dữ liệu: ở frame 22, có 31/35 hộp nhãn khớp dự đoán của frame 23, chỉ 2/35 khớp dự đoán của frame 22. Cả v1 lẫn v2 đều bỏ sót ở đây | Đội dữ liệu kiểm lại bước ghép nhãn với frame sau khoảng đứt. Loại các frame này khỏi đánh giá đến khi sửa xong |
| Các đoạn mất điểm LiDAR (sequence_01 frame 40–54, sequence_03 frame 38–50, sequence_04 frame 10–24, sequence_05 frame 38–52) | **Hold** | Một cung khoảng 120° gần như không có điểm (0–11 điểm mỗi 30°). Hộp trong cung bị cả hai bản bỏ sót như nhau | Đội cảm biến xác nhận đây là lỗi phần cứng hay lỗi xuất dữ liệu. Báo recall riêng cho phần frame không mất điểm |
