# Báo cáo gửi đội mô hình — Nhóm TVA

Một trang. Chỉ ghi số tổng hợp; không dán ảnh, nhãn hay số liệu từng hộp của dữ liệu VinFast.

## Kết luận ngắn (2 câu)

…

## Suy giảm recall và phân loại nguyên nhân

Recall gộp v1 = … (TP / số hộp nhãn), v2 = … (TP / số hộp nhãn). Chênh lệch = … điểm phần trăm.

| Nguyên nhân | Số episode trong mẫu v2 | Số đã phân loại dùng làm mẫu số |
| --- | --- | --- |
| MDL | | |
| LBL | | |
| SNS | | |
| PRC | | |

Nếu ước lượng phần chênh lệch recall theo nguyên nhân, ghi cách so cùng hộp và frame giữa hai bản, cách xử lý mẫu ưu tiên loại lỗi và giả định còn lại. Ghi “chưa đủ chứng cứ để quy phần chênh lệch” khi dữ liệu chỉ hỗ trợ mô tả mẫu v2.

## Căn cứ sửa nhãn

Tổng cộng **30/30 thao tác** trong `ket-qua/fixes.csv` (kiểm định `checkFixRows` đạt `0` lỗi, thực hiện hoàn toàn dựa trên `labels.csv`, `support.csv`, `ego.json` và đám mây điểm BEV; **tuyệt đối không đối chiếu hay sửa theo dự đoán `v2`**):

- **Dòng #1–#4 (`split`, 4 thao tác, 38 frame liên quan):** Tách các track nhãn có bước nhảy động học bất thường trên 3 frame liên tiếp không qua khoảng đứt (sai số ngoại suy vận tốc hằng `> 8–12 m/frame` kèm nhảy kích thước `> 1,3x`, lật hướng `> 60°` hoặc đổi class).
- **Dòng #5–#11 (`merge`, 7 thao tác, 116 frame liên quan):** Gộp các cặp track nhãn bị đứt đoạn qua `1–2` frame không có khoảng đứt dữ liệu khi cùng class, biên có `>= 8` điểm LiDAR, sai số vị trí ngoại suy `< 1,0 m`, tỉ lệ kích thước `< 1,15` và lệch hướng `< 25°`.
- **Dòng #12–#19 (`set_class`, 8 thao tác, 65 frame liên quan):** Chuẩn hóa class cho các track đủ điểm (`>= 10` điểm LiDAR) bị đổi class nội bộ qua nhiều frame hoặc lệch hẳn so với kích thước vật lý thực đo của class trên LiDAR.
- **Dòng #20–#30 (`set_size`, 11 thao tác, 58 frame lỗi kích thước):** Chuẩn hóa `(l, w, h)` bằng trung vị thực đo từ chính các frame có `>= 8` điểm LiDAR của track đó cho các track bị trôi/nhảy kích thước nội bộ (`>= 2` frame lệch `>= 1,50x` hoặc `>= 3` frame lệch `>= 1,35x`).
- **Quyết định bảo thủ với các hộp `0` điểm LiDAR:** Không dùng `delete_label` khi chưa chứng minh tia LiDAR quét xuyên qua không vật cản, nhằm tránh xóa nhầm xe thật bị che khuất (`SNS`, đã ghi nhận 8 ca trong mẫu T4).
- **Chất lượng nhãn khôi phục:** `[Chờ kết quả tổng hợp coach trả sau khi nộp tag fixes-d28 ở phút 110]`.

## Phát hiện

| # | Nguyên nhân gốc | Bằng chứng (số) | Khuyến nghị | Ưu tiên |
| --- | --- | --- | --- | --- |
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

## Recall có trọng số theo class

Ghi trọng số dương của từng class nhãn và lý do chọn. Dùng cùng bộ trọng số cho v1 và v2.

| Phiên bản | Tổng trọng số hộp nhãn đã khớp | Tổng trọng số mọi hộp nhãn | Recall có trọng số |
| --- | --- | --- | --- |
| v1 | | | |
| v2 | | | |

So với recall thường, mức chênh lệch v1 → v2 thay đổi thế nào? Báo IDSW riêng theo số lần đổi ID.

## Quyết định: Release / Hold / Rework — điều kiện: …

Chi tiết trong `ket-qua/decision.md`.
