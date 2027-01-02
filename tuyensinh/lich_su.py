"""Lịch sử sửa hồ sơ (2.34.0) — trường nào đổi từ gì sang gì, ai đổi, lúc nào.

Ghi ở tầng kho dữ liệu của phiên (ui._UserStorage): mọi lần tạo / sửa / xóa bản ghi Data tuyển sinh
và Hồ sơ nhập học — kể cả thao tác hàng loạt — tự có một dòng trong list LichSu_SuaHoSo. Ghi ở
luồng nền (lỗi không ảnh hưởng thao tác chính). Chỉ Quản trị xem (Cài đặt → Lịch sử sửa hồ sơ).
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime

from .schema import BOOL, LICH_SU_HS, NHAP_HOC, TUYEN_SINH, ListDef

THEO_DOI = {TUYEN_SINH.name: TUYEN_SINH, NHAP_HOC.name: NHAP_HOC}
TEN_DS = {TUYEN_SINH.name: "Data tuyển sinh", NHAP_HOC.name: "Hồ sơ nhập học"}
BO_QUA = {"id", "Created", "Modified", "NguoiCapNhat"}  # app tự điền, không phải người sửa
TAO, SUA, XOA, KHOI_PHUC = "Tạo", "Sửa", "Xóa", "Khôi phục"
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2})?.*)?$")


def chuan(v) -> str:
    """Giá trị để so sánh / hiển thị: trống = ""; 15000000.0 = "15000000"; ngày = yyyy-mm-dd."""
    if v is None:
        return ""
    if isinstance(v, float):
        if v != v:  # NaN
            return ""
        return str(int(v)) if v.is_integer() else str(v)
    if isinstance(v, bool):
        return "Có" if v else "Không"
    if isinstance(v, (datetime, date)):
        return v.isoformat()[:10]
    s = str(v).strip()
    if s in ("nan", "NaN", "NaT", "None"):
        return ""
    if _ISO.match(s) and (len(s) == 10 or s[11:19] in ("00:00:00", "00:00")
                          or s.endswith("T00:00:00Z")):
        return s[:10]
    try:
        f = float(s)
        if f.is_integer() and re.fullmatch(r"-?\d+\.0+", s):
            return str(int(f))
    except ValueError:
        pass
    return s


def so_sanh(ld: ListDef, cu: dict | None, moi: dict | None) -> list[dict]:
    """Các trường khác nhau: [{"k": khóa, "t": nhãn, "cu": giá trị cũ, "moi": giá trị mới}].
    Sửa: chỉ xét các trường có trong `moi` (phần vừa ghi). Tạo (cu=None) / xóa (moi=None): mọi
    trường có giá trị."""
    cu, moi = cu or {}, moi
    keys = list(moi) if moi is not None and cu else [f.key for f in ld.fields]
    out = []
    for k in keys:
        if k in BO_QUA or ld.get(k) is None:
            continue
        a = chuan(cu.get(k))
        b = chuan((moi or {}).get(k)) if moi is not None else ""
        if ld.get(k).type == BOOL:  # ô tích: trống = chưa tích = "Không"
            a, b = ("Có" if x.lower() in ("có", "true", "1", "yes") else "" for x in (a, b))
        if a != b:
            out.append({"k": k, "t": ld.get(k).label, "cu": a, "moi": b})
    return out


def dong(list_name: str, item_id, hanh_dong: str, doi: list[dict], ban_ghi: dict,
         nguoi: str = "", vai_tro: str = "", luc: datetime | None = None) -> dict | None:
    """Một dòng của list lịch sử, hoặc None nếu không có gì đổi (sửa mà giá trị như cũ)."""
    if not doi and hanh_dong == SUA:
        return None
    ten = ban_ghi.get("HoTenHS") or ban_ghi.get("HoTen") or ""
    return {"ThoiGian": (luc or datetime.now()).strftime("%Y-%m-%d %H:%M:%S"),
            "NguoiDung": nguoi or "(không đăng nhập)", "VaiTro": vai_tro,
            "DanhSach": TEN_DS.get(list_name, list_name), "HoSoID": str(item_id or ""),
            "HoTen": str(ten)[:250], "HanhDong": hanh_dong, "SoTruong": str(len(doi)),
            "ThayDoi": json.dumps(doi, ensure_ascii=False)[:60000]}


def doc_thay_doi(text: str) -> list[dict]:
    try:
        v = json.loads(text or "[]")
        return v if isinstance(v, list) else []
    except (TypeError, ValueError):
        return []


def trai_phang(items: list[dict]) -> list[dict]:
    """Mỗi trường đổi một dòng (để lọc / xem / khôi phục): Thời gian, Người sửa, Danh sách, Hồ sơ,
    Hành động, Trường, Giá trị cũ, Giá trị mới (+ khóa để khôi phục)."""
    out = []
    for it in items:
        for d in doc_thay_doi(it.get("ThayDoi")) or [{}]:
            out.append({"ThoiGian": it.get("ThoiGian") or "", "NguoiDung": it.get("NguoiDung") or "",
                        "DanhSach": it.get("DanhSach") or "", "HoTen": it.get("HoTen") or "",
                        "HanhDong": it.get("HanhDong") or "", "Truong": d.get("t", ""),
                        "Cu": d.get("cu", ""), "Moi": d.get("moi", ""), "_k": d.get("k", ""),
                        "_id": str(it.get("HoSoID") or ""), "_dong": str(it.get("id") or "")})
    out.sort(key=lambda r: r["ThoiGian"], reverse=True)
    return out


def cua_ho_so(items: list[dict], danh_sach: str, item_id) -> list[dict]:
    ten = TEN_DS.get(danh_sach, danh_sach)
    return trai_phang([it for it in items if str(it.get("HoSoID")) == str(item_id)
                       and (it.get("DanhSach") or "") == ten])


# khóa không khôi phục một mình được (kéo theo nghiệp vụ khác: tạo hồ sơ, lưu trữ rút…)
KHONG_KHOI_PHUC = {"TrangThai", "TuyenSinhID", "NamHoc"}


def co_the_khoi_phuc(r: dict) -> bool:
    return r.get("HanhDong") in (SUA, KHOI_PHUC) and bool(r.get("_k")) \
        and r["_k"] not in KHONG_KHOI_PHUC


def ds_goc(ten_ds: str) -> str:
    """"Hồ sơ nhập học" -> tên list nội bộ."""
    return next((k for k, v in TEN_DS.items() if v == ten_ds), "")


__all__ = ["LICH_SU_HS", "THEO_DOI", "so_sanh", "dong", "trai_phang", "cua_ho_so", "chuan",
           "co_the_khoi_phuc", "ds_goc", "TAO", "SUA", "XOA", "KHOI_PHUC"]
