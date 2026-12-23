"""Phụ huynh tự cập nhật email qua biểu mẫu (không đăng nhập).

Phụ huynh nhập họ tên học sinh, chọn lớp, nhập email → app tìm hồ sơ nhập học đang học đúng tên
+ lớp của năm học → ghi vào cột Email SLL. Mỗi lượt gửi ghi một dòng nhật ký (CapNhat_EmailPHHS)
kèm email cũ; lượt không khớp / trùng tên không ghi đè hồ sơ, để nhân viên xử lý.
Đường dẫn chứa mã đã ký (năm học + hạn), sửa tay thì không mở được.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
from datetime import date, datetime

import pandas as pd

from .schema import CAP_NHAT_EMAIL, NHAP_HOC
from .services import _chuan_ten

THAM_SO = "em"  # ?em=<mã>
NGHI = ("Rút hồ sơ", "Không học tiếp")
DA_CAP_NHAT, KHONG_THAY, TRUNG_TEN = "Đã cập nhật", "Không tìm thấy HS", "Trùng tên, chưa ghi"
_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _ky(phan: str, bi_mat: str) -> str:
    return _b64(hmac.new(f"email-phhs:{bi_mat}".encode(), phan.encode(), hashlib.sha256)
                .digest()[:9])


def tao_ma(nam_hoc: str, han: date, bi_mat: str) -> str:
    phan = _b64(f"{nam_hoc}|{han:%y%m%d}".encode())
    return f"{phan}.{_ky(phan, bi_mat)}"


def doc_ma(ma: str, bi_mat: str, hom_nay: date | None = None) -> tuple[dict | None, str]:
    try:
        phan, ky = str(ma or "").strip().split(".", 1)
        if not hmac.compare_digest(ky, _ky(phan, bi_mat)):
            raise ValueError
        nam, h = base64.urlsafe_b64decode(phan + "=" * (-len(phan) % 4)).decode().split("|")
        han = date(2000 + int(h[:2]), int(h[2:4]), int(h[4:6]))
    except Exception:  # noqa: BLE001
        return None, "Đường dẫn cập nhật không hợp lệ."
    if (hom_nay or date.today()) > han:
        return None, "Đợt cập nhật email đã kết thúc."
    return {"nam_hoc": nam, "han": han}, ""


def dang_hoc(nh_items: list[dict], nam_hoc: str) -> list[dict]:
    return [r for r in nh_items if str(r.get("NamHoc") or "") == nam_hoc
            and (r.get("TinhTrangHS") or "") not in NGHI]


def _lop_key(lop: str):
    m = re.match(r"(\d+)", lop)
    return (int(m.group(1)) if m else 99, lop)


def ds_lop(nh_items: list[dict], nam_hoc: str) -> list[str]:
    """Các lớp đang có học sinh (cho ô chọn lớp)."""
    return sorted({str(r.get("LopHoc") or "").strip() for r in dang_hoc(nh_items, nam_hoc)}
                  - {""}, key=_lop_key)


def kiem_tra(ho_ten: str, lop: str, email: str, lops: list[str]) -> list[str]:
    loi = []
    if not " ".join(str(ho_ten or "").split()):
        loi.append("Nhập **họ và tên học sinh**.")
    if lop not in lops:
        loi.append("Chọn **lớp** của học sinh.")
    if not _EMAIL.fullmatch(str(email or "").strip()):
        loi.append("**Email** chưa đúng (vd tenphuhuynh@gmail.com).")
    return loi


def tim_hs(nh_items: list[dict], nam_hoc: str, ho_ten: str, lop: str) -> list[dict]:
    ten = _chuan_ten(ho_ten)
    return [r for r in dang_hoc(nh_items, nam_hoc)
            if str(r.get("LopHoc") or "").strip() == lop and _chuan_ten(r.get("HoTen")) == ten]


def ghi(storage, nh_items: list[dict], nam_hoc: str, ho_ten: str, lop: str, email: str,
        bay_gio: datetime | None = None) -> str:
    """Cập nhật Email SLL nếu khớp đúng 1 học sinh; luôn ghi nhật ký. Trả về kết quả."""
    email = str(email).strip().lower()
    hs = tim_hs(nh_items, nam_hoc, ho_ten, lop)
    kq = DA_CAP_NHAT if len(hs) == 1 else (TRUNG_TEN if hs else KHONG_THAY)
    cu = ""
    if kq == DA_CAP_NHAT:
        cu = str(hs[0].get("EmailSLL") or "")
        if cu.lower() != email:
            storage.update_item(NHAP_HOC.name, hs[0]["id"], {"EmailSLL": email})
    _dam_bao_list(storage)
    storage.create_item(CAP_NHAT_EMAIL.name, {
        "ThoiGian": f"{bay_gio or datetime.now():%Y-%m-%d %H:%M:%S}", "NamHoc": nam_hoc,
        "HoTen": " ".join(str(ho_ten).split())[:80], "LopHoc": lop, "Email": email,
        "EmailCu": cu, "KetQua": kq, "NhapHocID": str(hs[0]["id"]) if len(hs) == 1 else ""})
    return kq


def _dam_bao_list(storage) -> None:
    from .services import dam_bao_cot
    dam_bao_cot(storage, CAP_NHAT_EMAIL, "KetQua")


def chua_cap_nhat(nh_items: list[dict], log: list[dict], nam_hoc: str,
                  kieu: str = "chua_co_email") -> pd.DataFrame:
    """Học sinh đang học chưa có email ("chua_co_email") hoặc chưa gửi biểu mẫu thành công
    trong năm học ("chua_gui")."""
    da_gui = {str(r.get("NhapHocID")) for r in log
              if r.get("KetQua") == DA_CAP_NHAT and str(r.get("NamHoc") or "") == nam_hoc}
    rows = []
    for r in dang_hoc(nh_items, nam_hoc):
        email = str(r.get("EmailSLL") or "").strip()
        if (kieu == "chua_gui" and str(r.get("id")) in da_gui) or (kieu != "chua_gui" and email):
            continue
        rows.append({"Lớp": str(r.get("LopHoc") or "").strip() or "Chưa xếp lớp",
                     "Họ tên học sinh": r.get("HoTen") or "",
                     "SĐT liên lạc": r.get("DienThoaiSLL") or r.get("DienThoaiMe")
                     or r.get("DienThoaiBo") or "", "Email hiện có": email})
    df = pd.DataFrame(rows, columns=["Lớp", "Họ tên học sinh", "SĐT liên lạc", "Email hiện có"])
    return df.sort_values(["Lớp", "Họ tên học sinh"],
                          key=lambda s: s.map(_lop_key) if s.name == "Lớp" else s
                          ).reset_index(drop=True)
