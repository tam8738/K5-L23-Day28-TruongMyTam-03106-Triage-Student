# Báo cáo cá nhân · Day 28

- MSSV: `2A202603106`
- Họ và tên: Trương Mỹ Tâm
- Mã nhóm và vai trò: `TVA` — `P3 · Trưởng sửa nhãn` + `P5 · Điều phối & Git`

## Việc đã thực hiện

- **T1 · Thiết lập nhóm & điều phối Git:** Hoàn thiện bảng phân công 3 thành viên, mã nhóm `TVA` và khoảng episode T4 (`#1–14`, `#15–27`, `#28–40`) trong [TEAM.md](../../TEAM.md) (commit `3b4cdf1`, `affe94e`); kiểm tra quy tắc bảo mật không commit `student_pack/` hay ảnh BEV, giữ sạch danh sách tệp khi push kết quả T2–T3 (`3224e05`) và T4 (`a02b9b8`).
- **T4 · Rà soát mẫu phân loại:** Tham gia rà soát đoạn `#28–40` trên `error_triage.html` cho bản hợp nhất cuối cùng [ket-qua/triage.json](../../ket-qua/triage.json) (mẫu `40/40` episode khớp [ket-qua/sample40.json](../../ket-qua/sample40.json): `MDL: 19, SNS: 13, LBL: 6, PRC: 2`).
- **T5 · Sửa nhãn theo bằng chứng LiDAR:** Dẫn chặng T5, xây dựng và kiểm định `30/30` thao tác trong [ket-qua/fixes.csv](../../ket-qua/fixes.csv) (`4 split`, `7 merge`, `8 set_class`, `11 set_size`), hoàn toàn dựa trên dữ liệu nhãn, `support.csv` (`src=label`), chuyển động `ego.json` và điểm LiDAR BEV mà không đối chiếu dự đoán `v2`; đã nộp và push tag `fixes-d28` (`7c58c48`).
- **T6 · Phần đóng góp vào báo cáo nhóm & điều phối hồ sơ:** Điền mục *Căn cứ sửa nhãn* theo nhóm dòng thao tác `#1–#30` trong [report/team/group_report.md](group_report.md), kiểm tra hợp nhất nhánh từ đồng đội (`aeb2067`), rà soát danh sách tệp nộp T1–T6 theo `SUBMISSION.md` và chuẩn bị chốt tag `nop-d28`.

## Kiểm chứng và điều đã học

- **Kết quả kiểm chứng thực tế trên `error_triage.html` và số liệu T3:**
  - Khi kiểm tra trực quan BEV và đồ thị số điểm ở phần `#28`, phát hiện nhiều hộp nhãn đứng một mình có `0` điểm LiDAR kèm một số hộp dự đoán `v2` trùng vị trí (do tracker ngoại suy và `bev_points.js` giảm mẫu điểm hiển thị), không nằm gần khoảng đứt dữ liệu (`PRC` bị loại trừ). Đối chiếu với số liệu cắt lát trong [ket-qua/slices.md](../../ket-qua/slices.md), lát `< 8` điểm LiDAR (`n = 888`) có recall chỉ `8,2%` ở `v1` (`73/888`) và `8,0%` ở `v2` (`71/888`), riêng `0` điểm LiDAR (`n = 649`) chỉ đạt `7,1%` và `6,9%` — xác nhận phần lớn các trường hợp này là giới hạn cảm biến / che khuất (`SNS`), không phải nhãn ma để xóa bừa.
  - Với `ket-qua/fixes.csv`, đã kiểm chứng tuần tự toàn bộ `30` dòng qua đúng logic `checkFixRows` của `error_triage.html` (`0` dòng lỗi, `0` track chồng chéo, không có bất kỳ thao tác nào đọc tham số từ dự đoán `v2`).
- **Điều đã học:** Không được mặc định hộp nhãn `0` điểm LiDAR là lỗi nhãn (`LBL`) để dùng `delete_label` khi chưa kiểm tra che khuất tia LiDAR và lịch sử track ở các frame lân cận; đồng thời sửa nhãn bằng chứng thuần LiDAR giúp giữ tính độc lập của tập đánh giá, tránh làm méo kết quả đo mô hình.
