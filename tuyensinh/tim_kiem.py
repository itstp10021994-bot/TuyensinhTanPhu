"""Tìm kiếm và chuẩn hóa chuỗi (tách từ services.py, 2.30.0).

Một quy tắc cho mọi ô tìm trong app: gõ có dấu -> đúng cụm đã gõ; gõ không dấu -> khớp ĐẦU CHỮ,
không cần thứ tự; dãy số (SĐT, mã) khớp cả ở giữa. So trùng dùng _chuan_ten (giữ dấu).
Hàm thuần, không đọc / ghi dữ liệu — services.py xuất lại mọi tên ở đây.
"""
from __future__ import annotations

import re
from functools import lru_cache

import pandas as pd


def normalize_phone(v: str | None) -> str:
    digits = re.sub(r"\D", "", str(v or ""))
    if digits.startswith("84") and len(digits) == 11:
        digits = "0" + digits[2:]
    return digits


def phone_query(q: str) -> str:
    """Ô tìm kiếm là SĐT (chỉ số, dấu cách, +, -, .) → SĐT chuẩn hóa; ngược lại "".
    Tránh "Đồng Bộ 772" khớp mọi SĐT có "772"."""
    q = (q or "").strip()
    return normalize_phone(q) if q and re.fullmatch(r"[\d\s+().-]+", q) else ""


def _chuan_ten(s) -> str:
    """Chữ thường, chuẩn Unicode (NFC), gộp khoảng trắng — giữ nguyên dấu tiếng Việt."""
    import unicodedata
    return " ".join(unicodedata.normalize("NFC", str(s or "")).lower().split())


@lru_cache(maxsize=1 << 16)
def bo_dau(s) -> str:
    """Bỏ dấu tiếng Việt để tìm kiếm ("Nguyễn Đức" -> "nguyen duc"); chữ thường, gộp khoảng trắng.
    Chỉ dùng cho TÌM KIẾM — không dùng để so trùng (Lê Thiên An ≠ Lê Thiên Ân)."""
    import unicodedata
    t = unicodedata.normalize("NFD", _chuan_ten(s))
    return "".join(c for c in t if unicodedata.category(c) != "Mn").replace("đ", "d")


def co_dau(q: str) -> bool:
    """Từ khóa có gõ dấu tiếng Việt không."""
    return bo_dau(q) != _chuan_ten(q)


def _khop_dau_chu(van_ban: str, q: str) -> bool:
    """Gõ không dấu: mỗi chữ của từ khóa là ĐẦU một chữ trong văn bản (bỏ dấu), không cần thứ tự
    ("nguy va" ra "Nguyễn Văn An"; "an" không ra "Trần"). Dãy số (SĐT, mã) khớp cả ở giữa."""
    chu_vb = re.split(r"[^0-9a-z]+", bo_dau(van_ban))
    for c in re.split(r"[^0-9a-z]+", bo_dau(q)):
        if not c:
            continue
        if c.isdigit():
            if not any(c in w for w in chu_vb):
                return False
        elif not any(w.startswith(c) for w in chu_vb):
            return False
    return True


def khop_tim(cot: pd.Series, q: str) -> pd.Series:
    """Ô tìm nhanh trên một cột: gõ có dấu -> chứa đúng cụm đó (như trước); gõ không dấu -> khớp
    đầu chữ, không cần thứ tự (_khop_dau_chu)."""
    ten = cot.fillna("").astype(str)
    if co_dau(q):
        qn = _chuan_ten(q)
        return ten.map(_chuan_ten).str.contains(qn, regex=False)
    return ten.map(lambda t: _khop_dau_chu(t, q))


def khop_chuoi(van_ban, q: str) -> bool:
    """Cùng quy tắc với khop_tim, cho một chuỗi (dòng nhật ký, nhận xét, ô bảng ghép lại)."""
    qn = _chuan_ten(q)
    if not qn:
        return True
    if co_dau(q):
        return qn in _chuan_ten(van_ban)
    return _khop_dau_chu(str(van_ban or ""), q)


def loc_bang(df: pd.DataFrame, q: str, cot: list | None = None) -> pd.DataFrame:
    """Lọc bảng theo ô tìm nhanh: mỗi dòng ghép các cột `cot` (mặc định mọi cột) rồi khop_chuoi."""
    if not _chuan_ten(q) or df.empty:
        return df
    x = df[cot] if cot else df
    return df[[khop_chuoi(" ".join(map(str, r)), q) for r in x.itertuples(index=False)]]


def tim_ho_so(df: pd.DataFrame, q: str, cot_ten: tuple, cot_ma: tuple = (),
              cot_sdt: tuple = ()) -> tuple[pd.DataFrame, bool]:
    """Tìm chính xác: gõ đủ họ tên (≥ 2 chữ) -> đúng họ tên đó ("lê thiên an" không ra
    "Lê Thiên Anh" / "Lê Thiên Ân"); gõ một chữ -> tên có đúng chữ đó; mã -> đúng mã; SĐT ->
    chứa dãy số. Không có kết quả chính xác -> trả kết quả gần đúng (chứa chuỗi), cờ False."""
    qn = _chuan_ten(q)
    if not qn or df.empty:
        return df, True
    phone = phone_query(q)
    mask = pd.Series(False, index=df.index)
    if phone:
        for c in cot_sdt:
            if c in df:
                mask |= df[c].map(normalize_phone).str.contains(phone, regex=False)
        return df[mask], True
    nhieu_chu = " " in qn
    for c in cot_ten:
        if c in df:
            ten = df[c].map(_chuan_ten)
            mask |= (ten == qn) if nhieu_chu else ten.map(lambda t: qn in t.split())
    for c in cot_ma:
        if c in df:
            mask |= df[c].map(_chuan_ten) == qn
    if mask.any():
        return df[mask], True
    if not co_dau(q):  # gõ không dấu: so đúng họ tên / đúng chữ sau khi bỏ dấu -> vẫn là "chính xác"
        qk = bo_dau(q)
        for c in cot_ten:
            if c in df:
                ten = df[c].map(bo_dau)
                mask |= (ten == qk) if nhieu_chu else ten.map(lambda t: qk in t.split())
        if mask.any():
            return df[mask], True
    gan = pd.Series(False, index=df.index)
    for c in (*cot_ten, *cot_ma):
        if c in df:
            gan |= df[c].map(_chuan_ten).str.contains(qn, regex=False)
    if not gan.any() and not co_dau(q):
        for c in cot_ten:
            if c in df:
                gan |= khop_tim(df[c], q)
    return df[gan], False
