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
DA_GHEP, DA_KHOI_PHUC = "Đã cập nhật (nhân viên ghép)", "Đã khôi phục email cũ"
# Trạng thái từng em trong báo cáo
TT_DA, TT_CU, TT_CHUA = "Đã cập nhật", "Chưa cập nhật (có email cũ)", "Chưa cập nhật (chưa có email)"


def la_da_cap_nhat(kq) -> bool:
    return str(kq or "").startswith(DA_CAP_NHAT)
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
              if la_da_cap_nhat(r.get("KetQua")) and str(r.get("NamHoc") or "") == nam_hoc}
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


def trang_thai(nh_items: list[dict], log: list[dict], nam_hoc: str) -> pd.DataFrame:
    """Mỗi học sinh đang học: đã cập nhật qua biểu mẫu / chưa (có email cũ) / chưa có email."""
    lan_cuoi: dict[str, str] = {}
    for r in log:
        if la_da_cap_nhat(r.get("KetQua")) and str(r.get("NamHoc") or "") == nam_hoc:
            k = str(r.get("NhapHocID"))
            lan_cuoi[k] = max(lan_cuoi.get(k, ""), str(r.get("ThoiGian") or ""))
    rows = []
    for r in dang_hoc(nh_items, nam_hoc):
        email = str(r.get("EmailSLL") or "").strip()
        k = str(r.get("id"))
        tt = TT_DA if k in lan_cuoi else (TT_CU if email else TT_CHUA)
        rows.append({"Lớp": str(r.get("LopHoc") or "").strip() or "Chưa xếp lớp",
                     "Họ tên học sinh": r.get("HoTen") or "",
                     "SĐT liên lạc": r.get("DienThoaiSLL") or r.get("DienThoaiMe")
                     or r.get("DienThoaiBo") or "", "Email hiện có": email,
                     "Trạng thái": tt, "Cập nhật lúc": lan_cuoi.get(k, "")})
    df = pd.DataFrame(rows, columns=["Lớp", "Họ tên học sinh", "SĐT liên lạc", "Email hiện có",
                                     "Trạng thái", "Cập nhật lúc"])
    return df.sort_values(["Lớp", "Họ tên học sinh"],
                          key=lambda s: s.map(_lop_key) if s.name == "Lớp" else s
                          ).reset_index(drop=True)


def theo_lop(tt: pd.DataFrame) -> pd.DataFrame:
    """Đếm theo lớp: sĩ số, đã cập nhật, chưa cập nhật (trong đó chưa có email), % hoàn thành."""
    if tt.empty:
        return pd.DataFrame(columns=["Lớp", "Sĩ số", "Đã cập nhật", "Chưa cập nhật",
                                     "Chưa có email", "Hoàn thành (%)"])
    g = tt.groupby("Lớp", sort=False).agg(**{
        "Sĩ số": ("Trạng thái", "size"),
        "Đã cập nhật": ("Trạng thái", lambda s: int((s == TT_DA).sum())),
        "Chưa có email": ("Trạng thái", lambda s: int((s == TT_CHUA).sum()))}).reset_index()
    g.insert(3, "Chưa cập nhật", g["Sĩ số"] - g["Đã cập nhật"])
    g["Hoàn thành (%)"] = (100 * g["Đã cập nhật"] / g["Sĩ số"]).round(1)
    return g


def ghep(storage, dong: dict, hs: dict, nguoi: str = "") -> None:
    """Nhân viên ghép một lượt gửi chưa khớp vào đúng học sinh: ghi email + cập nhật nhật ký."""
    email = str(dong.get("Email") or "").strip().lower()
    cu = str(hs.get("EmailSLL") or "")
    storage.update_item(NHAP_HOC.name, hs["id"], {"EmailSLL": email})
    storage.update_item(CAP_NHAT_EMAIL.name, dong["id"], {
        "KetQua": DA_GHEP + (f" — {nguoi}" if nguoi else ""), "NhapHocID": str(hs["id"]),
        "EmailCu": cu})


def khoi_phuc(storage, dong: dict, nguoi: str = "") -> None:
    """Trả lại email cũ cho hồ sơ (lượt gửi nhập nhầm / ghi nhầm em khác)."""
    storage.update_item(NHAP_HOC.name, dong["NhapHocID"], {"EmailSLL": dong.get("EmailCu") or ""})
    storage.update_item(CAP_NHAT_EMAIL.name, dong["id"], {
        "KetQua": DA_KHOI_PHUC + (f" — {nguoi}" if nguoi else "")})


# ------------------------------------------------------------------ giáo viên chủ nhiệm nhập
DA_GVCN = "Đã cập nhật (GVCN"  # + " <tên>)" — bắt đầu bằng DA_CAP_NHAT nên tính là đã cập nhật


def ma_lop(nam_hoc: str, lop: str, bi_mat: str) -> str:
    """Mã xác nhận 6 số của một lớp (nhân viên gửi riêng cho GVCN lớp đó)."""
    h = hmac.new(f"gvcn:{bi_mat}".encode(), f"{nam_hoc}|{lop}".encode(), hashlib.sha256)
    return f"{int.from_bytes(h.digest()[:4], 'big') % 1_000_000:06d}"


def dung_ma_lop(nam_hoc: str, lop: str, ma: str, bi_mat: str) -> bool:
    return hmac.compare_digest(re.sub(r"\D", "", str(ma or "")), ma_lop(nam_hoc, lop, bi_mat))


def hs_lop(nh_items: list[dict], nam_hoc: str, lop: str) -> list[dict]:
    """Học sinh đang học của lớp, xếp theo tên (họ tên cuối) như sổ điểm."""
    ds = [r for r in dang_hoc(nh_items, nam_hoc) if str(r.get("LopHoc") or "").strip() == lop]
    return sorted(ds, key=lambda r: (_chuan_ten(r.get("HoTen")).split() or [""])[::-1])


def kiem_email(email: str) -> bool:
    return bool(_EMAIL.fullmatch(str(email or "").strip()))


def luu_lop(storage, hs: list[dict], emails: dict, nam_hoc: str, lop: str, gvcn: str,
            log: list[dict], progress=None) -> tuple[int, list[str]]:
    """GVCN lưu bảng email của lớp: ghi Email SLL dòng đổi; ghi nhật ký dòng đổi hoặc chưa xác
    nhận năm nay (để tính "đã cập nhật"). Email sai định dạng: không ghi gì, trả về lỗi."""
    sai = [f"{r.get('HoTen')}: “{emails.get(str(r['id']), '')}”" for r in hs
           if str(emails.get(str(r["id"])) or "").strip()
           and not kiem_email(emails.get(str(r["id"])))]
    if sai:
        return 0, sai
    da_xn = {str(r.get("NhapHocID")) for r in log
             if la_da_cap_nhat(r.get("KetQua")) and str(r.get("NamHoc") or "") == nam_hoc}
    viec = []
    for r in hs:
        moi = str(emails.get(str(r["id"])) or "").strip().lower()
        cu = str(r.get("EmailSLL") or "").strip()
        if moi and (moi != cu.lower() or str(r["id"]) not in da_xn):
            viec.append((r, moi, cu))
    if not viec:
        return 0, []
    _dam_bao_list(storage)
    kq = f"{DA_GVCN}{(': ' + gvcn) if gvcn else ''})"
    luc = f"{datetime.now():%Y-%m-%d %H:%M:%S}"
    from concurrent.futures import ThreadPoolExecutor

    def mot(v):
        r, moi, cu = v
        if moi != cu.lower():
            storage.update_item(NHAP_HOC.name, r["id"], {"EmailSLL": moi})
        storage.create_item(CAP_NHAT_EMAIL.name, {
            "ThoiGian": luc, "NamHoc": nam_hoc, "HoTen": r.get("HoTen") or "", "LopHoc": lop,
            "Email": moi, "EmailCu": cu, "KetQua": kq, "NhapHocID": str(r["id"])})

    xong = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for _ in pool.map(mot, viec):
            xong += 1
            if progress:
                progress(xong, len(viec))
    return xong, []
