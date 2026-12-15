"""Kiểm tính năng label_qc trên gói giả lập có lỗi cấy sẵn. Không cần student_pack.

Gói giả lập chỉ có labels.csv, support.csv và ego.json: không có tệp dự đoán nào, nên bài kiểm này
cũng chứng minh công cụ không đọc dự đoán của mô hình. Xe thu đứng yên (ego là phép đồng nhất),
các vật chạy 2 m/frame dọc trục x.
"""
import csv
import importlib.util
import json
import math
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("label_qc", HERE / "label_qc.py")
qc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qc)

N = 30
SIZE = (4.5, 1.9, 1.6)
BIG = (8.0, 2.5, 3.0)
V = 2.0   # m/frame


def _row(f, tid, x, y, size=SIZE, yaw=0.0, cls=1):
    return {"frame": f, "timestamp": 1000 * f, "track_id": tid, "x": x, "y": y, "z": 0.0,
            "l": size[0], "w": size[1], "h": size[2], "yaw": yaw, "cls": cls}


def run(tid, frames, y, x0=0.0, v=V, jump=None, **kw):
    """Một track chạy dọc x. jump = (frame, mét): từ frame đó trở đi dịch thêm một đoạn."""
    rows = []
    for f in frames:
        x = x0 + v * f + (jump[1] if jump and f >= jump[0] else 0.0)
        rows.append(_row(f, tid, x, y, **{k: (w(f) if callable(w) else w) for k, w in kw.items()}))
    return rows


def build_rows():
    rows = []
    rows += run(1, range(N), 10.0)                                                       # sạch
    rows += run(2, range(N), 20.0, size=lambda f: (7.0, 1.9, 1.6) if 5 <= f <= 7 else SIZE)  # kích thước trôi
    rows += run(3, range(N), 30.0, cls=lambda f: 2 if 3 <= f <= 8 else 1)                # class đổi trong track
    rows += run(4, range(N), 40.0, yaw=lambda f: math.pi if f == 10 else 0.0)            # hướng lật, vật đang chạy
    rows += run(5, range(0, 10), 50.0)                                                   # 5 và 6: một vật bị cắt,
    rows += run(6, range(11, 21), 50.0)                                                  # trống đúng 1 frame (frame 10)
    rows += run(7, range(0, 12), 60.0, jump=(6, 15.0),                                   # nhảy 15 m + kích thước gấp đôi
                size=lambda f: SIZE if f < 6 else (9.0, 3.8, 3.2))
    rows += [_row(f, 8, 0.0, -60.0) for f in range(10)]                                  # 8 và 9: trùng nhau 10 frame
    rows += [_row(f, 9, 0.05, -60.0) for f in range(10)]
    rows += run(10, range(0, 6), 80.0)                                                   # 10 và 11: chồng đúng 1 frame
    rows += run(11, range(5, 12), 80.0)
    rows += [_row(f, 12, 100.0, 0.0, yaw=math.pi if f == 10 else 0.0) for f in range(N)]  # đứng yên, hướng lật
    rows += run(13, range(0, 12), 120.0, jump=(6, 10.0))                                 # nhảy 10 m, không dấu hiệu kèm
    rows += run(14, range(0, 12), 140.0, jump=(6, 10.0), cls=lambda f: 1 if f < 6 else 2)  # nhảy 10 m kèm đổi class
    for tid, y in ((15, 160.0), (16, 180.0), (17, 200.0)):                               # 3 track nhảy cùng frame 8
        rows += run(tid, range(0, 14), y, jump=(8, 15.0))
    rows += [_row(f, 18, -100.0, 0.0, size=BIG, cls=2) for f in range(25)]               # class 2 chuẩn: xe lớn
    rows += [_row(f, 19, -130.0, 0.0, cls=2) for f in range(10)]                         # gán class 2 nhưng nhỏ như xe con
    rows += run(20, range(0, 10), -200.0, v=3.0)                                         # chạy 3 m/frame rồi dừng...
    rows += [_row(f, 21, 27.0, -200.0) for f in range(11, 21)]                           # ...track sau đứng nguyên chỗ cuối
    return rows


def write_pack(pack, rows):
    seq = pack / "sequence_01"
    seq.mkdir(exist_ok=True)
    with open(seq / "labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(seq / "support.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["src", "frame", "id", "n_points", "dist"])
        for r in rows:
            w.writerow(["label", r["frame"], r["track_id"], 40, 10.0])
    ego = {"timestamps_ms": [1000 * f for f in range(N)],
           "T": [None] + [[[1, 0, 0], [0, 1, 0]] for _ in range(N - 1)]}
    (seq / "ego.json").write_text(json.dumps(ego), encoding="utf-8")


@pytest.fixture()
def pack(tmp_path):
    write_pack(tmp_path, build_rows())
    return tmp_path


def flags_of(pack):
    return qc.run_checks(qc.load_labels("sequence_01", pack))


def by(flags, check):
    return {f["track"]: f for f in flags if f["check"] == check}


def test_clean_track_has_no_flag(pack):
    assert [f for f in flags_of(pack) if f["track"] == 1] == []


def test_size_drift_proposes_median_size(pack):
    f = by(flags_of(pack), "size_drift")
    assert f[2]["fix"] == ("set_size", 2, 4.5, 1.9, 1.6)


def test_class_flip_inside_track_proposes_majority_class(pack):
    f = by(flags_of(pack), "class_flip")
    assert f[3]["fix"] == ("set_class", 3, 1)


def test_class_flip_by_measured_size(pack):
    f = by(flags_of(pack), "class_flip")
    assert f[19]["fix"] == ("set_class", 19, 1)     # gán class 2 nhưng kích thước đúng class 1
    assert 18 not in f                              # track class 2 đúng kích thước chuẩn của class 2


def test_class_medians_pool_only_classes_with_enough_boxes(pack):
    med = qc.class_medians([qc.load_labels("sequence_01", pack)])
    assert set(med) == {1, 2}
    assert tuple(med[2]) == BIG


def test_yaw_flip_needs_motion_evidence(pack):
    f = by(flags_of(pack), "yaw_flip")
    assert f[4]["frames"] == 2 and f[4]["fix"][2] == 10   # lật vào ở frame 10 và lật ra ở frame 11
    assert 12 not in f                                    # vật đứng yên: không có chứng cứ chuyển động


def test_heading_stats_mostly_aligned_with_motion(pack):
    same, anti, total = qc.heading_stats(qc.load_labels("sequence_01", pack))
    assert total > 100 and same > 0.9 * total and 0 < anti < 0.05 * total   # chỉ vài frame lật (track 4, 14)


def test_merge_pair_across_one_empty_frame(pack):
    f = by(flags_of(pack), "merge")
    assert f[5]["fix"] == ("merge", 5, 6)
    assert "qua 1 frame trống" in f[5]["note"] and "ngoại suy" in f[5]["note"]


def test_merge_pair_overlapping_one_frame_is_not_a_duplicate(pack):
    flags = flags_of(pack)
    assert by(flags, "merge")[10]["fix"] == ("merge", 10, 11)
    assert "chồng 1 frame" in by(flags, "merge")[10]["note"]
    assert 10 not in by(flags, "duplicate")               # chồng đúng 1 frame là chỗ bàn giao, không phải nhãn kép


def test_merge_accepts_stationary_continuation_with_warning(pack):
    m = by(flags_of(pack), "merge")[20]
    assert m["fix"] == ("merge", 20, 21)
    assert "đứng nguyên" in m["note"] and "kiểm BEV" in m["note"]


def test_merge_rejected_when_far_apart(pack):
    rows = build_rows()
    for r in rows:
        if r["track_id"] == 6:
            r["y"] += 10.0
    write_pack(pack, rows)
    assert 5 not in by(flags_of(pack), "merge")


def test_split_alone_above_12m_and_with_evidence_between_8_and_12(pack):
    f = by(flags_of(pack), "split")
    assert f[7]["fix"] == ("split", 7, 6) and "kèm" not in f[7]["note"]   # 15 m: tự đủ
    assert f[14]["fix"] == ("split", 14, 6) and "kèm đổi" in f[14]["note"]  # 10 m kèm đổi class
    assert 13 not in f                                                      # 10 m, không dấu hiệu nào khác


def test_simultaneous_jumps_become_one_frame_shift_alert(pack):
    flags = flags_of(pack)
    alerts = [f for f in flags if f["check"] == "frame_shift"]
    assert len(alerts) == 1 and alerts[0]["frames"] == 3 and alerts[0]["frame"] == 8
    assert {t for t, _ in alerts[0]["members"]} == {15, 16, 17}
    assert not {15, 16, 17} & set(by(flags, "split"))                       # không tách oan từng track


def test_duplicate_pair(pack):
    f = by(flags_of(pack), "duplicate")
    assert f[8]["fix"] == ("delete_label", 8, 9) and f[8]["frames"] == 10


def test_ego_gap_blocks_merge(pack):
    # khoảng đứt ở frame 10 (T[10] = null): không được ngoại suy xuyên qua
    p = pack / "sequence_01" / "ego.json"
    ego = json.loads(p.read_text(encoding="utf-8"))
    ego["T"][10] = None
    p.write_text(json.dumps(ego), encoding="utf-8")
    assert 5 not in by(flags_of(pack), "merge")


def test_compare_counts_exact_hits_against_fixes(pack, tmp_path):
    fixes = tmp_path / "fixes.csv"
    fixes.write_text(
        "op,seq,track,a1,a2,a3,a4\n"
        "set_size,sequence_01,2,4.5,1.9,1.6,\n"
        "set_class,sequence_01,3,1,,,\n"
        "merge,sequence_01,5,6,,,\n"
        "merge,sequence_01,5,10,,,\n"          # sai cặp: track 5 không nối với 10
        "split,sequence_01,7,6,,,\n"
        "split,sequence_01,15,8,,,\n"          # nằm trong cảnh báo frame_shift
        "set_size,sequence_01,1,4.5,1.9,1.6,\n", encoding="utf-8")   # track sạch, không có cờ
    r = qc.compare(flags_of(pack), fixes)
    assert (r["found"], r["total"], r["in_alert"]) == (4, 7, 1)
    assert r["by_op"]["merge"] == [1, 2] and r["by_op"]["split"] == [1, 2] and r["by_op"]["set_size"] == [1, 2]
    assert r["flagged_tracks"] > r["outside"] > 0


def test_cli_writes_fixes_csv_and_summary(pack, tmp_path, capsys):
    out = tmp_path / "goi_y.csv"
    qc.main(["--seq", "sequence_01", "--pack", str(pack), "--csv", str(out)])
    text = capsys.readouterr().out
    assert "TỔNG" in text and "cờ trên 1 sequence" in text and "frame_shift" in text
    rows = list(csv.reader(open(out, encoding="utf-8")))
    assert rows[0] == ["op", "seq", "track", "a1", "a2", "a3", "a4"]
    ops = {r[0] for r in rows[1:]}
    assert ops <= {"set_size", "set_class", "split", "merge"}      # yaw_flip, duplicate, frame_shift chỉ là cảnh báo


def test_cli_rejects_missing_sequence(pack):
    with pytest.raises(SystemExit):
        qc.main(["--seq", "sequence_03", "--pack", str(pack)])
