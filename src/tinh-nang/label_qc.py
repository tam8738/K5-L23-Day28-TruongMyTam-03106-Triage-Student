"""Kiểm nhãn trước khi đóng job (tính năng nâng cao B, nhóm TVA).

Đọc nhãn, support.csv (src=label) và ego.json rồi gắn cờ các track nghi lỗi nhãn bằng số đo LiDAR
và động học. KHÔNG đọc dự đoán của mô hình: không có cờ nào lấy v1 hoặc v2 làm căn cứ.

Bảy kiểm tra; sáu kiểm tra đầu tương ứng một thao tác sửa nhãn của error_triage.html:

  size_drift   kích thước trôi trong một track          -> set_size  (l, w, h = trung vị các frame đủ điểm)
  class_flip   class đổi trong track, hoặc kích thước   -> set_class
               thực đo lệch hẳn class đã gán
  yaw_flip     hướng hộp ngược chiều chuyển động        -> set_yaw   (chỉ cảnh báo, người xem BEV quyết định)
  split        vị trí nhảy quá mức so với ngoại suy     -> split     (frame bắt đầu track mới)
  merge        hai track nối nhau qua 0-2 frame trống,  -> merge     (giữ track trước, gộp track sau)
               hoặc chồng nhau đúng 1 frame
  duplicate    hai nhãn chồng nhau từ 2 frame trở lên   -> không có thao tác tự động, ghi thành khuyến nghị
  frame_shift  từ 3 track nhảy cùng một frame          -> không tách từng track, báo sự cố chung (nghi PRC)

Lý do vật lý của các ngưỡng quan trọng (nhịp lấy mẫu khoảng 1 giây/frame):
  * split: sai số ngoại suy vận tốc hằng chính là gia tốc x (1 giây)^2. Trên 12 m (hơn 1,2 g) xe không làm được,
    nên tự nó đủ gắn cờ. Từ 8 đến 12 m cần thêm một dấu hiệu khác (đổi kích thước, hướng hoặc class).
  * yaw_flip: xe đang chạy thì hướng hộp phải cùng chiều chuyển động. Hộp lật 180 độ mà quỹ đạo không đổi chiều
    thì một trong hai phía sai. Vật đứng yên không có chứng cứ này nên bị bỏ qua.
  * duplicate: chồng đúng 1 frame là chỗ bàn giao giữa hai track (kiểm tra merge lo phần này), không phải nhãn kép.
  * frame_shift: lỗi từng track hiếm khi trùng frame. Nhiều track cùng nhảy một frame là dấu hiệu nhãn lệch frame
    so với dữ liệu (hoặc ego sai), tách từng track sẽ sửa oan.
  * merge: qua 1-2 frame trống một vật hoặc tiếp tục chạy (ngoại suy vận tốc hằng) hoặc đứng nguyên chỗ cũ.
    Cả hai đều được chấp nhận, ghi rõ trong căn cứ để người xem BEV biết cơ sở nào.

Chạy (từ gốc repo, cần student_pack/ hoặc biến D28_PACK):

  python src/tinh-nang/label_qc.py --seq all
  python src/tinh-nang/label_qc.py --seq all --compare ket-qua/fixes.csv
  python src/tinh-nang/label_qc.py --seq sequence_03 --detail
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from evalkit.core import SEQS, _table, find_pack, iou_bev, wrap  # noqa: E402
from evalkit.episodes import SIZE_RATIO  # noqa: E402

# Ngưỡng. Các giá trị về kích thước và merge lấy từ mục "Căn cứ sửa nhãn" của report/team/group_report.md.
MIN_PTS = 8                             # hộp đủ điểm LiDAR để tin kích thước và vị trí
SIZE_STRONG, SIZE_STRONG_N = 1.50, 2    # >= 2 frame lệch >= 1,50 lần trung vị
SIZE_WEAK, SIZE_WEAK_N = 1.35, 3        # hoặc >= 3 frame lệch >= 1,35 lần
CLASS_MIN_PTS = 10                      # track đủ điểm mới xét class
CLASS_MIN_BOXES = 20                    # class có ít hơn 20 hộp đủ điểm thì không đủ để lấy kích thước chuẩn
CLASS_SIZE_RATIO = SIZE_RATIO           # 1,3 lần: cùng định nghĩa lỗi kích thước của bài (evalkit.episodes)
JUMP_ALONE_M, JUMP_M = 12.0, 8.0        # xem docstring: > 12 m tự đủ, 8-12 m cần dấu hiệu kèm theo
JUMP_SIZE, JUMP_YAW_DEG = 1.30, 60.0
MERGE_MAX_EMPTY = 2                     # tối đa 2 frame trống giữa hai track
MERGE_POS_M, MERGE_SIZE, MERGE_YAW_DEG = 1.0, 1.15, 25.0
VEL_STEPS = 3                           # ước vận tốc bằng trung bình tối đa 3 bước cuối, đỡ nhiễu vị trí nhãn
STATIC_M = 0.5                          # dưới 0,5 m/frame coi như đứng yên
YAW_FLIP_LO, YAW_FLIP_HI = 150.0, 210.0
YAW_MOVE_M = 1.0                        # chỉ kiểm hướng khi vật chạy từ 1 m/frame
DUP_IOU, DUP_MIN_FRAMES = 0.8, 2
SYSTEMIC_MIN = 3                        # từ 3 track nhảy cùng một frame là sự cố chung

CHECKS = ("size_drift", "class_flip", "yaw_flip", "split", "merge", "duplicate", "frame_shift")
# kiểm tra -> thao tác trong fixes.csv dùng để đối chiếu
CHECK_OP = {"size_drift": "set_size", "class_flip": "set_class", "yaw_flip": "set_yaw",
            "split": "split", "merge": "merge", "duplicate": "delete_label"}


# ---------------------------------------------------------------- đọc dữ liệu
def load_labels(seq: str, pack=None) -> dict:
    """Đọc nhãn, số điểm LiDAR của nhãn và ego. Cố ý không mở file dự đoán."""
    root = find_pack(pack) / seq
    ego = json.loads((root / "ego.json").read_text(encoding="utf-8"))
    T = [None if e is None else np.array(e + [[0.0, 0.0, 1.0]], float) for e in ego["T"]]
    support = {}
    with open(root / "support.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["src"] == "label":
                support[(int(r["frame"]), int(r["id"]))] = int(r["n_points"])
    return {"name": seq, "n_frames": len(ego["timestamps_ms"]), "ego": T,
            "labels": _table(root / "labels.csv", "track_id", False), "pts": support}


def load_pack(pack=None) -> dict:
    """Đọc mọi sequence có trong gói: {tên: dữ liệu}."""
    find_pack(pack)   # báo lỗi rõ nếu chưa có student_pack
    out = {}
    for s in SEQS:
        try:
            out[s] = load_labels(s, pack)
        except FileNotFoundError:
            continue
    return out


def class_medians(datas) -> dict:
    """Kích thước (l, w, h) trung vị theo class, gộp mọi sequence, chỉ từ hộp đủ điểm LiDAR."""
    sizes = collections.defaultdict(list)
    for d in datas:
        L = d["labels"]
        for i in range(len(L["id"])):
            if d["pts"].get((int(L["frame"][i]), int(L["id"][i])), 0) >= MIN_PTS:
                sizes[int(L["cls"][i])].append(L["box"][i][3:6])
    return {c: np.median(v, axis=0) for c, v in sizes.items() if len(v) >= CLASS_MIN_BOXES}


def _tracks(L: dict) -> dict:
    """{track: list chỉ số dòng, sắp theo frame}."""
    out = {}
    for i in np.lexsort((L["frame"], L["id"])):
        out.setdefault(int(L["id"][i]), []).append(int(i))
    return out


def _pts(data, tid, rows):
    return np.array([data["pts"].get((int(data["labels"]["frame"][r]), tid), 0) for r in rows])


def _ratio(a, b):
    """Tỉ lệ lệch lớn nhất (>= 1) giữa hai bộ (l, w, h)."""
    a, b = np.maximum(np.asarray(a, float), 1e-3), np.maximum(np.asarray(b, float), 1e-3)
    return float(np.exp(np.abs(np.log(a / b)).max()))


def _advance(data, p, f_from, f_to):
    """Đưa điểm p (x, y) từ hệ frame f_from sang hệ frame f_to. None nếu có khoảng đứt ở giữa."""
    v = np.array([p[0], p[1], 1.0])
    for k in range(f_from + 1, f_to + 1):
        if data["ego"][k] is None:
            return None
        v = data["ego"][k] @ v
    return v[:2]


def _advance_vec(data, v, f_from, f_to):
    """Vectơ (vận tốc, hướng) đổi hệ: chỉ xoay, không tịnh tiến."""
    x = np.array([v[0], v[1], 0.0])
    for k in range(f_from + 1, f_to + 1):
        x = data["ego"][k] @ x
    return x[:2]


def _velocity(data, rows, k, max_steps=VEL_STEPS):
    """Vận tốc (m/frame, hệ frame của rows[k]): trung bình tối đa max_steps bước liền kề ngay trước rows[k].

    None nếu track không có frame liền trước hoặc có khoảng đứt dữ liệu trong cửa sổ.
    """
    L = data["labels"]
    fk = int(L["frame"][rows[k]])
    m = 0
    while m < max_steps and k - m - 1 >= 0 and int(L["frame"][rows[k - m - 1]]) == fk - m - 1:
        m += 1
    for steps in range(m, 0, -1):
        p0 = _advance(data, L["box"][rows[k - steps]][:2], fk - steps, fk)
        if p0 is not None:
            return (L["box"][rows[k]][:2] - p0) / steps
    return None


# ---------------------------------------------------------------- các kiểm tra
def check_size_drift(data, tracks, class_med=None):
    L, out = data["labels"], []
    for tid, rows in tracks.items():
        sizes = L["box"][rows][:, 3:6]
        enough = _pts(data, tid, rows) >= MIN_PTS
        if enough.sum() < 2:
            continue
        med = np.median(sizes[enough], axis=0)
        dev = np.array([_ratio(s, med) for s in sizes])
        n_strong, n_weak = int((dev >= SIZE_STRONG).sum()), int((dev >= SIZE_WEAK).sum())
        if n_strong >= SIZE_STRONG_N or n_weak >= SIZE_WEAK_N:
            out.append({"check": "size_drift", "track": tid, "frames": int(n_weak),
                        "note": f"{n_weak}/{len(rows)} frame lệch >= {SIZE_WEAK}x ({n_strong} frame >= {SIZE_STRONG}x)",
                        "fix": ("set_size", tid, *(round(float(x), 2) for x in med))})
    return out


def check_class_flip(data, tracks, class_med):
    L, out = data["labels"], []
    for tid, rows in tracks.items():
        if np.median(_pts(data, tid, rows)) < CLASS_MIN_PTS:
            continue
        cls = L["cls"][rows]
        top = orig = int(np.bincount(cls).argmax())
        n_other = int((cls != top).sum())
        reason = None
        if n_other >= 2:
            reason = f"class đổi trong track: {n_other}/{len(rows)} frame khác class {top}"
        elif orig in class_med:
            med_size = np.median(L["box"][rows][:, 3:6], axis=0)
            r_own = _ratio(med_size, class_med[orig])
            if r_own > CLASS_SIZE_RATIO:
                best = min(class_med, key=lambda c: _ratio(med_size, class_med[c]))
                r_best = _ratio(med_size, class_med[best])
                if best != orig and r_best <= CLASS_SIZE_RATIO:
                    top = best
                    reason = (f"kích thước thực đo lệch {r_own:.2f}x so với class {orig} "
                              f"nhưng chỉ {r_best:.2f}x so với class {best}")
        if reason:
            out.append({"check": "class_flip", "track": tid, "frames": n_other, "note": reason,
                        "fix": ("set_class", tid, top)})
    return out


def _heading_vs_motion(data, a, b):
    """Cos giữa hướng hộp và chiều chuyển động của hai dòng nhãn liền frame a -> b.

    Trả về (cos tại a, cos tại b, tốc độ m/frame), hoặc None nếu vật chạy dưới YAW_MOVE_M hoặc có khoảng đứt dữ liệu.
    """
    L = data["labels"]
    fa, fb = int(L["frame"][a]), int(L["frame"][b])
    if fb != fa + 1:
        return None
    p = _advance(data, L["box"][a][:2], fa, fb)
    if p is None:
        return None
    v = L["box"][b][:2] - p
    speed = float(np.hypot(*v))
    if speed < YAW_MOVE_M:
        return None                            # đứng yên hoặc quá chậm: không có chứng cứ chuyển động
    ya, yb = float(L["box"][a][6]), float(L["box"][b][6])
    ha = _advance_vec(data, (math.cos(ya), math.sin(ya)), fa, fb)
    hb = np.array([math.cos(yb), math.sin(yb)])
    return float(ha @ v) / speed, float(hb @ v) / speed, speed


def check_yaw_flip(data, tracks, class_med=None):
    L, out = data["labels"], []
    for tid, rows in tracks.items():
        flips, first_bad, n_anti = 0, None, 0
        for a, b in zip(rows[:-1], rows[1:]):
            h = _heading_vs_motion(data, a, b)
            if h is None:
                continue
            ca, cb, _ = h
            if cb < -0.5:
                n_anti += 1
            d = abs(math.degrees(float(wrap(float(L["box"][b][6]) - float(L["box"][a][6])))))
            if YAW_FLIP_LO <= d <= YAW_FLIP_HI and ((ca < -0.5 and cb > 0.5) or (cb < -0.5 and ca > 0.5)):
                flips += 1
                if first_bad is None:
                    first_bad = int(L["frame"][a]) if ca < -0.5 else int(L["frame"][b])
        if flips:
            out.append({"check": "yaw_flip", "track": tid, "frames": flips,
                        "note": f"hướng hộp ngược chiều chuyển động ở {n_anti} frame, lật {flips} chỗ, "
                                f"frame sai đầu tiên {first_bad}",
                        "fix": ("set_yaw", tid, first_bad)})
    return out


def heading_stats(data) -> tuple:
    """(cùng chiều, ngược chiều, tổng) trên các cặp frame liền kề mà vật chạy từ YAW_MOVE_M. Dùng để kiểm quy ước hướng."""
    same = anti = total = 0
    for rows in _tracks(data["labels"]).values():
        for a, b in zip(rows[:-1], rows[1:]):
            h = _heading_vs_motion(data, a, b)
            if h is None:
                continue
            total += 1
            same += h[1] > 0.5
            anti += h[1] < -0.5
    return same, anti, total


def check_split(data, tracks, class_med=None):
    """Vị trí nhảy so với ngoại suy vận tốc hằng (xem docstring về hai tầng ngưỡng)."""
    L, out = data["labels"], []
    for tid, rows in tracks.items():
        for k in range(2, len(rows)):
            r1, r2 = rows[k - 1], rows[k]
            f0, f1, f2 = (int(L["frame"][rows[k - 2]]), int(L["frame"][r1]), int(L["frame"][r2]))
            if f1 != f0 + 1 or f2 != f1 + 1:
                continue
            v = _velocity(data, rows, k - 1, max_steps=1)  # vận tốc hằng ước từ 2 frame (f0, f1), hệ f1
            p2 = _advance(data, L["box"][r1][:2], f1, f2)
            if v is None or p2 is None:
                continue
            pred = p2 + _advance_vec(data, v, f1, f2)       # vị trí dự kiến ở frame f2
            err = float(np.hypot(*(L["box"][r2][:2] - pred)))
            if err <= JUMP_M:
                continue
            size_jump = _ratio(L["box"][r1][3:6], L["box"][r2][3:6]) > JUMP_SIZE
            yaw_jump = abs(math.degrees(float(wrap(L["box"][r2][6] - L["box"][r1][6])))) > JUMP_YAW_DEG
            cls_jump = L["cls"][r1] != L["cls"][r2]
            if err > JUMP_ALONE_M or size_jump or yaw_jump or cls_jump:
                extra = "" if err > JUMP_ALONE_M else " kèm đổi kích thước, hướng hoặc class"
                out.append({"check": "split", "track": tid, "frames": 1, "err": err,
                            "note": f"nhảy {err:.1f} m so với ngoại suy tại frame {f2}{extra}",
                            "fix": ("split", tid, f2)})
                break
    return out


def check_merge(data, tracks, class_med=None):
    L, out = data["labels"], []
    info = {}
    for tid, rows in tracks.items():
        info[tid] = {"rows": rows, "f0": int(L["frame"][rows[0]]), "f1": int(L["frame"][rows[-1]]),
                     "size": np.median(L["box"][rows][:, 3:6], axis=0),
                     "cls": int(np.bincount(L["cls"][rows]).argmax())}
    used_b = set()
    for a, ia in sorted(info.items(), key=lambda kv: kv[1]["f1"]):
        rows_a = ia["rows"]
        v = _velocity(data, rows_a, len(rows_a) - 1)
        if v is None:
            continue
        ra, fa = rows_a[-1], ia["f1"]
        speed_a = float(np.hypot(*v))
        if speed_a < STATIC_M:
            v = np.zeros(2)
        best = None
        for b, ib in info.items():
            gap = ib["f0"] - fa - 1                          # số frame trống giữa hai track; -1 = chồng đúng 1 frame
            if b == a or b in used_b or gap < -1 or gap > MERGE_MAX_EMPTY or ia["cls"] != ib["cls"]:
                continue
            rb = ib["rows"][0]
            if _pts(data, a, [ra])[0] < MIN_PTS or _pts(data, b, [rb])[0] < MIN_PTS:
                continue
            n = ib["f0"] - fa
            still = _advance(data, L["box"][ra][:2], fa, ib["f0"])                 # giả thuyết: đứng nguyên chỗ cũ
            moved = _advance(data, L["box"][ra][:2] + v * n, fa, ib["f0"])          # giả thuyết: chạy tiếp
            if still is None or moved is None:
                continue
            err_move = float(np.hypot(*(L["box"][rb][:2] - moved)))
            err_still = float(np.hypot(*(L["box"][rb][:2] - still)))
            err, basis = (err_move, "ngoại suy") if err_move <= err_still else (err_still, "đứng nguyên")
            size_r = _ratio(ia["size"], ib["size"])
            yaw_d = abs(math.degrees(float(wrap(L["box"][rb][6] - L["box"][ra][6]))))
            if err < MERGE_POS_M and size_r < MERGE_SIZE and yaw_d < MERGE_YAW_DEG:
                if best is None or err < best[0]:
                    best = (err, b, gap, size_r, yaw_d, basis)
        if best:
            err, b, gap, size_r, yaw_d, basis = best
            used_b.add(b)
            warn = f"; track trước chạy {speed_a:.1f} m/frame nhưng track sau đứng nguyên, kiểm BEV" \
                if basis == "đứng nguyên" and speed_a >= 2.0 else ""
            out.append({"check": "merge", "track": a, "frames": len(info[b]["rows"]),
                        "note": f"nối track {b} " + (f"qua {gap} frame trống" if gap >= 0 else "chồng 1 frame") +
                                f": lệch {err:.2f} m ({basis}), kích thước {size_r:.2f}x, hướng {yaw_d:.0f} độ{warn}",
                        "fix": ("merge", a, b)})
    return out


def check_duplicate(data, tracks, class_med=None):
    L = data["labels"]
    pairs = collections.defaultdict(int)
    for f in range(data["n_frames"]):
        idx = np.flatnonzero(L["frame"] == f)
        for ii in range(len(idx)):
            for jj in range(ii + 1, len(idx)):
                a, b = idx[ii], idx[jj]
                if L["id"][a] == L["id"][b]:
                    continue
                if np.hypot(*(L["box"][a][:2] - L["box"][b][:2])) > 3.0:
                    continue
                if iou_bev(L["box"][a], L["box"][b]) > DUP_IOU:
                    pairs[tuple(sorted((int(L["id"][a]), int(L["id"][b]))))] += 1
    return [{"check": "duplicate", "track": a, "frames": n,
             "note": f"trùng track {b} ở {n} frame (BEV IoU > {DUP_IOU})", "fix": ("delete_label", a, b)}
            for (a, b), n in sorted(pairs.items()) if n >= DUP_MIN_FRAMES]


def run_checks(data: dict, class_med=None) -> list:
    """Chạy các kiểm tra trên một sequence. class_med: kích thước chuẩn theo class (mặc định tính từ chính sequence)."""
    if class_med is None:
        class_med = class_medians([data])
    tracks = _tracks(data["labels"])
    flags = []
    for fn in (check_size_drift, check_class_flip, check_yaw_flip, check_split, check_merge, check_duplicate):
        flags += fn(data, tracks, class_med)
    by_frame = collections.defaultdict(list)
    for fl in flags:
        if fl["check"] == "split":
            by_frame[fl["fix"][2]].append(fl)
    for f, group in sorted(by_frame.items()):
        if len(group) >= SYSTEMIC_MIN:            # nhiều track nhảy cùng frame: gộp thành một cảnh báo
            drop = {id(fl) for fl in group}
            flags = [fl for fl in flags if id(fl) not in drop]
            med = float(np.median([fl["err"] for fl in group]))
            flags.append({"check": "frame_shift", "track": -1, "frames": len(group), "fix": None, "frame": f,
                          "members": [(fl["track"], f) for fl in group],
                          "note": f"{len(group)} track nhảy cùng lúc ở frame {f} (trung vị {med:.1f} m so với ngoại suy): "
                                  f"nghi nhãn lệch frame hoặc ego sai, kiểm quy trình trước khi tách từng track"})
    for fl in flags:
        fl["seq"] = data["name"]
    return flags


# ---------------------------------------------------------------- đối chiếu với fixes.csv
def compare(flags: list, fixes_path: Path) -> dict:
    """Đối chiếu cờ của công cụ với fixes.csv đã nộp.

    Một thao tác tính là "tìm lại" khi công cụ gắn cờ cùng loại, cùng sequence, cùng track. Riêng merge phải khớp đúng cả
    cặp track, và split phải khớp frame (lệch tối đa 1 frame). Thao tác split nằm trong một cảnh báo frame_shift được
    đếm riêng (công cụ thấy track đó nhảy nhưng khuyên kiểm quy trình thay vì tách).
    """
    keys, split_keys, alert_members = set(), set(), set()
    for fl in flags:
        if fl["check"] == "frame_shift":
            alert_members |= {(fl["seq"], t, f) for t, f in fl["members"]}
        elif fl["check"] == "merge":
            keys.add(("merge", fl["seq"], frozenset(fl["fix"][1:])))
        elif fl["check"] == "split":
            split_keys.add((fl["seq"], fl["track"], fl["fix"][2]))
        else:
            keys.add((CHECK_OP[fl["check"]], fl["seq"], fl["track"]))

    def near(pool, seq, track, frame):
        return any((seq, track, frame + d) in pool for d in (-1, 0, 1))

    with open(fixes_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    res = {"total": len(rows), "found": 0, "in_alert": 0, "by_op": collections.defaultdict(lambda: [0, 0])}
    for r in rows:
        seq, track = r["seq"], int(r["track"])
        if r["op"] == "merge":
            hit = ("merge", seq, frozenset((track, int(r["a1"])))) in keys
        elif r["op"] == "split":
            hit = near(split_keys, seq, track, int(r["a1"]))
            if not hit and near(alert_members, seq, track, int(r["a1"])):
                res["in_alert"] += 1
        else:
            hit = (r["op"], seq, track) in keys
        res["by_op"][r["op"]][1] += 1
        if hit:
            res["found"] += 1
            res["by_op"][r["op"]][0] += 1
    fixed = {(r["seq"], int(r["track"])) for r in rows}
    fixed |= {(r["seq"], int(r["a1"])) for r in rows if r["op"] == "merge"}
    flagged = {(fl["seq"], fl["track"]) for fl in flags if fl["check"] != "frame_shift"}
    flagged |= {(fl["seq"], t) for fl in flags if fl["check"] == "frame_shift" for t, _ in fl["members"]}
    res["flagged_tracks"] = len(flagged)
    res["outside"] = len(flagged - fixed)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seq", default="all", help="sequence_0N hoặc all")
    ap.add_argument("--pack", help="đường dẫn student_pack/ (mặc định tự tìm hoặc biến D28_PACK)")
    ap.add_argument("--detail", action="store_true", help="in từng cờ (track, căn cứ). Chỉ xem trên máy nhóm")
    ap.add_argument("--csv", help="ghi các thao tác đề xuất theo khuôn fixes.csv")
    ap.add_argument("--compare", help="đối chiếu với fixes.csv đã nộp")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    t0 = time.perf_counter()
    datas = load_pack(a.pack)
    seqs = list(datas) if a.seq == "all" else [a.seq if a.seq.startswith("sequence_") else f"sequence_{int(a.seq):02d}"]
    missing = [s for s in seqs if s not in datas]
    if missing:
        ap.error(f"gói không có {', '.join(missing)}")
    class_med = class_medians(datas.values())     # kích thước chuẩn tính trên mọi sequence để kết quả không đổi theo --seq
    flags = []
    for s in seqs:
        flags += run_checks(datas[s], class_med)
    secs = time.perf_counter() - t0

    count = collections.Counter((fl["seq"], fl["check"]) for fl in flags)
    print(f"{'sequence':<13}" + "".join(f"{c:>12}" for c in CHECKS))
    for s in seqs:
        print(f"{s:<13}" + "".join(f"{count[(s, c)]:>12}" for c in CHECKS))
    print(f"{'TỔNG':<13}" + "".join(f"{sum(count[(s, c)] for s in seqs):>12}" for c in CHECKS))
    print(f"{len(flags)} cờ trên {len(seqs)} sequence, chạy {secs:.2f} giây.")
    hs = np.array([heading_stats(datas[s]) for s in seqs]).sum(axis=0)
    if hs[2]:
        print(f"Hướng hộp so với chiều chuyển động (vật chạy từ {YAW_MOVE_M} m/frame, {hs[2]} cặp frame liền kề): "
              f"cùng chiều {hs[0]} ({hs[0] / hs[2]:.1%}), ngược chiều {hs[1]} ({hs[1] / hs[2]:.1%}).")
    for fl in flags:
        if fl["check"] == "frame_shift":
            print(f"Cảnh báo {fl['seq']}: {fl['note']}.")
    if a.detail:
        for fl in flags:
            who = "" if fl["track"] < 0 else f"track {fl['track']:<7} "
            print(f"  {fl['seq']} {fl['check']:<11} {who}{fl['note']}")
    if a.csv:
        Path(a.csv).parent.mkdir(parents=True, exist_ok=True)
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["op", "seq", "track", "a1", "a2", "a3", "a4"])
            for fl in flags:
                if fl["check"] in ("duplicate", "yaw_flip", "frame_shift"):   # chỉ cảnh báo, không có giá trị sửa tự động
                    continue
                op, tid, *args = fl["fix"]
                if op == "merge":
                    w.writerow([op, fl["seq"], tid, args[0], "", "", ""])
                else:
                    w.writerow([op, fl["seq"], tid, *args, *[""] * (4 - len(args))])
        print(f"Đã ghi {a.csv}. Chỉ là gợi ý, người sửa nhãn phải xem BEV trước khi nhận.")
    if a.compare:
        r = compare(flags, Path(a.compare))
        print(f"Đối chiếu {a.compare}: công cụ tìm lại {r['found']}/{r['total']} thao tác đã sửa tay.")
        for op, (hit, tot) in sorted(r["by_op"].items()):
            print(f"  {op:<10} {hit}/{tot}")
        if r["in_alert"]:
            print(f"  (còn {r['in_alert']} thao tác split nằm trong cảnh báo frame_shift: công cụ thấy track nhảy nhưng "
                  f"khuyên kiểm quy trình, không tách)")
        print(f"Track bị gắn cờ: {r['flagged_tracks']}, trong đó {r['outside']} nằm ngoài các track đã sửa tay.")


if __name__ == "__main__":
    main()
