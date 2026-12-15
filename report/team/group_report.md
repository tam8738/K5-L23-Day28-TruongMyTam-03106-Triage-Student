# Báo cáo gửi đội mô hình — Nhóm TVA

Một trang. Chỉ ghi số tổng hợp; không dán ảnh, nhãn hay số liệu từng hộp của dữ liệu VinFast.

## Kết luận ngắn (2 câu)

Phần recall giảm từ v1 sang v2 là do mô hình chứ không do nhãn. Trên cùng bộ nhãn và cùng frame, v2 bỏ sót 245 hộp mà v1 đã khớp, và không khớp thêm được hộp nào mà v1 bỏ sót; 210/245 hộp mất thuộc class 5. Lỗi nhãn, mất điểm LiDAR theo vùng và lệch frame có thật, nhưng chúng làm cả hai bản lỗi như nhau, nên không giải thích được phần chênh lệch. Ý "v2 ổn định hơn ở xe lớn" cũng không đúng: với hộp nhãn dài từ 5,5 m, recall giữ nguyên 85,7% (263/307) ở cả hai bản, còn IDSW tăng từ 0 lên 3.

## Suy giảm recall và phân loại nguyên nhân

Recall gộp v1 = 83,4% (5683 / 6816 hộp nhãn), v2 = 79,8% (5438 / 6816 hộp nhãn). Chênh lệch = −3,6 điểm phần trăm, đúng với số đội mô hình công bố. Kết luận giữ nguyên khi đổi ngưỡng: với IoU 0,5, v1 = 82,1% (5598/6816) và v2 = 78,6% (5359/6816).

| Nguyên nhân | Số episode trong mẫu v2 | Số đã phân loại dùng làm mẫu số |
| --- | --- | --- |
| MDL | 19 | 40 |
| LBL | 6 | 40 |
| SNS | 13 | 40 |
| PRC | 2 | 40 |

**Cách quy phần chênh lệch recall.** Nhóm so từng hộp nhãn ở cùng frame giữa hai bản, vì nhãn và dữ liệu của v1 và v2 giống hệt nhau. Có 245 hộp được v1 khớp mà v2 không khớp, và 0 hộp theo chiều ngược lại. Như vậy 245 = 5683 − 5438, tức toàn bộ phần chênh lệch TP. Trong 245 hộp này, 210 là class 5, 21 là class 1 và 14 là class 4. Trung vị là 50 điểm LiDAR, chỉ 2/245 hộp có dưới 8 điểm, và trung vị khoảng cách là 22 m. Đây là những hộp dễ thấy, nên không phải lỗi cảm biến. Một lỗi nhãn làm sai cả hai bản như nhau, nên không tạo ra chênh lệch giữa hai bản.

**Giới hạn.** Cách so này chỉ quy phần *chênh lệch* v1 → v2. Nó không cho biết bao nhiêu phần trong 1133 hộp mà cả hai bản cùng bỏ sót là do nhãn, cảm biến hay quy trình. Mẫu 40 ưu tiên loại id/cls/yaw/size (24/40), nên tỉ lệ nguyên nhân trong mẫu không đại diện cho toàn bộ 1009 episode của v2.

## Căn cứ sửa nhãn

Tổng cộng **30/30 thao tác** trong `ket-qua/fixes.csv` (đã chốt và nộp ở tag `fixes-d28`; kiểm định `checkFixRows` đạt `0` lỗi, thực hiện hoàn toàn dựa trên `labels.csv`, `support.csv`, `ego.json` và đám mây điểm BEV; **tuyệt đối không đối chiếu hay sửa theo dự đoán `v2`**):

- **Dòng #1–#4 (`split`, 4 thao tác, 38 frame liên quan):** Tách các track nhãn có bước nhảy động học bất thường trên 3 frame liên tiếp không qua khoảng đứt (sai số ngoại suy vận tốc hằng `> 8–12 m/frame` kèm nhảy kích thước `> 1,3x`, lật hướng `> 60°` hoặc đổi class).
- **Dòng #5–#11 (`merge`, 7 thao tác, 116 frame liên quan):** Gộp các cặp track nhãn bị đứt đoạn qua `1–2` frame không có khoảng đứt dữ liệu khi cùng class, biên có `>= 8` điểm LiDAR, sai số vị trí ngoại suy `< 1,0 m`, tỉ lệ kích thước `< 1,15` và lệch hướng `< 25°`.
- **Dòng #12–#19 (`set_class`, 8 thao tác, 65 frame liên quan):** Chuẩn hóa class cho các track đủ điểm (`>= 10` điểm LiDAR) bị đổi class nội bộ qua nhiều frame hoặc lệch hẳn so với kích thước vật lý thực đo của class trên LiDAR.
- **Dòng #20–#30 (`set_size`, 11 thao tác, 58 frame lỗi kích thước):** Chuẩn hóa `(l, w, h)` bằng trung vị thực đo từ chính các frame có `>= 8` điểm LiDAR của track đó cho các track bị trôi/nhảy kích thước nội bộ (`>= 2` frame lệch `>= 1,50x` hoặc `>= 3` frame lệch `>= 1,35x`).
- **Quyết định bảo thủ với các hộp `0` điểm LiDAR & các ca trùng ngoài 30 thao tác:** Không dùng `delete_label` cho các hộp `0` điểm khi chưa chứng minh tia LiDAR quét xuyên qua không vật cản, nhằm tránh xóa nhầm xe thật bị che khuất (`SNS`); các ca nhãn chồng lấn (`IoU > 0,8`) nằm ngoài hạn mức 30 thao tác được chuyển thành khuyến nghị kiểm tra tự động trước khi đóng job (Phát hiện #6).
- **Giới hạn đã nhận ra sau khi nộp (không sửa được vì `fixes.csv` chỉ nộp một lần):**
  - 3/4 thao tác `split` (track 1243 và 1267 ở frame 23, track 1297 ở frame 31) nằm ở ranh giới đoạn nhãn lệch 1 frame của sequence_03 (frame 22–30). Bước nhảy ở đây có thể do lệch frame (PRC) chứ không do lỗi ID. Công cụ `label_qc.py` cũng đánh dấu 2 trong số đó là cảnh báo `frame_shift`, và khuyên kiểm quy trình trước khi tách.
  - Hai thao tác `merge` ở sequence_01 (1339 với 1404, 1350 với 1385) nối các track nằm trên cùng một vật đứng yên. Các cặp nhãn trùng ở đây (IoU 0,88–0,96) vẫn còn sau khi gộp.
  - Hai lỗi nhãn đã gán LBL trong `triage.json` chưa có thao tác sửa: class sai của L1199 (sequence_05) và nhãn trùng 1 frame L1459 (sequence_05).
- **Chất lượng nhãn khôi phục:** `[Chờ kết quả tổng hợp coach trả sau khi nộp tag fixes-d28 ở phút 110]`.

## Phát hiện

| # | Nguyên nhân gốc | Bằng chứng (số) | Khuyến nghị | Ưu tiên |
| --- | --- | --- | --- | --- |
| 1 | MDL: v2 suy giảm trên class 5 | Recall class 5: v1 84,5% (441/522), v2 44,3% (231/522). Các class 1–4 giảm không quá 1,1 điểm. 210/245 hộp mất thuộc class 5. Với hộp class 5 có từ 8 điểm trở lên, recall vẫn giảm từ 94,5% (433/458) xuống 49,1% (225/458), nên đây không phải do thiếu điểm. Mức giảm lặp lại ở cả 5 sequence | Kiểm lại dữ liệu huấn luyện và ngưỡng score của class 5 trong v2, và thêm recall theo class vào thẻ phát hành | Cao |
| 2 | MDL: liên kết track của v2 kém hơn | IDSW tăng từ 49 lên 94 (đếm liền kề: 27 lên 51). Episode `id` tăng từ 55 lên 124. Trong mẫu có 4 lần v2 tráo ID giữa hai vật cách nhau 3,4–6,0 m mà v1 giữ đúng | So tham số liên kết và gating của tracker v2 với v1 | Cao |
| 3 | MDL: kích thước và hướng của v2 | Episode `size` tăng từ 6 lên 36 (30 episode mới đều ở class 3). Episode `yaw` tăng từ 5 lên 13 (7 episode mới ở class 4) | Kiểm đầu hồi quy kích thước của class 3 và hướng của class 4 | Trung bình |
| 4 | SNS: mất điểm LiDAR theo cung góc | Có 4 đoạn mà một cung khoảng 120° gần như không có điểm (0–11 điểm mỗi 30°, so với khoảng 90–700 ở frame thường): sequence_01 frame 40–54, sequence_03 frame 38–50, sequence_04 frame 10–24, sequence_05 frame 38–52. Trong số 1133 hộp mà cả hai bản cùng bỏ sót, 603 hộp có 0 điểm | Gắn cờ các frame này trong đánh giá, và báo đội cảm biến kiểm tra | Trung bình |
| 5 | PRC: nhãn lệch 1 frame sau khoảng đứt | Ở sequence_03 frame 22–30, recall của cả hai bản chỉ còn 7,6% (9/118), và v1 có 130 FP. Ở frame 22, 31/35 hộp nhãn khớp dữ liệu của frame 23, chỉ 2/35 khớp frame 22 | Kiểm lại bước ghép nhãn với frame sau khoảng đứt, và loại đoạn này khỏi đánh giá đến khi sửa | Cao |
| 6 | LBL: nhãn trùng và class sai | Hai nhãn chồng nhau trên một vật (IoU 0,88–0,96), làm v1 và v2 cùng đổi ID | Thêm kiểm tra nhãn chồng (IoU > 0,8 cùng frame) trước khi đóng job | Trung bình |

## Recall có trọng số theo class

**Bộ trọng số dương theo class nhãn:** gán trọng số **`2`** cho `class 4` (xe hai bánh, trung vị `2,30 × 0,80 × 1,41 m`) và `class 5` (người đi bộ, trung vị `0,80 × 0,80 × 1,70 m`) vì đây là nhóm tham gia giao thông dễ tổn thương (VRU), bỏ sót gây rủi ro an toàn cao hơn; gán trọng số **`1`** cho các xe 4 bánh (`class 1–3`). Dùng cùng một bộ trọng số và cùng giao thức khớp (`BEV IoU >= 0,3`, tham lam, không xét class) cho cả `v1` và `v2`.

*(Chi tiết theo class: `class 1` khớp `3808/4597` ở `v1` và `3787/4597` ở `v2`; `class 2` khớp `202/222` ở cả hai; `class 3` khớp `125/155` ở cả hai; `class 4` khớp `1107/1320` ở `v1` và `1093/1320` ở `v2`; `class 5` khớp `441/522` ở `v1` và `231/522` ở `v2`.)*

| Phiên bản | Tổng trọng số hộp nhãn đã khớp | Tổng trọng số mọi hộp nhãn | Recall có trọng số |
| --- | ---: | ---: | --- |
| v1 | 7231 (`3808×1 + 202×1 + 125×1 + 1107×2 + 441×2`) | 8658 (`4597×1 + 222×1 + 155×1 + 1320×2 + 522×2`) | **83,5%** (`83,52%`) |
| v2 | 6762 (`3787×1 + 202×1 + 125×1 + 1093×2 + 231×2`) | 8658 | **78,1%** (`78,10%`) |

**So với recall thường:** mức chênh lệch `v1 → v2` nới rộng từ **`−3,6 điểm %`** (`83,4% → 79,8%`) thành **`−5,4 điểm %`** (`83,5% → 78,1%`, nặng gấp ~1,5 lần) do `210/245` hộp bị `v2` bỏ sót rơi vào `class 5` (trọng số `2`). **Báo IDSW riêng:** `v1 = 49`, `v2 = 94` lần đổi ID theo giao thức đội mô hình (tăng `+45` lần; đếm ở frame liền kề `--consecutive-idsw` là `27 → 51`).

## Quyết định: Rework mô hình v2 — điều kiện: recall class 5 của v2 không thấp hơn v1 quá 2 điểm phần trăm, và IDSW không cao hơn v1, đo bằng cùng giao thức

Chi tiết trong `ket-qua/decision.md`.
