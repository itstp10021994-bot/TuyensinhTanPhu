"""Hoàn tất thủ tục → Chính thức nhập học (2.32.0).

Quy trình: Data tuyển sinh (Tư vấn) → Nộp hồ sơ (app tạo hồ sơ nhập học, tình trạng "Đang nhập
hồ sơ") → Thanh toán học phí → Thu hồ sơ → bấm **Nhập học** → học sinh sang danh sách Chính thức
nhập học. Chưa bấm Nhập học thì vẫn ở Hoàn tất thủ tục.

Một hồ sơ là chính thức khi:
- tình trạng hồ sơ là "Đã nhập học" (vừa bấm Nhập học) hoặc "Học tiếp" (học sinh cũ lên lớp), hoặc
- liên hệ Data tuyển sinh của em đã ở bước "Nhập học" (hồ sơ tạo trước 2.32.0: trước đây hồ sơ
  chỉ được tạo khi bấm Nhập học, nên các em này đã nhập học rồi).
Không thêm cột SharePoint: chỉ thêm một giá trị cho cột Tình trạng hồ sơ (cột cho phép điền giá
trị mới).

Gọi hàm nghiệp vụ qua `sv.<tên>` lúc chạy (không vòng import). services.py xuất lại mọi tên ở đây.
"""
from __future__ import annotations

from . import services as sv
from .schema import NHAP_HOC, TUYEN_SINH
from .storage.base import Storage

DA_NHAP_HOC = "Đã nhập học"
CHINH_THUC = (DA_NHAP_HOC, "Học tiếp")
THU_TUC = ("Đang nhập hồ sơ", "Đang đóng phí", "Đã đóng phí")
NGHI = ("Rút hồ sơ", "Không học tiếp")
# nhóm của trang Hồ sơ nhập học
NHOM_THU_TUC, NHOM_CHINH_THUC = "Hoàn tất thủ tục", "Chính thức nhập học"


def _s(v) -> str:
    return "" if sv._empty(v) else str(v).strip()


def _so(v) -> float | None:
    if sv._empty(v) or str(v).strip() == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def la_chinh_thuc(rec: dict, buoc_ts: str = "") -> bool:
    """Hồ sơ đã chính thức nhập học chưa (kể cả em đã nghỉ sau đó — lọc nghỉ làm riêng).
    `buoc_ts`: bước của liên hệ Data tuyển sinh liên kết (rỗng nếu không có)."""
    tt = _s(rec.get("TinhTrangHS"))
    if tt in CHINH_THUC:
        return True
    if tt in THU_TUC or not tt:
        return buoc_ts == "Nhập học"
    return tt not in NGHI or buoc_ts == "Nhập học"  # giá trị lạ (gõ tay): coi như đang học


def nhom(rec: dict, buoc_ts: str = "") -> str:
    return NHOM_CHINH_THUC if la_chinh_thuc(rec, buoc_ts) else NHOM_THU_TUC


def hoc_phi(rec: dict) -> tuple[str, float | None]:
    """("du" | "con" | "chua", số còn lại). Đủ: tình trạng Đã đóng phí, hoặc phải thanh toán > 0
    mà còn lại = 0. Còn: đã nhập số tiền, còn lại > 0. Chưa: chưa nhập gì."""
    phai, con = _so(rec.get("SoTienThanhToan")), _so(rec.get("SoTienConLai"))
    if _s(rec.get("TinhTrangHS")) == "Đã đóng phí" or (phai and con == 0):
        return "du", 0.0
    if phai or _so(rec.get("TongDaThu")):
        return "con", con
    return "chua", None


def con_thieu(rec: dict) -> list[str]:
    """Những việc thủ tục chưa xong (để cảnh báo trước khi bấm Nhập học)."""
    out = []
    tt, con = hoc_phi(rec)
    if tt == "chua":
        out.append("Chưa thanh toán học phí")
    elif tt == "con":
        out.append("Học phí còn " + (f"{con:,.0f} đ".replace(",", ".") if con else "thiếu"))
    can, da, thieu = sv.tien_do_giay_to(rec)
    if thieu:
        out.append(f"Giấy tờ còn thiếu {len(thieu)}: " + ", ".join(thieu[:4])
                   + ("…" if len(thieu) > 4 else ""))
    return out


def xac_nhan_nhap_hoc(storage: Storage, item_id: str, nguoi: str = "") -> dict:
    """Bấm Nhập học: hồ sơ -> "Đã nhập học"; liên hệ Data tuyển sinh (nếu có) -> bước Nhập học.
    Gọi lại không sao (đã nhập học thì không ghi gì thêm)."""
    rec = storage.get_item(NHAP_HOC.name, item_id)
    if rec is None:
        raise ValueError("Không tìm thấy hồ sơ (có thể đã bị xóa).")
    tt = _s(rec.get("TinhTrangHS"))
    if tt in NGHI:
        raise ValueError(f"{rec.get('HoTen') or 'Học sinh'} đang ở tình trạng {tt} — sửa tình "
                         "trạng hồ sơ trước nếu em quay lại học.")
    if tt not in CHINH_THUC:
        rec = sv.cap_nhat_nhap_hoc(storage, item_id, {"TinhTrangHS": DA_NHAP_HOC})
    tid = _s(rec.get("TuyenSinhID"))
    ts = storage.get_item(TUYEN_SINH.name, tid) if tid else None
    if ts is not None and ts.get("TrangThai") != "Nhập học":
        upd = {"TrangThai": "Nhập học"}
        if nguoi and not ts.get("NguoiNhanHoSo"):
            upd["NguoiNhanHoSo"] = nguoi
        storage.update_item(TUYEN_SINH.name, tid, upd)
    return rec


def xac_nhan_nhap_hoc_nhieu(storage: Storage, recs: list[dict], nguoi: str = "",
                            buoc_ts: dict | None = None) -> tuple[int, int]:
    """Bấm Nhập học cho nhiều em. Bỏ qua em đã chính thức / đã nghỉ. Trả về (đã ghi, bỏ qua);
    lỗi giữa chừng -> LoiGiuaChung (bấm lại chỉ làm nốt)."""
    buoc_ts = buoc_ts or {}
    can = [r for r in recs if _s(r.get("TinhTrangHS")) not in NGHI
           and not la_chinh_thuc(r, buoc_ts.get(_s(r.get("TuyenSinhID")), ""))]
    kho = sv.NhoDanhSach(storage)
    xong = 0
    for r in can:
        try:
            xac_nhan_nhap_hoc(kho, r["id"], nguoi)
        except Exception as e:  # mất kết nối / flow giới hạn tốc độ giữa chừng
            raise sv.LoiGiuaChung(xong, len(can), e) from e
        xong += 1
    return xong, len(recs) - len(can)


def tinh_trang_sau_hoc_phi(rec: dict, con: float | None, phai: float | None) -> str:
    """Tình trạng đề xuất sau khi lưu học phí: em đã chính thức nhập học giữ nguyên (đóng nốt học
    phí không đưa em về Hoàn tất thủ tục); em đang làm thủ tục theo số tiền như trước."""
    tt = _s(rec.get("TinhTrangHS"))
    if tt in CHINH_THUC or tt in NGHI:
        return tt
    return "Đã đóng phí" if con == 0 and phai else "Đang đóng phí"
