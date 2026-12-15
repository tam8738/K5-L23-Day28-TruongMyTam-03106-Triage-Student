# Báo cáo cá nhân · Day 28

- MSSV: 2A202603157
- Họ và tên: Trần Thị Ngọc Ánh
- Mã nhóm và vai trò: TVA · P2 Trưởng phân loại + P4 Trưởng báo cáo

## Việc đã thực hiện

- **T4 · Phân loại.** Lấy mẫu 40 episode cho mã TVA bằng `python -m evalkit --sample TVA` và ghi vào [ket-qua/sample40.json](../../ket-qua/sample40.json). Mẫu có 19 id, 12 miss, 4 fp, 3 cls, 1 size, 1 yaw, lấy trên tổng 1009 episode. Ánh phân loại 13 episode, từ mục 15 đến 27, trong [ket-qua/triage.json](../../ket-qua/triage.json): 6 MDL, 4 LBL, 3 SNS. Mỗi `evidence` có số đo và nói v1 có lỗi ở cùng chỗ hay không.
- **T4 · Phản biện chéo và hợp nhất.** Theo TEAM.md, Ánh phản biện phần của Việt (#1–14). Ánh hợp nhất `triage.json` 40/40: #1–14 và #28–40 lấy từ bản nhóm đã commit, #15–27 là phần của Ánh. Kiểm đủ 40/40 mục theo đúng thứ tự `sample40.json`, không trùng mã episode, và mỗi `evidence` đều có số. Ở #15–27, bản nhóm khác mã của Ánh tại 4 mục (#15, 20, 21, 23); Ánh giữ mã của mình. Sau phản biện, nhóm sửa bằng chứng #2, #9, #14 và đổi mã #2 (LBL → MDL), #13 (SNS → MDL), #14 (MDL → LBL). Kết quả cuối: 19 MDL, 13 SNS, 6 LBL, 2 PRC.
- **T6 · Báo cáo.** Ánh viết bản nháp [report/team/group_report.md](group_report.md) và [ket-qua/decision.md](../../ket-qua/decision.md), và soạn `ket-qua/present.pdf` gồm 5 slide chính cùng slide 6 cho phần nâng cao.

### Phản biện chéo phần của Việt (#1–14)

| # mẫu | Episode | Mã đã nộp | Mã Ánh đề xuất | Số đo chính |
| --- | --- | --- | --- | --- |
| 1 | 04-id-L1183-21 | SNS | SNS · đồng ý | Hộp có 0 điểm ở 5/5 frame (19–23) dù chỉ cách 16,7–23,5 m. Ở sequence_04 frame 10–24, cung phía sau (từ 90° qua 180° đến −150°) có 0–8 điểm mỗi 30°, trong khi các frame khác có khoảng 100–400. v1 có cùng episode |
| 5 | 04-id-L1239-21 | SNS | SNS · đồng ý | 0 điểm ở frame 19–24 (33–54 m), cùng cung mất điểm như mục 1. v1 có cùng episode |
| 7 | 04-id-L1239-25 | SNS | SNS · đồng ý | Track ra khỏi cung mất điểm ở frame 25 (140 điểm ở 31,4 m) sau 6 frame có 0 điểm. v1 cũng đổi ID ở đúng frame 25 |
| 10 | 02-id-L1120-6 | MDL | MDL · đồng ý | Hai vật class 4 cách nhau 4,6 m, v2 tráo ID ở frame 6 (50 điểm, 30,8 m). v1 giữ một ID suốt 14/14 frame |
| 12 | 03-id-L1262-46 | SNS | SNS · đồng ý | 0 điểm ở frame 38–50 dù chỉ cách 9,2–21,5 m. Cung −90° đến +30° có 0–11 điểm mỗi 30°. v1 có cùng episode |
| 13 | 02-id-L1103-5 | SNS | **MDL · đã sửa** | v2 bỏ sót ở frame 2–4 (12–23 điểm, 48–63 m) rồi bắt lại bằng ID mới. Nhưng **v1 khớp cả 3 frame** trên cùng dữ liệu, nên điểm thưa không đủ giải thích lỗi |

**Sai số trong bằng chứng ban đầu (đã sửa trong bản cuối của `triage.json`):**

- **#2 (02-id-P20026-3).** Bằng chứng ghi "L1114 kết thúc frame 2". Thực tế P20026 chuyển từ L1126 (frame 2) sang L1118 (frame 3–4). L1118 và L1126 là hai xe cùng làn, cách nhau 3,4 m, và nhãn của từng track liền mạch. v1 không đổi ID, nên đổi LBL thành MDL.
- **#9 (02-id-P20092-22).** Bằng chứng ghi "L1213 sang L1105". Thực tế P20092 khớp L1212 ở frame 12–21, rồi L1177 từ frame 22. Mã MDL giữ nguyên, vì v1 giữ hai ID riêng.
- **#14 (05-id-P20309-33).** Bằng chứng ghi "L1363 sang L1386". Thực tế ở frame 33, hai nhãn L1423 và L1427 tráo làn (mỗi nhãn nhảy khoảng 4 m sang ngang), trong khi mỗi xe vẫn chạy thẳng. v1 cũng đổi ID ở đây, nên đổi MDL thành LBL.
- **#15–27 trong bản nhóm** cũng nêu sai mã track ở #15 ("L1143/L1148") và #21 ("L1355/L1378"). Hai mục này đã được thay bằng phần của Ánh khi hợp nhất.

## Kiểm chứng và điều đã học

**Kết quả đã kiểm.** Phần recall giảm từ v1 sang v2 là do mô hình chứ không do nhãn. Ánh kiểm bằng cách so từng hộp nhãn ở cùng frame giữa hai bản. Có 245 hộp v1 khớp mà v2 không khớp, và 0 hộp theo chiều ngược lại. 245 đúng bằng 5683 − 5438, nên các hộp này giải thích toàn bộ phần TP giảm. Trong đó 210 hộp là class 5.

**Điều đã học.** Nhãn sai làm cả hai bản sai như nhau, nên không thể tạo ra chênh lệch giữa hai bản. Câu "v1 có lỗi ở cùng chỗ không" là phép đo tách MDL khỏi LBL, SNS và PRC nhanh nhất. Ví dụ, episode miss class 5 ở sequence_04 nằm sát khoảng đứt, nên nhìn như PRC. Nhưng v1 khớp đủ 3/3 frame trên cùng dữ liệu, nên giả thuyết PRC bị bác.

**Dùng công cụ AI.** Ánh dùng Claude để chạy evalkit và các script numpy trên gói, và để soạn bản nháp. Mọi con số trong `triage.json` và báo cáo đã được chạy lại bằng `python -m evalkit` và đối chiếu với `support.csv` và `bev_points.json`.
