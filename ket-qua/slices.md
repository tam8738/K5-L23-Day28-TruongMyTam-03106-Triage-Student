# Cắt lát — Nhóm TVA

Quy ước lọc thống nhất cho cả `v1` và `v2`: dùng tập hộp nhãn qua cả 5 sequence (`n = 6816`), ngưỡng khớp `BEV IoU >= 0,3` (tham lam, không xét class). Một hộp nhãn tính vào tử số khi `lab_match >= 0`. Mọi ô đều ghi `tỉ lệ% (a/b)`. Tất cả các lát dưới đây đều có mẫu số `>= 30` (nhỏ nhất là `n = 64`).

## Bảng cắt lát tổng hợp

| Lát | Định nghĩa | Recall v1 (a/b) | Recall v2 (a/b) | Chênh lệch | Nhận xét |
| --- | --- | --- | --- | --- | --- |
| Khoảng cách `0–10 m` | khoảng cách BEV `hypot(x, y)` từ tâm hộp nhãn tới xe ego `< 10 m` | `92,3% (492/533)` | `91,2% (486/533)` | `-1,1 điểm %` | Cao và ổn định ở cả hai bản |
| Khoảng cách `10–20 m` | `10 <= dist < 20 m` | `89,2% (1044/1171)` | `80,8% (946/1171)` | `-8,4 điểm %` | Tụt mạnh nhất theo cự ly (mất 98 TP ở vùng gần–trung bình) |
| Khoảng cách `20–30 m` | `20 <= dist < 30 m` | `84,8% (1077/1270)` | `79,1% (1004/1270)` | `-5,7 điểm %` | Suy giảm rõ (-73 TP) |
| Khoảng cách `30–50 m` | `30 <= dist < 50 m` | `83,2% (1985/2386)` | `80,4% (1919/2386)` | `-2,8 điểm %` | Giảm vừa (-66 TP) |
| Khoảng cách `>= 50 m` | `dist >= 50 m` | `74,5% (1085/1456)` | `74,4% (1083/1456)` | `-0,1 điểm %` | Thấp tương đương ở cả hai bản (tín hiệu cảm biến ở xa) |
| Class `1` | `labels.cls == 1` | `82,8% (3808/4597)` | `82,4% (3787/4597)` | `-0,5 điểm %` | Gần như không đổi |
| Class `2` | `labels.cls == 2` | `91,0% (202/222)` | `91,0% (202/222)` | `0,0 điểm %` | Không đổi |
| Class `3` | `labels.cls == 3` | `80,6% (125/155)` | `80,6% (125/155)` | `0,0 điểm %` | Không đổi |
| Class `4` | `labels.cls == 4` | `83,9% (1107/1320)` | `82,8% (1093/1320)` | `-1,1 điểm %` | Giảm nhẹ |
| **Class `5`** | `labels.cls == 5` | `84,5% (441/522)` | `44,3% (231/522)` | **`-40,2 điểm %`** | **Sụt nghiêm trọng**, mất `210/245` TP (`85,7%` tổng suy giảm) |
| `< 8 điểm LiDAR` (gộp) | `n_points < 8` (`src=label` trong `support.csv`) | `8,2% (73/888)` | `8,0% (71/888)` | `-0,2 điểm %` | Rất thấp ở cả 2 bản (`815/1133 = 71,9%` tổng FN của v1) |
| `0 điểm LiDAR` | `n_points == 0` (`src=label`) | `7,1% (46/649)` | `6,9% (45/649)` | `-0,2 điểm %` | Hộp nhãn không có điểm LiDAR |
| `1–7 điểm LiDAR` | `1 <= n_points < 8` (`src=label`) | `11,3% (27/239)` | `10,9% (26/239)` | `-0,4 điểm %` | Điểm LiDAR rất thưa |
| `>= 8 điểm LiDAR` | `n_points >= 8` (`src=label`) | `94,6% (5610/5928)` | `90,5% (5367/5928)` | `-4,1 điểm %` | Chiếm `243/245` (`99,2%`) lượng TP bị mất của v2 |
| Gần khoảng đứt dữ liệu | `|frame - gap| <= 2` (`54/300` frame) | `88,5% (1127/1274)` | `84,8% (1080/1274)` | `-3,7 điểm %` | Tập trung `42/77` (`54,5%`) ep `fp` ở v1 và `40/94` (`42,6%`) ở v2 |
| Xa khoảng đứt dữ liệu | `|frame - gap| > 2` (gồm cả `sequence_01`) | `82,2% (4556/5542)` | `78,6% (4358/5542)` | `-3,6 điểm %` | Recall gộp bị kéo xuống bởi đoạn frame `22–30` của `sequence_03` |
| **Lát chéo: Class `5` & `>= 8` điểm** *(tự chọn)* | `cls == 5` và `n_points >= 8` | `94,5% (433/458)` | `49,1% (225/458)` | **`-45,4 điểm %`** | Bác bỏ giả thuyết thiếu điểm LiDAR cho sụt giảm Class `5` |
| **Lát chéo: Class `1–4` & `>= 8` điểm** *(tự chọn)* | `cls != 5` và `n_points >= 8` | `94,6% (5177/5470)` | `94,0% (5142/5470)` | `-0,6 điểm %` | v2 gần như giữ nguyên hiệu năng trên các class khác khi đủ điểm |
| Class `5` & `< 8` điểm *(tự chọn)* | `cls == 5` và `n_points < 8` | `12,5% (8/64)` | `9,4% (6/64)` | `-3,1 điểm %` | Thấp ở cả hai bản |
| Xe lớn (`l >= 5,5 m`) *(tự chọn)* | chiều dài hộp nhãn `l >= 5,5 m` | `85,7% (263/307)` | `85,7% (263/307)` | `0,0 điểm %` | IDSW tăng từ `0` (v1) lên `3` (v2); không thấy cải thiện như tuyên bố |

## Lát nào suy giảm nhiều nhất từ v1 sang v2?

- **Lát suy giảm mạnh nhất và làm thay đổi kết luận:** **Class `5`** giảm **`-40,2 điểm %`** (`84,5% -> 44,3%`, mất `210` trong tổng số `245` TP bị mất toàn cục, tức **`85,7%`**). Khi lọc thêm điều kiện đủ điểm LiDAR (**`Class 5 & >= 8 điểm`**), recall sụp từ `94,5% (433/458)` xuống `49,1% (225/458)` (**`-45,4 điểm %`**), trong khi `Class 1–4 & >= 8 điểm` hầu như không đổi (`94,6% -> 94,0%`).
- Sự sụt giảm ở Class `5` lặp lại trên **cả 5 sequence** (không phải dị thường một cảnh): `sequence_01` (`87,4% -> 39,1%`, `-48,3 điểm %`), `sequence_02` (`88,9% -> 41,7%`, `-47,2 điểm %`), `sequence_04` (`80,8% -> 38,4%`, `-42,5 điểm %`), `sequence_03` (`74,5% -> 36,2%`, `-38,3 điểm %`), và `sequence_05` (`87,5% -> 67,7%`, `-19,8 điểm %`).
- **Tác động tới kết luận đánh giá:** Thẻ báo cáo của đội mô hình chỉ nêu *"v2 giảm nhẹ recall (-3,6 điểm %) nhưng ổn định hơn ở xe lớn"*. Số liệu cắt lát bác bỏ cả hai ý:
  1. Mức giảm không trải đều mà là **hỏng nặng cục bộ ở Class `5`** (`MDL`), lại rơi nhiều vào vùng gần–trung bình (`10–20 m`: `-8,4 điểm %`; `20–30 m`: `-5,7 điểm %`) có mật độ điểm cao (`>= 8 điểm`).
  2. Trên lát xe lớn (`l >= 5,5 m`), recall không cải thiện (`85,7% -> 85,7%`) trong khi IDSW tăng từ `0` lên `3`.

## Lát nào có recall thấp ở cả hai bản (khả năng không phải do mô hình)?

- **`< 8 điểm LiDAR` (`8,2%` v1 vs `8,0%` v2):** Chiếm `815/1133` (`71,9%`) tổng số hộp bỏ sót của v1, đặc biệt `649` hộp có **0 điểm LiDAR** (`7,1%` v1 vs `6,9%` v2). Tập trung nhiều nhất ở `sequence_04` (`282` hộp, recall `8,9%`) và `sequence_03` (`245` hộp, recall `5,3%`). Đây là dấu hiệu rõ của giới hạn cảm biến / bị che khuất (`SNS`) hoặc hộp nhãn tồn tại ở nơi không có điểm LiDAR (`LBL`).
- **Khoảng cách `>= 50 m` (`74,5%` v1 vs `74,4%` v2):** Chênh lệch giữa hai bản gần như bằng `0`, phản ánh giới hạn mật độ tia LiDAR ở tầm xa (`SNS`).
- **Đoạn `sequence_03` frame `22–30` (`7,6% (9/118)` ở cả v1 và v2):** Suy giảm đồng thời và giống hệt nhau ở cả hai phiên bản, chỉ ra sự cố dữ liệu/quy trình (`PRC`) hoặc nhãn (`LBL`) thay vì hồi quy của v2.

## Phân tích theo vị trí trong sequence và khoảng đứt dữ liệu

### 1. Theo vị trí thời gian trong sequence (gộp 5 sequence)

| Phân đoạn frame | Recall v1 (a/b) | Recall v2 (a/b) | Chênh lệch | Nhận xét theo thời gian |
| --- | --- | --- | --- | --- |
| `0–14` | `88,7% (1837/2070)` | `84,5% (1750/2070)` | `-4,2 điểm %` | Cao nhất ở v1 nhưng v2 đã bắt đầu tụt |
| `15–29` | `82,1% (1742/2121)` | `77,4% (1641/2121)` | `-4,8 điểm %` | **Giảm mạnh nhất** giữa hai bản (`sequence_01` giảm `-9,1 điểm %`; `sequence_03` rơi xuống `69,9% / 64,0%` kèm `126` / `121` FP) |
| `30–44` | `82,7% (1038/1255)` | `80,6% (1011/1255)` | `-2,2 điểm %` | `sequence_03` thấp nhất (`61,3% / 57,7%`) |
| `45–59` | `77,8% (1066/1370)` | `75,6% (1036/1370)` | `-2,2 điểm %` | Thấp ở cả hai bản; nổi bật là `sequence_05` tụt xuống `56,2% (86/153)` ở v1 và `55,6% (85/153)` ở v2 |
| Khung biên (`0–2` hoặc `57–59`) | `91,2% (571/626)` | `86,6% (542/626)` | `-4,6 điểm %` | Không có hiện tượng sụt giảm đặc thù ở biên đầu/cuối sequence |

### 2. Theo khoảng đứt dữ liệu (`ego.gaps`)

Các khoảng đứt (`T[k] is None`) phân bố ở `4/5` sequence (`54/300 = 18,0%` tổng số frame nằm trong cửa sổ `|f - g| <= 2`):
- `sequence_01`: không có (`0/60` frame gần gap)
- `sequence_02`: `gaps = [28, 49, 52]` (`13/60` frame)
- `sequence_03`: `gaps = [5, 21]` (`10/60` frame)
- `sequence_04`: `gaps = [4, 7]` (`8/60` frame)
- `sequence_05`: `gaps = [3, 20, 26, 29, 36]` (`23/60` frame)

Khi gộp toàn bộ, recall ở cửa sổ `|f - g| <= 2` giảm `-3,7 điểm %` (`88,5% -> 84,8%`), gần tương đương ngoài cửa sổ (`-3,6 điểm %`). Tuy nhiên, tách theo từng sequence và loại lỗi cho thấy hai phát hiện quan trọng:

1. **Bất thường nghiêm trọng ngay sau khoảng đứt `frame 21` của `sequence_03` (`PRC` nghi ngờ mạnh):**
   - Trước và tại gap (`frame 0–21`): v1 đạt `93,9% (555/591)`, v2 đạt `87,8% (519/591)`, chỉ có `6` FP (v1) và `6` FP (v2).
   - Ngay sau gap (`frame 22–30`): **recall cả hai bản đồng loạt sụp xuống `7,6% (9/118)`**, đồng thời FP tăng vọt lên **`130` (v1) và `126` (v2)** (riêng 9 frame này chiếm `130/186 = 69,9%` tổng FP toàn tập của v1 và đẩy tỷ lệ episode `fp` gần gap lên `42/77 = 54,5%` ở v1).
   - Từ `frame 31–59`: recall hồi phục về `68,4% (305/446)` (v1) và `66,6% (297/446)` (v2), FP giảm còn `1` (v1) / `12` (v2).
   - Hiện tượng recall rơi về sát `0%` kèm bùng nổ `FP` đồng thời ở cả v1 và v2 ngay sau `gap = 21` cần kiểm tra trên BEV và đồ thị ở T4 để xác nhận lệch frame / lỗi ghép dữ liệu (`PRC`).

2. **Tăng IDSW ở v2 không chủ yếu do khoảng đứt dữ liệu:**
   - Số lần đổi ID trong cửa sổ `|f - g| <= 2` chỉ tăng nhẹ từ `7` (v1) lên `10` (v2) (`+3` sự kiện; riêng đổi ID băng qua đúng frame gap không đổi: `5 -> 5`).
   - Ngược lại, **xa khoảng đứt dữ liệu (`|f - g| > 2`)**, IDSW tăng gấp đôi từ `42` lên `84` (`+42` sự kiện, chiếm `93,3%` phần tăng thêm). Do đó nguyên nhân tăng IDSW của v2 chủ yếu nằm ở bộ theo dõi / phát hiện (`MDL`) hoặc lỗi nhãn trên track dài chứ không phải do khoảng đứt.
