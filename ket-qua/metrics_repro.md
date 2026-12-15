# Tái lập số liệu — Nhóm TVA

Lệnh đã chạy (dán nguyên văn):

```
python -m evalkit --metrics all --v1
python -m evalkit --metrics all
python -m evalkit --metrics all --v1 --iou 0.5
python -m evalkit --metrics all --iou 0.5
python -m evalkit --metrics all --v1 --consecutive-idsw
python -m evalkit --metrics all --consecutive-idsw
```

## Gộp 5 sequence

| Chỉ số | Bản | Đội mô hình công bố | Nhóm đo | Chênh lệch | Tử số / mẫu số | Giải thích chênh lệch |
| --- | --- | --- | --- | --- | --- | --- |
| Recall | v1 | 83,4% | 83,4% (83,38%) | 0,0 điểm % | 5683 / 6816 | Khớp hoàn toàn với công bố (cùng giao thức mặc định) |
| Recall | v2 | 79,8% | 79,8% (79,78%) | 0,0 điểm % | 5438 / 6816 | Khớp hoàn toàn (v2 giảm 3,6 điểm %, mất 245 TP so với v1) |
| Precision | v1 | 96,8% | 96,8% (96,83%) | 0,0 điểm % | 5683 / 5869 | Khớp hoàn toàn (186 FP) |
| Precision | v2 | 95,9% | 95,9% (95,86%) | 0,0 điểm % | 5438 / 5673 | Khớp hoàn toàn (235 FP; giảm 1,0 điểm % so với v1) |
| IDSW | v1 | 49 | 49 | 0 | 49 sự kiện | Khớp hoàn toàn (đếm trên từng track nhãn khi `pred_id` lần khớp hiện tại khác lần khớp gần nhất trước đó, không yêu cầu frame liền kề) |
| IDSW | v2 | 94 | 94 | 0 | 94 sự kiện | Khớp hoàn toàn (cách đếm như trên; v2 tăng +45 sự kiện, gần gấp đôi v1) |
| Frag | v1 | 207 | 207 | 0 | 207 sự kiện | Khớp hoàn toàn (tổng `max(0, số đoạn khớp liên tiếp - 1)` trên từng track nhãn) |
| Frag | v2 | 225 | 225 | 0 | 225 sự kiện | Khớp hoàn toàn (cách đếm như trên; v2 tăng +18 sự kiện so với v1) |

Recall = TP / số hộp nhãn. Precision = TP / số hộp dự đoán. IDSW và Frag là số đếm sự kiện, ghi số đếm và cách đếm vào cột bằng chứng.

## Theo sequence (v1)

| Sequence | Số hộp nhãn | Số hộp dự đoán | TP | Recall | Precision | IDSW | Frag |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: |
| sequence_01 | 1662 | 1450 | 1431 | 86,1% (1431/1662) | 98,7% (1431/1450) | 18 | 57 |
| sequence_02 | 1079 | 987 | 987 | 91,5% (987/1079) | 100,0% (987/987) | 0 | 26 |
| sequence_03 | 1155 | 1006 | 869 | 75,2% (869/1155) | 86,4% (869/1006) | 12 | 33 |
| sequence_04 | 1422 | 1125 | 1110 | 78,1% (1110/1422) | 98,7% (1110/1125) | 10 | 50 |
| sequence_05 | 1498 | 1301 | 1286 | 85,8% (1286/1498) | 98,8% (1286/1301) | 9 | 41 |
| **GỘP** | **6816** | **5869** | **5683** | **83,4% (5683/6816)** | **96,8% (5683/5869)** | **49** | **207** |

## Theo sequence (v2)

| Sequence | Số hộp nhãn | Số hộp dự đoán | TP | Recall | Precision | IDSW | Frag |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: |
| sequence_01 | 1662 | 1378 | 1350 | 81,2% (1350/1662) | 98,0% (1350/1378) | 25 | 62 |
| sequence_02 | 1079 | 941 | 931 | 86,3% (931/1079) | 98,9% (931/941) | 11 | 32 |
| sequence_03 | 1155 | 969 | 825 | 71,4% (825/1155) | 85,1% (825/969) | 22 | 34 |
| sequence_04 | 1422 | 1099 | 1071 | 75,3% (1071/1422) | 97,5% (1071/1099) | 20 | 54 |
| sequence_05 | 1498 | 1286 | 1261 | 84,2% (1261/1498) | 98,1% (1261/1286) | 16 | 43 |
| **GỘP** | **6816** | **5673** | **5438** | **79,8% (5438/6816)** | **95,9% (5438/5673)** | **94** | **225** |

## Giao thức đã kiểm

- Ngưỡng IoU: BEV IoU >= 0,3 (chỉ xét mặt phẳng x–y, bỏ qua z và h).
- Cách khớp: Tham lam (greedy) theo từng frame, ưu tiên cặp hộp có BEV IoU cao nhất trước; nếu hòa thì theo chỉ số dòng nhãn rồi dòng dự đoán.
- Có xét class không: Không (`class_agnostic = true`) — hộp dự đoán lệch class vẫn được tính vào TP nếu đạt BEV IoU >= 0,3 (cần kiểm tra lỗi `cls` riêng ở bước phân loại episode T4).
- Cách gộp sequence: Cộng dồn tử số và mẫu số qua cả 5 sequence rồi mới chia (micro-average / pooled). Nếu tính trung bình cộng 5 sequence không trọng số (macro-average) sẽ ra Recall v1 = 83,34% và v2 = 79,69% (lệch nhẹ so với số gộp 83,38% và 79,78%).
- Phép thử độ nhạy giao thức (không có chênh lệch với số công bố, dùng để kiểm tra độ nhạy):
  - Đổi `--iou 0.5`: Recall v1 giảm còn 82,1% (`5598/6816`), v2 còn 78,6% (`5359/6816`); Precision v1 = 95,4% (`5598/5869`), v2 = 94,5% (`5359/5673`); IDSW `48 -> 92`; Frag `221 -> 233`. Mức suy giảm recall v1 -> v2 vẫn giữ gần như nguyên vẹn (-3,5 điểm % so với -3,6 điểm %).
  - Bật `--consecutive-idsw` (chỉ đếm đổi ID khi lần khớp trước ở frame liền kề): IDSW giảm mạnh còn 27 (v1) và 51 (v2), cho thấy gần một nửa số lần đổi ID (`22/49` ở v1 và `43/94` ở v2) xảy ra sau khi track bị đứt/bỏ sót ít nhất 1 frame.
- Nhận xét nhanh theo sequence dẫn sang T3 (Cắt lát):
  - Cả 5 sequence đều giảm recall và tăng IDSW từ v1 sang v2; giảm recall mạnh nhất ở `sequence_02` (-5,2 điểm %, IDSW từ 0 lên 11) và `sequence_01` (-4,9 điểm %, mất 81 TP).
  - `sequence_03` có recall và precision thấp nhất ở cả hai bản (`75,2% / 86,4%` ở v1 và `71,4% / 85,1%` ở v2) — dấu hiệu nổi bật cần ưu tiên kiểm tra khả năng lỗi nhãn (`LBL`), cảm biến (`SNS`) hoặc quy trình (`PRC`) ở T3–T4.
