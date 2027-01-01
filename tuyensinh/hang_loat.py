"""Thao tác hàng loạt và một chạm (tách từ services.py, 2.30.0).

Mẫu chung: bỏ qua em đã ở trạng thái đích -> ghi từng em qua ĐÚNG hàm nghiệp vụ như làm lẻ
(services.set_trang_thai / cap_nhat_nhap_hoc) -> lỗi giữa chừng: LoiGiuaChung(xong, tong, loi),
bấm lại chỉ làm nốt. Gọi hàm nghiệp vụ qua `sv.<tên>` lúc chạy (không nhập sẵn) để không vòng
import và để kiểm thử thay được hàm. services.py xuất lại mọi tên ở đây.
"""
from __future__ import annotations

import re
from datetime import date

from . import services as sv
from .schema import NHAP_HOC, TUYEN_SINH
from .storage.base import Storage


def hoan_tac_buoc(storage: Storage, item_id: str, buoc_moi: str, buoc_cu: str,
                  nguoi_nhan_cu: str = "", xoa_ho_so_moi: bool = False) -> dict:
    """Hoàn tác một lần chuyển bước nhanh trên thẻ (chỉ Tư vấn -> Nộp hồ sơ). Trả lại bước cũ và
    người nhận hồ sơ cũ (set_trang_thai điền khi chuyển sang Nộp hồ sơ). Chỉ hoàn tác được khi em
    đó vẫn đang ở đúng bước vừa chuyển.

    Từ 2.32.0 chuyển sang Nộp hồ sơ tạo hồ sơ nhập học: `xoa_ho_so_moi` (hồ sơ vừa được tạo bởi
    chính lần chuyển đó) -> xóa luôn hồ sơ ấy, nhưng CHỈ khi chưa ai ghi gì vào (chưa thu giấy tờ,
    chưa nhập học phí, vẫn "Đang nhập hồ sơ") — có dữ liệu thì giữ nguyên."""
    if buoc_moi != "Nộp hồ sơ":
        raise ValueError("Chỉ hoàn tác được lần chuyển sang Nộp hồ sơ.")
    rec = storage.get_item(TUYEN_SINH.name, item_id)
    if rec is None:
        raise ValueError("Không tìm thấy liên hệ (có thể đã bị xóa).")
    if (rec.get("TrangThai") or "Tư vấn") != buoc_moi:
        raise ValueError(f"Không hoàn tác: {rec.get('HoTenHS') or 'học sinh'} đã được chuyển sang "
                         f"bước khác ({rec.get('TrangThai')}).")
    rec = storage.update_item(TUYEN_SINH.name, item_id,
                              {"TrangThai": buoc_cu, "NguoiNhanHoSo": nguoi_nhan_cu or ""})
    nh = sv.nhap_hoc_of(storage, item_id) if xoa_ho_so_moi else None
    if nh is not None and str(nh.get("TinhTrangHS") or "") == "Đang nhập hồ sơ" and not any(
            not sv._empty(nh.get(k)) and str(nh.get(k)).strip()
            for k in ("HoSoDaNop", "SoTienThanhToan", "TongDaThu", "SoTienConLai", "LopHoc")
            if k != "LopHoc" or str(nh.get(k) or "") != str(rec.get("Khoi") or "")):
        storage.delete_item(NHAP_HOC.name, nh["id"])
    return rec


class NhoDanhSach:
    """Bọc Storage trong một lượt thao tác hàng loạt: mỗi list chỉ đọc từ SharePoint MỘT lần
    (set_trang_thai đọc cả list hồ sơ nhập học cho từng em), các lần ghi vẫn gửi thẳng đi và cập
    nhật bản nhớ tạm — em sau thấy đúng hồ sơ em trước vừa tạo. Chỉ dùng trong một lượt."""

    def __init__(self, base: Storage):
        self._b, self._ds = base, {}

    def __getattr__(self, name):
        return getattr(self._b, name)

    def list_items(self, list_name):
        if list_name not in self._ds:
            self._ds[list_name] = [dict(x) for x in self._b.list_items(list_name)]
        return [dict(x) for x in self._ds[list_name]]

    def create_item(self, list_name, data):
        rec = self._b.create_item(list_name, data)
        if list_name in self._ds:
            self._ds[list_name].append(dict(rec))
        return rec

    def update_item(self, list_name, item_id, data):
        rec = self._b.update_item(list_name, item_id, data)
        if list_name in self._ds:
            ds = self._ds[list_name]
            for k, x in enumerate(ds):
                if str(x.get("id")) == str(item_id):
                    ds[k] = {**x, **dict(rec)}
        return rec

    def delete_item(self, list_name, item_id):
        out = self._b.delete_item(list_name, item_id)
        if list_name in self._ds:
            self._ds[list_name] = [x for x in self._ds[list_name]
                                   if str(x.get("id")) != str(item_id)]
        return out


class LoiGiuaChung(Exception):
    """Thao tác hàng loạt dừng giữa chừng: `xong` em đã ghi xong trước khi gặp lỗi `loi`."""

    def __init__(self, xong: int, tong: int, loi: Exception):
        super().__init__(f"Đã xử lý {xong}/{tong} trước khi lỗi: {loi}")
        self.xong, self.tong, self.loi = xong, tong, loi


def chuyen_buoc_nhieu(storage: Storage, ids: list, buoc: str, nguoi: str = "",
                      buoc_hien_tai: dict | None = None) -> tuple[int, int]:
    """Chuyển nhiều em sang cùng một bước (không dùng cho Rút hồ sơ — cần lý do từng em).

    Bỏ qua em đã ở đúng bước đó (kết quả như nhau, đỡ gọi SharePoint; bấm lại sau khi lỗi chỉ
    chuyển nốt các em còn lại). Trả về (số em đã chuyển, số em bỏ qua); lỗi giữa chừng ->
    LoiGiuaChung cho biết đã xong bao nhiêu em."""
    if buoc == "Rút hồ sơ":
        raise ValueError("Rút hồ sơ cần lý do — làm từng em trong hồ sơ.")
    hien_tai = buoc_hien_tai or {}
    can = [i for i in ids if (hien_tai.get(i) or "Tư vấn") != buoc]
    kho = NhoDanhSach(storage)  # đọc list hồ sơ nhập học 1 lần cho cả lượt, không phải N lần
    xong = 0
    for i in can:
        try:
            sv.set_trang_thai(kho, i, buoc, nguoi=nguoi)
        except Exception as e:  # mất kết nối / flow giới hạn tốc độ giữa chừng
            raise LoiGiuaChung(xong, len(can), e) from e
        xong += 1
    return xong, len(ids) - len(can)


def lop_cua_khoi(lops, khois) -> list[str]:
    """Lớp gợi ý cho (các) khối: "10A1" thuộc khối 10, khối 1 không gợi ý nhầm "10A1" / "11B2".
    Không có lớp nào khớp -> mọi lớp."""
    ks = [str(k).strip() for k in khois if str(k).strip()]
    ds = [x for x in lops if any(re.match(rf"{re.escape(k)}(?!\d)", str(x)) for k in ks)]
    return ds or list(lops)


def xep_lop_nhieu(storage: Storage, ids: list, lop: str,
                  lop_hien_tai: dict | None = None) -> tuple[int, int]:
    """Xếp nhiều hồ sơ nhập học vào cùng một lớp — mỗi em qua cap_nhat_nhap_hoc như khi xếp lẻ.
    Bỏ qua em đã ở đúng lớp đó. Trả về (số em đã xếp, số em bỏ qua); lỗi giữa chừng ->
    LoiGiuaChung (bấm lại chỉ xếp nốt các em còn lại)."""
    lop = " ".join(str(lop or "").split())
    if not lop:
        raise ValueError("Chưa chọn lớp.")
    hien_tai = lop_hien_tai or {}
    can = [i for i in ids if str(hien_tai.get(i) or "").strip() != lop]
    xong = 0
    for i in can:
        try:
            sv.cap_nhat_nhap_hoc(storage, i, {"LopHoc": lop})
        except Exception as e:  # mất kết nối / flow giới hạn tốc độ giữa chừng
            raise LoiGiuaChung(xong, len(can), e) from e
        xong += 1
    return xong, len(ids) - len(can)


def thu_giay_to_nhieu(storage: Storage, recs: list[dict], them: dict[str, str],
                      ngay: date | None = None, nguoi: str = "") -> tuple[int, int]:
    """Thu cùng (các) giấy tờ cho nhiều em một lần (vd cả lớp nộp ảnh thẻ). Mỗi em ghi qua
    cap_nhat_nhap_hoc như thu lẻ; ngày / người nhận hồ sơ chỉ điền khi đang trống; chưa có tình
    trạng -> "Đang nhập hồ sơ". Trả về (số em đã ghi, số em bỏ qua vì đã có đủ); lỗi giữa chừng
    -> LoiGiuaChung."""
    if not them:
        raise ValueError("Chưa chọn giấy tờ.")
    viec = []
    for r in recs:
        text = sv.gop_giay_to(r.get("HoSoDaNop"), them, ngay)
        if text is None:
            continue
        upd = {"HoSoDaNop": text}
        if sv._empty(r.get("NgayNhanHoSo")) and ngay:  # NaT là "trống" (bool(NaT) == True)
            upd["NgayNhanHoSo"] = ngay
        if sv._empty(r.get("NguoiNhanHoSo")) and nguoi:
            upd["NguoiNhanHoSo"] = nguoi
        if sv._empty(r.get("TinhTrangHS")):
            upd["TinhTrangHS"] = "Đang nhập hồ sơ"
        viec.append((r["id"], upd))
    xong = 0
    for i, upd in viec:
        try:
            sv.cap_nhat_nhap_hoc(storage, i, upd)
        except Exception as e:  # mất kết nối / flow giới hạn tốc độ giữa chừng
            raise LoiGiuaChung(xong, len(viec), e) from e
        xong += 1
    return xong, len(recs) - len(viec)
