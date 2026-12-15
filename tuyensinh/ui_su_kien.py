"""Giao diện Sự kiện tuyển sinh: hộp tạo biểu mẫu (nhân sự tuyển sinh) và trang biểu mẫu cho
phụ huynh (mở bằng đường dẫn / mã QR, không cần đăng nhập)."""
from __future__ import annotations

import io
from datetime import date, timedelta
from html import escape
from urllib.parse import urlencode, urlparse

import streamlit as st

from . import config, su_kien as SK, ui
from .schema import CHE_DO, GIOI_TINH, KHOI, NGUON_SU_KIEN, TUYEN_SINH

MAX_LUOT_PHIEN = 10  # mỗi trình duyệt gửi tối đa 10 lượt / phiên


@st.cache_resource
def _gioi_han() -> SK.GioiHan:
    return SK.GioiHan()


def duong_dan(ma: str) -> str:
    """Đường dẫn biểu mẫu trên chính địa chỉ app đang chạy."""
    try:
        u = urlparse(st.context.url or "")
        goc = f"{u.scheme}://{u.netloc}/" if u.netloc else "/"
    except Exception:  # noqa: BLE001
        goc = "/"
    return f"{goc}?{urlencode({SK.THAM_SO: ma})}"


def qr_png(url: str) -> bytes:
    import segno

    b = io.BytesIO()
    segno.make(url, error="m").save(b, kind="png", scale=10, border=3)
    return b.getvalue()


# ------------------------------------------------------------------ nhân sự tuyển sinh
def tao_bieu_mau(key: str = "sk"):
    """Nhập tên sự kiện → đường dẫn + mã QR biểu mẫu cho phụ huynh; thống kê các sự kiện."""
    nams = config.school_years()
    nam_ui = ui.nam_hoc()
    c1, c2 = st.columns([2, 1])
    ten = c1.text_input("Tên sự kiện", key=f"{key}_ten", max_chars=SK.MAX_TEN,
                        placeholder="Vd Ngày hội tư vấn tuyển sinh 14/12/2026")
    nam = c2.selectbox("Năm học tuyển sinh", nams,
                       index=nams.index(nam_ui) if nam_ui in nams else len(nams) - 1,
                       key=f"{key}_nam", help="Liên hệ phụ huynh đăng ký được ghi vào năm học này")
    han = st.date_input("Nhận đăng ký đến hết ngày", date.today() + timedelta(days=30),
                        min_value=date.today(), format="DD/MM/YYYY", key=f"{key}_han")
    if not ten.strip():
        st.caption("Nhập tên sự kiện để tạo biểu mẫu. Phụ huynh đăng ký sẽ vào Data tuyển sinh với "
                   f"Nguồn = **{NGUON_SU_KIEN}**, Chi tiết sự kiện = tên sự kiện.")
    else:
        try:
            ma = SK.tao_ma(ten, nam, han, ui.cookie_secret())
        except ValueError as e:
            st.error(str(e))
            return
        url = duong_dan(ma)
        q, thong_tin = st.columns([1, 2], vertical_alignment="center")
        png = qr_png(url)
        q.image(png, width=190)
        with thong_tin:
            st.markdown(f"**{escape(' '.join(ten.split()))}** · năm học {nam} · nhận đến "
                        f"{han:%d/%m/%Y}")
            st.code(url, language=None, wrap_lines=True)
            b = st.container(horizontal=True, gap="small")
            b.link_button("Mở thử biểu mẫu", url, icon=":material/open_in_new:")
            b.download_button("Tải mã QR", png, file_name="QR_DangKy_SuKien.png",
                              mime="image/png", icon=":material/qr_code_2:", on_click="ignore")
        st.caption("In mã QR hoặc gửi đường dẫn cho phụ huynh. Cùng tên sự kiện thì đường dẫn "
                   "luôn giống nhau, không cần lưu lại.")
    ts = ui.df(TUYEN_SINH)
    sk = ts[ts["Nguon"] == NGUON_SU_KIEN]
    if len(sk):
        st.markdown("**Các sự kiện đã có đăng ký**")
        tk = (sk.assign(SuKien=sk["SuKien"].replace("", "(không ghi tên)"))
              .groupby(["SuKien", "NamHoc"], as_index=False)
              .agg(**{"Số đăng ký": ("id", "count"),
                      "Chưa tư vấn": ("TinhTrang", lambda s: int((s.str.strip() == "").sum())),
                      "Nhập học": ("TrangThai", lambda s: int((s == "Nhập học").sum()))})
              .rename(columns={"SuKien": "Chi tiết sự kiện", "NamHoc": "Năm học"})
              .sort_values("Số đăng ký", ascending=False))
        st.dataframe(tk, hide_index=True, width="stretch",
                     height=min(38 + 35 * len(tk), 300))


# ------------------------------------------------------------------ trang phụ huynh
_CSS = """<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], header {display:none!important}
.block-container {max-width: 680px !important; padding-top: 1.5rem !important}
[class*="st-key-dk_hp"] {position:absolute!important; left:-9999px!important; height:1px; overflow:hidden}
</style>"""


def trang_phhs(ma: str):
    """Biểu mẫu phụ huynh (không đăng nhập). Chỉ ghi thêm liên hệ, không hiện dữ liệu nào."""
    st.html(_CSS)
    S = st.session_state
    st.markdown("#### Trường TH, THCS & THPT Tân Phú")
    sk, loi = SK.doc_ma(ma, ui.cookie_secret())
    if not sk:
        st.error(loi + " Vui lòng liên hệ nhà trường để được hỗ trợ.", icon=":material/block:")
        st.html(ui.ban_quyen())
        return
    st.markdown(f"## Đăng ký tư vấn tuyển sinh\n**{escape(sk['ten'])}** · năm học "
                f"{escape(sk['nam_hoc'])}")
    if S.get("dk_xong"):
        st.success("Cảm ơn quý phụ huynh! Nhà trường đã nhận thông tin và sẽ liên hệ tư vấn sớm.",
                   icon=":material/check_circle:")
        if S.get("dk_luot", 0) < MAX_LUOT_PHIEN and st.button(
                "Đăng ký thêm cho học sinh khác", icon=":material/person_add:"):
            S.pop("dk_xong", None)
            st.rerun()
        st.html(ui.ban_quyen())
        return
    st.caption("Các mục có dấu * là bắt buộc. Thông tin chỉ dùng để nhà trường tư vấn tuyển sinh.")
    with st.form("dk_form", border=True):
        st.markdown("**Học sinh**")
        ho_ten = st.text_input("Họ và tên học sinh *", max_chars=80)
        c1, c2 = st.columns(2)
        ngay_sinh = c1.date_input("Ngày sinh", value=None, format="DD/MM/YYYY",
                                  min_value=date(1990, 1, 1), max_value=date.today())
        gioi_tinh = c2.selectbox("Giới tính", GIOI_TINH, index=None, placeholder="Chọn")
        c1, c2 = st.columns(2)
        khoi = c1.selectbox("Đăng ký vào lớp (khối) *", KHOI, index=None, placeholder="Chọn",
                            format_func=lambda k: f"Lớp {k}")
        phan_he = c2.selectbox("Chương trình", ["IEP", "ESL", "Chưa rõ"], index=None,
                               placeholder="Chọn")
        c1, c2 = st.columns(2)
        che_do = c1.selectbox("Chế độ mong muốn", CHE_DO, index=None, placeholder="Chọn")
        truong = c2.text_input("Trường đang học", max_chars=120)
        st.markdown("**Phụ huynh**")
        c1, c2 = st.columns(2)
        ten_ph = c1.text_input("Họ tên phụ huynh *", max_chars=80)
        sdt = c2.text_input("Số điện thoại *", max_chars=15, placeholder="0901234567")
        cau_hoi = st.text_area("Quý phụ huynh cần tư vấn thêm điều gì?", max_chars=1000)
        with st.container(key="dk_hp"):  # ô bẫy: người thật không thấy, máy gửi tự động điền
            bay = st.text_input("Website", key="dk_web", label_visibility="collapsed")
        dong_y = st.checkbox("Tôi đồng ý để nhà trường liên hệ tư vấn *")
        gui = st.form_submit_button("Gửi đăng ký", type="primary", icon=":material/send:",
                                    width="stretch")
    if gui:
        d = {"HoTenHS": ho_ten, "NgaySinh": ngay_sinh.isoformat() if ngay_sinh else None,
             "GioiTinh": gioi_tinh, "Khoi": khoi, "PhanHe": phan_he, "CheDo": che_do,
             "TruongCu": truong, "TenLienHe": ten_ph, "SDT": sdt, "CauHoi": cau_hoi,
             "DongY": dong_y}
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
    st.html(ui.ban_quyen())

