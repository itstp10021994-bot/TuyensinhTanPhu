"""Giao diện Sự kiện tuyển sinh: trang tạo biểu mẫu (nhân sự tuyển sinh) và trang biểu mẫu cho
phụ huynh (mở bằng đường dẫn / mã QR, không cần đăng nhập)."""
from __future__ import annotations

import base64
import io
from datetime import date, timedelta
from html import escape
from pathlib import Path
from urllib.parse import urlencode, urlparse

import pandas as pd
import streamlit as st

from . import ban_in, config, su_kien as SK, ui
from .schema import KHOI, NGUON_SU_KIEN, TUYEN_SINH

MAX_LUOT_PHIEN = 10  # mỗi trình duyệt gửi tối đa 10 lượt / phiên
XANH_DAM = "#0B3B8C"  # màu mã QR / biểu mẫu phụ huynh
LOGO = Path(__file__).resolve().parents[1] / "static" / "logo_truong.png"


@st.cache_resource

def _ICO(ten: str) -> str:
    """Biểu tượng Material (cùng bộ icon với app) thay cho emoji — hiện giống nhau mọi máy."""
    return f'<span class="ms" aria-hidden="true">{escape(ten)}</span>'

def _gioi_han() -> SK.GioiHan:
    return SK.GioiHan()


def duong_dan(ma: str) -> str:
    """Đường dẫn biểu mẫu trên chính địa chỉ app đang chạy."""
    try:
        u = urlparse(st.context.url or "")
        goc = f"{u.scheme}://{u.netloc}/" if u.netloc else "/"
    except (AttributeError, ValueError, TypeError):  # chạy ngoài phiên trình duyệt
        goc = "/"
    return f"{goc}?{urlencode({SK.THAM_SO: ma})}"


def qr_png(url: str, scale: int = 12) -> bytes:
    """Mã QR màu xanh đậm trên nền trắng (đủ viền trắng để máy quét đọc nhanh)."""
    import segno

    b = io.BytesIO()
    segno.make(url, error="m").save(b, kind="png", scale=scale, border=4, dark=XANH_DAM,
                                    light="#FFFFFF")
    return b.getvalue()


# ------------------------------------------------------------------ nhân sự tuyển sinh
def tao_bieu_mau(key: str = "sk"):
    """Nhập tên sự kiện → đường dẫn + mã QR biểu mẫu cho phụ huynh."""
    nams = config.school_years()
    nam_ui = ui.nam_hoc()
    c1, c2, c3 = st.columns([2.2, 1, 1], vertical_alignment="bottom")
    ten = c1.text_input("Tên sự kiện", key=f"{key}_ten", max_chars=SK.MAX_TEN,
                        placeholder="Vd Ngày hội tư vấn tuyển sinh 14/12/2026")
    nam = c2.selectbox("Năm học tuyển sinh", nams,
                       index=nams.index(nam_ui) if nam_ui in nams else len(nams) - 1,
                       key=f"{key}_nam", help="Liên hệ phụ huynh đăng ký được ghi vào năm học này")
    han = c3.date_input("Nhận đăng ký đến hết ngày", date.today() + timedelta(days=30),
                        min_value=date.today(), format="DD/MM/YYYY", key=f"{key}_han")
    if not ten.strip():
        st.caption("Nhập tên sự kiện để tạo biểu mẫu. Phụ huynh đăng ký sẽ vào Data tuyển sinh với "
                   f"Nguồn = **{NGUON_SU_KIEN}**, Chi tiết sự kiện = tên sự kiện.")
        return
    try:
        ma = SK.tao_ma(ten, nam, han, ui.cookie_secret())
    except ValueError as e:
        st.error(str(e))
        return
    url = duong_dan(ma)
    png = qr_png(url)
    q, thong_tin = st.columns([1, 2.2], vertical_alignment="center", gap="medium")
    q.image(png, width=210)
    with thong_tin:
        st.markdown(f"**{escape(' '.join(ten.split()))}**  \nNăm học {nam} · nhận đăng ký đến "
                    f"hết {han:%d/%m/%Y}")
        st.code(url, language=None, wrap_lines=True)
        b = st.container(horizontal=True, gap="small")
        b.download_button("Tải mã QR", qr_png(url, scale=24), file_name="QR_DangKy_SuKien.png",
                          mime="image/png", icon=":material/qr_code_2:", type="primary",
                          on_click="ignore")
        b.link_button("Mở thử biểu mẫu", url, icon=":material/open_in_new:")
        st.caption("In mã QR lên standee / chiếu màn hình, hoặc gửi đường dẫn qua Zalo, "
                   "Facebook. Cùng tên sự kiện, năm học, hạn thì đường dẫn luôn giống nhau.")
    ten_gon = " ".join(ten.split())
    sk = {"ten": ten_gon, "nam_hoc": nam, "han": han}
    st.markdown("##### Bản in & phiếu giấy")
    o1, o2, o3 = st.columns(3, gap="small")
    with o1.container(key=f"{key}_o_phieu", height="stretch"):
        _o_tieu_de("receipt_long", "Phiếu thông tin",
                   "A4 ngang, cắt 4 phiếu. QR biểu mẫu ở đầu phiếu, tên sự kiện dưới tiêu đề.")
        st.download_button("Tải phiếu (PDF)",
                           lambda: ban_in.phieu_thong_tin_pdf(ten_gon, nam, url),
                           file_name="PhieuThongTin_SuKien.pdf", mime="application/pdf",
                           icon=":material/download:", on_click="ignore", type="primary",
                           width="stretch", key=f"{key}_tai_phieu")
    with o2.container(key=f"{key}_o_poster", height="stretch"):
        _o_tieu_de("table_restaurant", "Poster để bàn A4",
                   "A4 dọc cho kệ mica: Đăng ký tư vấn tại đây, QR lớn, hotline.")
        st.download_button("Tải poster (PDF)", lambda: ban_in.poster_pdf(ten_gon, nam, url),
                           file_name="Poster_DangKyTuVan_SuKien.pdf", mime="application/pdf",
                           icon=":material/download:", on_click="ignore", type="primary",
                           width="stretch", key=f"{key}_tai_poster")
    with o3.container(key=f"{key}_o_giay", height="stretch"):
        _o_tieu_de("edit_note", "Nhập phiếu giấy",
                   "Gõ nhanh phiếu phụ huynh viết tay vào Data tuyển sinh của sự kiện.")
        if st.button("Nhập phiếu", icon=":material/keyboard:", type="primary",
                     width="stretch", key=f"{key}_mo_giay"):
            phieu_giay_dialog(key, sk)
    st.caption("In màu khổ A4, tỉ lệ 100% (không chọn \"Vừa trang\") để QR đúng kích thước.")


def _o_tieu_de(icon: str, ten: str, mo_ta: str):
    st.html(f'<div class="tp-o-in"><span class="ico" '
            f'aria-hidden="true">{icon}</span><b>{escape(ten)}</b><p>{escape(mo_ta)}</p></div>')


_COT_GIAY = {"Họ và tên học sinh": "HoTenHS", "Số điện thoại PHHS": "SDT",
             "Đăng ký vào lớp": "Khoi"}


def kiem_phieu_giay(sua: pd.DataFrame) -> tuple[list[dict], list[str]]:
    """Các dòng phiếu giấy đã chuẩn hóa + lỗi từng dòng (dòng trống bỏ qua)."""
    ok, loi = [], []
    for i, r in enumerate(sua.to_dict("records"), 1):
        d = {_COT_GIAY[k]: str(v or "").strip() for k, v in r.items()
             if k in _COT_GIAY and not pd.isna(v)}
        if not any(d.values()):
            continue
        d["Khoi"] = d.get("Khoi", "").removeprefix("Lớp ").strip()
        sai = [x.replace("**", "") for x in SK.kiem_tra({**d, "DongY": True}, can_ten_ph=False,
                                                         khois=KHOI)]
        if sai:
            loi.append(f"Dòng {i}: " + " ".join(sai))
        else:
            ok.append(d)
    return ok, loi


def _luu_giay(dong: list[dict], sk: dict) -> tuple[int, int]:
    """Ghi các phiếu giấy (đã kiểm tra); trả về (mới, trùng ghi thêm vào liên hệ cũ)."""
    kho = ui.storage()
    moi = trung = 0
    for d in dong:
        if SK.ghi_dang_ky(kho, ui.records(TUYEN_SINH), SK.ban_ghi(d, sk)) == "moi":
            moi += 1
        else:
            trung += 1
    return moi, trung


@ui.dialog("Nhập phiếu giấy", width="large")
def phieu_giay_dialog(key: str, sk: dict):
    """Nhập nhanh phiếu viết tay: mỗi dòng họ tên HS, SĐT, lớp → Data tuyển sinh của sự kiện."""
    st.caption("Gõ nhanh từng phiếu, mỗi phiếu một dòng (có thể dán nhiều dòng từ Excel). "
               "Lưu vào Data tuyển sinh với Nguồn = Sự kiện tuyển sinh, Chi tiết sự kiện = "
               f"**{escape(sk['ten'])}**. Trùng họ tên + SĐT thì không tạo bản trùng.")
    n = st.session_state.setdefault(f"{key}_giay_v", 0)
    sua = st.data_editor(
        pd.DataFrame({c: pd.Series(dtype=str) for c in _COT_GIAY}), num_rows="dynamic",
        hide_index=True, width="stretch", key=f"{key}_giay_{n}",
        column_config={"Đăng ký vào lớp": st.column_config.SelectboxColumn(
            options=[f"Lớp {k}" for k in KHOI], width="small")})
    if st.button("Lưu vào Data tuyển sinh", type="primary", icon=":material/save:",
                 key=f"{key}_giay_luu", disabled=sua.dropna(how="all").empty):
        dong, loi = kiem_phieu_giay(sua)
        if loi:  # sửa hết rồi mới lưu: không lưu dở dang
            st.error("Chưa lưu — sửa các dòng sau:\n" + "\n".join(f"- {x}" for x in loi),
                     icon=":material/error:")
        elif dong:
            kq = ui.mutate(_luu_giay, dong, sk)
            if kq is not None:
                st.session_state[f"{key}_giay_v"] = n + 1
                st.toast(f"Đã lưu {kq[0]} phiếu mới" + (
                    f", {kq[1]} phiếu trùng ghi thêm vào liên hệ cũ" if kq[1] else ""),
                    icon=":material/check_circle:")
                st.rerun()


def bang_su_kien(ts: pd.DataFrame) -> pd.DataFrame:
    """Mỗi sự kiện: số đăng ký, chưa tư vấn, nộp hồ sơ, nhập học."""
    sk = ts[ts["Nguon"] == NGUON_SU_KIEN]
    cols = ["Chi tiết sự kiện", "Năm học", "Số đăng ký", "Xác nhận tham gia", "Chưa tư vấn",
            "Nộp hồ sơ", "Nhập học"]
    if sk.empty:
        return pd.DataFrame(columns=cols)
    t = (sk.assign(SuKien=sk["SuKien"].replace("", "(không ghi tên)"))
         .groupby(["SuKien", "NamHoc"], as_index=False)
         .agg(**{"Số đăng ký": ("id", "count"),
                 "Xác nhận tham gia": ("GhiChu", lambda s: int(s.map(SK.tham_gia).eq("Có").sum())),
                 "Chưa tư vấn": ("TinhTrang", lambda s: int((s.str.strip() == "").sum())),
                 "Nộp hồ sơ": ("TrangThai", lambda s: int((s == "Nộp hồ sơ").sum())),
                 "Nhập học": ("TrangThai", lambda s: int((s == "Nhập học").sum()))})
         .rename(columns={"SuKien": "Chi tiết sự kiện", "NamHoc": "Năm học"}))
    return t.sort_values(["Năm học", "Số đăng ký"], ascending=False)[cols].reset_index(drop=True)


# ------------------------------------------------------------------ trang phụ huynh
_CSS = """<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], header,
[data-testid="stToolbar"] {display:none!important}
.stApp {background: linear-gradient(180deg, #EAF1FB 0%, #F6F8FC 320px) !important}
.block-container {max-width: 720px !important; padding: 1.2rem 1rem 2rem !important}
.dk-hero {border-radius: 20px; padding: 22px 24px 20px; color: #fff;
  background: linear-gradient(135deg, #0B3B8C 0%, #1256C4 60%, #1E78E0 100%);
  box-shadow: 0 10px 30px rgba(11,59,140,.25); position: relative; overflow: hidden}
.dk-hero:after {content:""; position:absolute; right:-60px; top:-60px; width:200px; height:200px;
  border-radius:50%; background: rgba(255,255,255,.08)}
.dk-logo {background:#fff; border-radius:12px; padding:6px 10px; display:inline-block}
.dk-logo img {height:42px; display:block}
.dk-truong {font-size:.82rem; letter-spacing:.02em; opacity:.9; margin:12px 0 2px}
.dk-tieu-de {font-size:1.55rem; font-weight:800; line-height:1.25; margin:0}
.dk-chip {display:inline-flex; gap:6px; align-items:center; margin-top:12px; padding:5px 12px;
  border-radius:999px; background:rgba(255,255,255,.16); font-size:.86rem; font-weight:600}
.dk-loi-moi {color:#3B4A63; font-size:.92rem; margin:14px 4px 6px}
[data-testid="stForm"], .st-key-dk_form {background:#fff; border:1px solid #DCE5F3 !important; border-radius:18px;
  padding: 18px 18px 8px !important; box-shadow: 0 6px 22px rgba(15,40,90,.07)}
.dk-muc {display:flex; align-items:center; gap:10px; margin:6px 0 2px; color:#0B3B8C;
  font-weight:700; font-size:1.02rem}
.dk-muc b {display:inline-flex; width:26px; height:26px; border-radius:50%; align-items:center;
  justify-content:center; background:#0B3B8C; color:#fff; font-size:.85rem}
[data-testid="stForm"] input, [data-testid="stForm"] textarea,
[data-testid="stForm"] [data-baseweb="select"] > div, .st-key-dk_form input,
.st-key-dk_form [data-baseweb="select"] > div {border-radius:10px !important;
  min-height: 44px}
[data-testid="stForm"] label p, .st-key-dk_form label p {font-weight:600; color:#24324A}
.dk-nhom {margin:.35rem 0 -.35rem; font-size:.78rem; font-weight:700; letter-spacing:.05em;
  text-transform:uppercase; color:#0B3B8C}
[data-testid="stFormSubmitButton"] button, .st-key-dk_gui button {min-height:50px; border-radius:12px !important;
  font-size:1.05rem; font-weight:700; border:0 !important;
  background: linear-gradient(135deg, #0B3B8C, #1E78E0) !important; color:#fff !important}
.dk-xong {background:#fff; border-radius:18px; padding:28px 22px; text-align:center;
  border:1px solid #DCE5F3; box-shadow: 0 6px 22px rgba(15,40,90,.07); margin-top:16px}
.dk-xong .ico {font-size:46px; line-height:1; color:#0B3B8C}
.ms {font-family:"Material Symbols Rounded"; font-weight:normal; font-style:normal; line-height:1;
  letter-spacing:normal; text-transform:none; white-space:nowrap; font-feature-settings:"liga";
  -webkit-font-feature-settings:"liga"; -webkit-font-smoothing:antialiased; display:inline-block;
  vertical-align:middle}
.dk-xong .ico .ms, .em-cam-on .ico .ms {font-size:inherit}
.dk-xong h3 {color:#0B3B8C; margin:10px 0 6px}
.dk-xong p {color:#3B4A63; margin:0}
.dk-chan {text-align:center; color:#7A869A; font-size:.78rem; margin-top:18px}
[class*="st-key-dk_hp"] {position:absolute!important; left:-9999px!important; height:1px;
  overflow:hidden}
/* Ô nhập / ô chọn luôn sáng (máy bật chế độ tối không làm ô thành nền đen) */
.block-container label p, .block-container .stMarkdown p, .stCheckbox p {color:#24324A !important}
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"],
[data-baseweb="select"] > div, [data-testid="stDateInputField"] {background:#FFFFFF !important;
  border-color:#CBD6EA !important; color:#1D1D1F !important}
.block-container input, .block-container textarea {background:#FFFFFF !important;
  color:#1D1D1F !important; -webkit-text-fill-color:#1D1D1F !important; caret-color:#0B3B8C}
.block-container input::placeholder, .block-container textarea::placeholder {color:#8A94A6 !important;
  -webkit-text-fill-color:#8A94A6 !important}
[data-baseweb="select"] div, [data-baseweb="select"] span {color:#1D1D1F !important}
[data-baseweb="select"] svg, [data-baseweb="input"] svg {color:#5B6B85 !important; fill:#5B6B85 !important}
[data-baseweb="popover"] [role="listbox"], [data-baseweb="popover"] ul, [data-baseweb="menu"],
[data-baseweb="calendar"] {background:#FFFFFF !important; color:#1D1D1F !important}
[data-baseweb="popover"] [role="option"] {background:#FFFFFF !important; color:#1D1D1F !important}
[data-baseweb="popover"] [role="option"]:hover, [data-baseweb="popover"] [aria-selected="true"]
  {background:#E8F0FC !important; color:#0B3B8C !important}
[data-baseweb="calendar"] * {color:#1D1D1F}
.stCheckbox [data-baseweb="checkbox"] > span:first-child {background-color:#FFFFFF;
  border-color:#9AA8BF}
html, body {background:#F6F8FC !important}
[data-testid="stTextInputRootElement"], [data-testid="stTextAreaRootElement"],
[data-testid="stNumberInputContainer"], [data-testid="stDateInputField"] {
  background:#FFFFFF !important; border-color:#CBD6EA !important}
[data-testid="stRadioOption"] p, [data-testid="stCheckbox"] p {color:#24324A !important}
[data-testid="stRadioOption"]:not([data-selected="true"]) > div > div:not([data-testid]) {
  background:#FFFFFF !important; border-color:#9AA8BF !important}
[data-testid="stRadioOption"][data-selected="true"] > div > div:not([data-testid]) {
  background:#0B3B8C !important; border-color:#0B3B8C !important}
[data-testid="stCheckbox"] label:not(:has(input:checked)) > div:not([data-testid]) {
  background:#FFFFFF !important; border-color:#9AA8BF !important}
[data-testid="stCheckbox"] label:has(input:checked) > div:not([data-testid]) {
  background:#0B3B8C !important; border-color:#0B3B8C !important}
[data-testid="stSelectbox"] .react-aria-ComboBox > div {background:#FFFFFF !important;
  border-color:#CBD6EA !important}
[data-testid="stSelectbox"] .react-aria-ComboBox button {background:transparent !important;
  color:#5B6B85 !important}
[data-testid="stSelectbox"] .react-aria-ComboBox button svg {fill:#5B6B85 !important;
  color:#5B6B85 !important}
[data-testid="stSelectboxVirtualDropdown"] {background:#FFFFFF !important;
  border:1px solid #DCE5F3 !important; box-shadow:0 10px 28px rgba(15,40,90,.14) !important}
[data-testid="stSelectboxVirtualDropdown"] [role="option"] {color:#1D1D1F !important}
[data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover,
[data-testid="stSelectboxVirtualDropdown"] [role="option"][data-focused],
[data-testid="stSelectboxVirtualDropdown"] [role="option"][aria-selected="true"]
  {background:#E8F0FC !important; color:#0B3B8C !important}
</style>"""
# Bảng nhập (vẽ bằng canvas, không đổi màu bằng CSS được): đảo màu khi máy đang ở chế độ tối
_CSS_BANG_TOI = """<style>
[data-testid="stDataFrame"] {filter: invert(1) hue-rotate(180deg); border-radius:10px}
</style>"""


def may_toi() -> bool:
    """Máy người dùng đang ở chế độ tối."""
    try:
        return st.context.theme.type == "dark"
    except (AttributeError, RuntimeError):  # chạy ngoài phiên trình duyệt
        return False


def css_cong_khai() -> str:
    """CSS biểu mẫu công khai (sáng cố định cả khi máy bật chế độ tối)."""
    return _CSS + (_CSS_BANG_TOI if may_toi() else "")


def _logo_html() -> str:
    try:
        b64 = base64.b64encode(LOGO.read_bytes()).decode()
        return f'<span class="dk-logo"><img src="data:image/png;base64,{b64}" alt="Logo"></span>'
    except OSError:
        return ""


def _hero(sk: dict | None, tieu_de: str = "Phiếu đăng ký tham gia sự kiện",
          chip: str | None = None):
    if chip is None and sk:
        chip = f'{sk["ten"]} · năm học {sk["nam_hoc"]}'
    chip = f'<span class="dk-chip">{escape(chip)}</span>' if chip else ""
    st.html(f'<div class="dk-hero">{_logo_html()}<p class="dk-truong">TRƯỜNG TH, THCS &amp; '
            f'THPT TÂN PHÚ</p><p class="dk-tieu-de">{escape(tieu_de)}</p>{chip}</div>')


def _chan(muc_dich: str = "nhà trường tư vấn tuyển sinh"):
    st.html('<p class="dk-chan">© 2025 Trường TH, THCS &amp; THPT Tân Phú · Thông tin chỉ dùng '
            f'để {escape(muc_dich)}</p>')


def trang_phhs(ma: str):
    """Biểu mẫu phụ huynh (không đăng nhập). Chỉ ghi thêm liên hệ, không hiện dữ liệu nào."""
    st.html(css_cong_khai())
    S = st.session_state
    sk, loi = SK.doc_ma(ma, ui.cookie_secret())
    _hero(sk)
    if not sk:
        st.html(f'<div class="dk-xong"><div class="ico">{_ICO("lock")}</div><h3>Không mở được biểu mẫu</h3>'
                f'<p>{escape(loi.replace("**", ""))} Vui lòng liên hệ nhà trường để được hỗ trợ.'
                '</p></div>')
        _chan()
        return
    if S.get("dk_xong"):
        st.html(f'<div class="dk-xong"><div class="ico">{_ICO("celebration")}</div><h3>Cảm ơn quý phụ huynh!</h3>'
                '<p>Nhà trường đã nhận thông tin đăng ký và sẽ liên hệ tư vấn trong thời gian '
                'sớm nhất.</p></div>')
        if S.get("dk_luot", 0) < MAX_LUOT_PHIEN:
            _, g, _ = st.columns([1, 2, 1])
            if g.button("Đăng ký thêm cho học sinh khác", icon=":material/person_add:",
                        width="stretch"):
                S.pop("dk_xong", None)
                S["dk_v"] = S.get("dk_v", 0) + 1  # biểu mẫu trống cho em tiếp theo
                st.rerun()
        _chan()
        return
    st.html('<p class="dk-loi-moi">Kính chào quý phụ huynh! Vui lòng điền thông tin bên dưới '
            '(mục có dấu <b>*</b> là bắt buộc) — nhà trường sẽ liên hệ hướng dẫn tham gia sự '
            'kiện.</p>')
    # Không dùng st.form: Phường/Xã và Trường phải đổi ngay khi chọn Tỉnh / Phường/Xã (giống form
    # Thêm liên hệ trong app). Khóa ô kèm số lượt -> "Đăng ký thêm" mở biểu mẫu trống.
    v = S.setdefault("dk_v", 0)
    with st.container(key="dk_form"):
        ho_ten = st.text_input("Họ và tên học sinh *", max_chars=80, key=f"dk_ten_{v}",
                               placeholder="Vd Nguyễn Minh An")
        ten_ph = st.text_input("Họ và tên phụ huynh *", max_chars=80, key=f"dk_ph_{v}",
                               placeholder="Vd Nguyễn Văn Bình")
        sdt = st.text_input("Số điện thoại *", max_chars=15, key=f"dk_sdt_{v}",
                            placeholder="0901 234 567")
        khoi = st.selectbox("Khối lớp đang học *", SK.KHOI_TU_VAN, index=None, key=f"dk_khoi_{v}",
                            placeholder="Chọn khối", format_func=lambda k: f"Khối {k}")
        st.html('<p class="dk-nhom">Trường đang theo học</p>')
        tinhs = SK.ds_tinh()
        tinh = st.selectbox("Tỉnh/Thành phố *", tinhs, index=0, key=f"dk_tinh_{v}",
                            help="Theo địa giới mới sau sáp nhập (34 tỉnh, thành phố).")
        xa = st.selectbox("Phường/Xã", SK.ds_xa(tinh), index=None, key=f"dk_xa_{v}_{tinh}",
                          placeholder="Chọn phường/xã (không rõ thì để trống)",
                          help="Phường/Xã mới sau sáp nhập — chọn để danh sách trường ngắn lại.")
        ds_tr = SK.ds_truong(tinh, xa)
        truong = st.selectbox(
            "Tên trường *", [*ds_tr, SK.TRUONG_KHAC], index=None, key=f"dk_truong_{v}_{tinh}_{xa}",
            placeholder=(f"Chọn trường ({len(ds_tr)} trường" + (f" ở {xa})" if xa else
                                                             f" ở {SK._tinh_ngan(tinh)})")),
            help="Trường THCS, THPT, liên cấp trong danh mục của nhà trường. Không thấy trường: "
                 "chọn dòng cuối “Trường khác”.")
        truong_khac = ""
        if truong == SK.TRUONG_KHAC:
            truong_khac = st.text_input("Ghi tên trường *", max_chars=120, key=f"dk_tk_{v}",
                                        placeholder="Vd Trường THCS …")
        ten_fb = st.text_input("Tên Facebook", max_chars=80, key=f"dk_fb_{v}",
                               placeholder="Không bắt buộc")
        link_fb = st.text_input("Link Facebook", max_chars=300, key=f"dk_lk_{v}",
                                placeholder="Không bắt buộc — vd https://facebook.com/ten.cua.ban")
        tham_gia = st.radio("Xác nhận đăng ký tham gia sự kiện *", ["Có", "Không"], index=None,
                            horizontal=True, key=f"dk_tg_{v}")
        with st.container(key="dk_hp"):  # ô bẫy: người thật không thấy, máy gửi tự động điền
            bay = st.text_input("Website", key="dk_web", label_visibility="collapsed")
        dong_y = st.checkbox("Tôi đồng ý nhận liên hệ hướng dẫn tham gia sự kiện từ Trường Tân "
                             "Phú *", key=f"dk_dy_{v}")
        gui = st.button("Gửi đăng ký", icon=":material/send:", width="stretch", type="primary",
                        key="dk_gui")
    if gui:
        d = {"HoTenHS": ho_ten, "Khoi": khoi, "TenLienHe": ten_ph, "SDT": sdt, "DongY": dong_y,
             "TruongChon": truong, **SK.truong_da_chon(tinh, xa, truong, truong_khac),
             "TenFB": ten_fb,
             "LinkFB": link_fb, "ThamGia": tham_gia}
        loi = SK.kiem_tra(d)
        if loi:
            st.error("\n".join(f"- {x}" for x in loi), icon=":material/error:")
        elif bay or S.get("dk_luot", 0) >= MAX_LUOT_PHIEN:
            S["dk_xong"] = True  # máy gửi tự động / gửi quá nhiều: không ghi, không báo lỗi
            st.rerun()
        elif not _gioi_han().cho_phep(sk["ten"]):
            st.warning("Hệ thống đang nhận nhiều đăng ký, quý phụ huynh vui lòng gửi lại sau ít "
                       "phút.", icon=":material/hourglass_top:")
        else:
            try:
                with st.spinner("Đang gửi…"):
                    kho = ui._UserStorage(ui._base_storage(), SK.NGUOI_GHI)
                    SK.ghi_dang_ky(kho, ui.records(TUYEN_SINH), SK.ban_ghi(d, sk))
            except Exception:  # noqa: BLE001 — không hiện chi tiết lỗi cho phụ huynh
                st.error("Chưa gửi được, quý phụ huynh vui lòng thử lại sau ít phút.",
                         icon=":material/cloud_off:")
            else:
                S["dk_luot"] = S.get("dk_luot", 0) + 1
                S["dk_xong"] = True
                st.rerun()
    _chan()
