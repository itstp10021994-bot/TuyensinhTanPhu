"""Biểu mẫu đăng ký Sự kiện tuyển sinh cho phụ huynh (không cần đăng nhập).

Nhân sự tuyển sinh nhập tên sự kiện → app tạo đường dẫn / mã QR có mã đã ký (tên sự kiện, năm
học, hạn nhận đăng ký). Phụ huynh mở đường dẫn, điền biểu mẫu → app ghi thẳng một liên hệ vào
Data_TuyenSinh (Nguồn = Sự kiện tuyển sinh, Chi tiết sự kiện = tên sự kiện). Mã sai chữ ký / quá
hạn thì biểu mẫu không mở. Biểu mẫu chỉ ghi thêm, không đọc / hiện dữ liệu nào cho phụ huynh.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import time
from datetime import date
from functools import lru_cache

from . import services
from .schema import NGUON_SU_KIEN, TUYEN_SINH

THAM_SO = "dk"  # ?dk=<mã> trên đường dẫn
MAX_TEN = 120
NGUOI_GHI = "PHHS (biểu mẫu sự kiện)"


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _ky(phan: str, bi_mat: str, n: int = 12) -> str:
    return _b64(hmac.new(f"su-kien:{bi_mat}".encode(), phan.encode(), hashlib.sha256)
                .digest()[:n])


_TACH = "\x1f"  # mã gọn (bản 2): "tên␟2027-2028␟270115" — đường dẫn ngắn, QR thưa dễ quét


def tao_ma(ten: str, nam_hoc: str, han: date, bi_mat: str) -> str:
    """Mã đã ký cho đường dẫn biểu mẫu."""
    ten = " ".join(str(ten or "").split())
    if not ten:
        raise ValueError("Chưa nhập tên sự kiện.")
    if len(ten) > MAX_TEN:
        raise ValueError(f"Tên sự kiện tối đa {MAX_TEN} ký tự.")
    phan = _b64(_TACH.join((ten, nam_hoc, f"{han:%y%m%d}")).encode())
    return f"{phan}.{_ky(phan, bi_mat, 9)}"


def doc_ma(ma: str, bi_mat: str, hom_nay: date | None = None) -> tuple[dict | None, str]:
    """(sự kiện {ten, nam_hoc, han}, "") hoặc (None, lý do không mở được)."""
    try:
        phan, ky = str(ma or "").strip().split(".", 1)
        if not hmac.compare_digest(ky, _ky(phan, bi_mat, 12 if len(ky) == 16 else 9)):
            return None, "Đường dẫn đăng ký không hợp lệ."
        raw = _unb64(phan).decode()
        if raw.startswith("{"):  # mã bản 1 (JSON) đã phát trước đây
            d = json.loads(raw)
            ten, nam, han = d["t"], d["n"], date.fromisoformat(d["h"])
        else:
            ten, nam, h = raw.split(_TACH)
            han = date(2000 + int(h[:2]), int(h[2:4]), int(h[4:6]))
        sk = {"ten": str(ten)[:MAX_TEN], "nam_hoc": str(nam), "han": han}
    except (ValueError, KeyError, TypeError, IndexError, UnicodeDecodeError):  # mã hỏng / bị sửa
        return None, "Đường dẫn đăng ký không hợp lệ."
    if (hom_nay or date.today()) > sk["han"]:
        return None, f"Sự kiện **{sk['ten']}** đã hết hạn nhận đăng ký."
    return sk, ""


# Biểu mẫu online: họ tên HS, họ tên phụ huynh, SĐT, khối cần tư vấn (6–12)
KHOI_TU_VAN = tuple(str(k) for k in range(6, 13))


# ---------------------------------------------------------------- chọn trường từ danh mục
TRUONG_KHAC = "Trường khác (không có trong danh sách)"
CAP_DK = {"THCS", "THPT", "Liên cấp", ""}   # học sinh khối 6–12: bỏ mầm non, tiểu học
TINH_UU_TIEN = "Thành phố Đồng Nai"          # tỉnh của Trường Tân Phú: xếp trường ở đây lên đầu


def ds_tinh() -> list[str]:
    """Tỉnh / thành phố theo địa giới mới (34 đơn vị) — cùng danh mục với form trong app;
    tỉnh của Trường Tân Phú xếp đầu."""
    from . import danh_muc

    ds = list(danh_muc.load()["tinh"])
    return sorted(ds, key=lambda t: (t != TINH_UU_TIEN, danh_muc.fold(t)))


def ds_xa(tinh: str | None) -> list[str]:
    """Phường / xã mới (sau sáp nhập) của tỉnh — giống ô Phường/Xã trong app."""
    from . import danh_muc

    return danh_muc.xa_of(tinh or "") if tinh else []


@lru_cache(maxsize=512)
def _ds_truong(tinh: str, xa: str) -> tuple[str, ...]:
    from . import danh_muc

    return tuple(t for t in danh_muc.truong_hoc(tinh, xa)
                 if danh_muc.cap_hoc(t, tinh, xa) in CAP_DK)


def ds_truong(tinh: str | None, xa: str | None = None) -> list[str]:
    """Trường THCS / THPT / liên cấp trong danh mục của app theo Phường/Xã đã chọn (chưa chọn xã:
    cả tỉnh) — giống gợi ý "Tên trường" của form Thêm liên hệ."""
    return list(_ds_truong(tinh or "", xa or "")) if tinh else []


def truong_da_chon(tinh: str | None, xa: str | None, ten: str | None,
                   ten_khac: str = "") -> dict:
    """Lựa chọn 3 ô (Tỉnh · Phường/Xã · Trường) -> các cột ghi vào hồ sơ. Chỉ nhận trường có
    trong danh mục của đúng tỉnh / xã đã chọn (hoặc "Trường khác" + tên tự ghi)."""
    out = {"TruongCu_Tinh": tinh or "", "TruongCu_PhuongXa": xa or ""}
    if ten == TRUONG_KHAC:
        out["TruongCu"] = " ".join(str(ten_khac or "").split())
    elif ten and ten in ds_truong(tinh, xa):
        out["TruongCu"] = ten
    return {k: v for k, v in out.items() if v}


def kiem_tra(d: dict, can_ten_ph: bool = True, khois: tuple = KHOI_TU_VAN) -> list[str]:
    """Lỗi nhập (rỗng = hợp lệ). Biểu mẫu online hỏi cả họ tên phụ huynh; phiếu giấy thì không."""
    loi = []
    if not str(d.get("HoTenHS") or "").strip():
        loi.append("Nhập **họ và tên học sinh**.")
    if can_ten_ph and not str(d.get("TenLienHe") or "").strip():
        loi.append("Nhập **họ và tên phụ huynh**.")
    if str(d.get("Khoi") or "") not in khois:
        loi.append(f"Chọn **khối lớp đang học** (khối {khois[0]}–{khois[-1]}).")
    if can_ten_ph and not str(d.get("TruongCu") or "").strip():
        loi.append("Ghi **tên trường** (đã chọn Trường khác)." if d.get("TruongChon") == TRUONG_KHAC
                   else "Chọn **trường đang theo học** trong danh sách (gõ tên để tìm).")
    link = str(d.get("LinkFB") or "").strip().lower()
    if link and not re.search(r"(^|[/.])(facebook\.com|fb\.com|fb\.me|m\.me)(/|$)", link):
        loi.append("**Link Facebook** chưa đúng (vd https://facebook.com/ten.phu.huynh) — hoặc để "
                   "trống.")
    if can_ten_ph and d.get("ThamGia") not in ("Có", "Không"):
        loi.append("Chọn **xác nhận đăng ký tham gia sự kiện** (Có / Không).")
    sdt = services.normalize_phone(d.get("SDT"))
    if not re.fullmatch(r"0\d{9}", sdt or ""):
        loi.append("**Số điện thoại** chưa đúng (10 số, vd 0901234567).")
    if not d.get("DongY"):
        loi.append("Cần tick **đồng ý nhận liên hệ hướng dẫn tham gia sự kiện** từ Trường Tân Phú.")
    return loi


_NHAN = {"HoTenHS": 80, "TenLienHe": 80, "TruongCu": 120, "CauHoi": 1000, "TenFB": 80,
         "LinkFB": 300}
THAM_GIA = "Xác nhận tham gia sự kiện"  # dòng ghi trong Nội dung đã trao đổi: "…: Có / Không"


def ban_ghi(d: dict, sk: dict, hom_nay: date | None = None) -> dict:
    """Liên hệ Data tuyển sinh từ câu trả lời của phụ huynh."""
    s = {k: " ".join(str(d.get(k) or "").split())[:n] for k, n in _NHAN.items()}
    out = {
        "NamHoc": sk["nam_hoc"], "NgayLienHe": (hom_nay or date.today()).isoformat(),
        "SDT": services.normalize_phone(d.get("SDT")), "Nguon": NGUON_SU_KIEN,
        "SuKien": sk["ten"], "TenLienHe": s["TenLienHe"], "TrangThai": "Tư vấn",
        # chưa có tên học sinh (biểu mẫu chỉ hỏi phụ huynh): ghi tạm, Tuyển sinh sửa khi gọi tư vấn
        "HoTenHS": s["HoTenHS"] or f"Con của PH {s['TenLienHe'] or '(chưa rõ)'}",
        "Khoi": str(d.get("Khoi") or ""),
        "PhanHe": d.get("PhanHe") if d.get("PhanHe") in ("IEP", "ESL") else "",
        "GioiTinh": d.get("GioiTinh") if d.get("GioiTinh") in ("Nam", "Nữ") else "",
        "CheDo": d.get("CheDo") if d.get("CheDo") in ("Nội trú", "Bán trú", "Ngoại trú") else "",
        "TruongCu": s["TruongCu"], "NgaySinh": d.get("NgaySinh") or None,
        # chọn từ danh mục: ghi luôn Tỉnh + Phường/Xã (giống form Thêm liên hệ trong app)
        "TruongCu_Tinh": str(d.get("TruongCu_Tinh") or "")[:80],
        "TruongCu_PhuongXa": str(d.get("TruongCu_PhuongXa") or "")[:80],
        "GhiChu": "\n".join(x for x in (
            f"{THAM_GIA}: {d['ThamGia']}" if d.get("ThamGia") in ("Có", "Không") else "",
            f"Tên Facebook: {s['TenFB']}" if s["TenFB"] else "",
            f"Link Facebook: {s['LinkFB']}" if s["LinkFB"] else "",
            f"Phụ huynh hỏi (biểu mẫu sự kiện): {s['CauHoi']}" if s["CauHoi"] else "") if x),
    }
    return {k: v for k, v in out.items() if v not in (None, "")}


def ghi_dang_ky(storage, items: list[dict], rec: dict) -> str:
    """Ghi vào Data_TuyenSinh. Đã có liên hệ trùng họ tên + SĐT cùng năm học thì không tạo bản
    mới mà ghi thêm vào nội dung trao đổi của liên hệ đó. Trả về "moi" / "trung"."""
    trung = services.find_duplicates(items, rec)
    if trung:
        cu = trung[0]
        note = f"{date.today():%d/%m/%Y} đăng ký lại tại sự kiện {rec['SuKien']}"
        if rec.get("GhiChu"):
            note += f" — {rec['GhiChu']}"
        storage.update_item(TUYEN_SINH.name, cu["id"],
                            {"GhiChu": f"{cu.get('GhiChu') or ''}\n{note}".strip()})
        return "trung"
    services.save_tuyen_sinh(storage, rec)
    return "moi"


class GioiHan:
    """Chống gửi dồn: tối đa `n` lượt / `giay` giây cho mỗi sự kiện (chung mọi người)."""

    def __init__(self, n: int = 40, giay: int = 60):
        self.n, self.giay, self.luot = n, giay, {}

    def cho_phep(self, khoa: str, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        ds = [t for t in self.luot.get(khoa, []) if now - t < self.giay]
        if len(ds) >= self.n:
            self.luot[khoa] = ds
            return False
        self.luot[khoa] = [*ds, now]
        return True


def tham_gia(ghi_chu) -> str:
    """"Có" / "Không" / "" — xác nhận tham gia sự kiện phụ huynh chọn trên biểu mẫu."""
    m = re.findall(rf"{THAM_GIA}: (Có|Không)", str(ghi_chu or ""))
    return m[-1] if m else ""
