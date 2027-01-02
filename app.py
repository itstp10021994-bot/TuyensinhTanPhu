"""Ứng dụng quản lý tuyển sinh — Trường TH, THCS & THPT Tân Phú.

Chạy:  streamlit run app.py
"""
import hmac
from pathlib import Path

import streamlit as st

from tuyensinh import config, ui
import logging as _logging

log = _logging.getLogger(__name__)

ROOT = Path(__file__).parent
st.set_page_config(page_title="Tuyển sinh · Tân Phú", page_icon=str(ROOT / "static/icon.svg"),
                   layout="wide", initial_sidebar_state="auto")  # máy tính: mở; điện thoại: thu gọn
ui.inject_css()
# Biểu mẫu đăng ký Sự kiện tuyển sinh cho phụ huynh (?dk=<mã>): không cần đăng nhập, chỉ ghi
# thêm liên hệ vào Data_TuyenSinh — dừng trước mọi màn hình đăng nhập / trang nội bộ
if "dk" in st.query_params:
    from tuyensinh import ui_su_kien

    ui_su_kien.trang_phhs(st.query_params["dk"])
    st.stop()
if "em" in st.query_params:  # phụ huynh cập nhật email (không cần đăng nhập)
    from tuyensinh import ui_cap_nhat_email

    ui_cap_nhat_email.trang_phhs(st.query_params["em"])
    st.stop()
ui.toi_mac_dinh(["data-tuyen-sinh", "su-kien", "email-phu-huynh", "ho-so-nhap-hoc", "giay-to",
                 "xu-huong", "noi-tru", "bao-cao", "cai-dat"])  # giao diện tối mặc định
ui.lam_nong()  # dựng sẵn danh mục ở nền (lần mở hồ sơ đầu không phải chờ)
_logo = ROOT / "static/logo_truong.png"
_logo = str(_logo if _logo.exists() else ROOT / "static/logo.svg")
st.logo(_logo, icon_image=_logo, size="large")  # menu ngang hiện icon_image


def _has_auth() -> bool:
    try:
        return "auth" in st.secrets
    except Exception:
        return False


if _has_auth() and not st.user.is_logged_in:
    # Màn hình đăng nhập (khi bật [auth] trong Secrets) — tài khoản Microsoft 365 của trường
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid, st.container(border=True):
        st.image(_logo, width=260)
        st.markdown("### Đăng nhập")
        st.caption("Dùng tài khoản Microsoft 365 của trường để tiếp tục. Tên tài khoản được ghi "
                   "vào hồ sơ là người nhập / người nhận hồ sơ.")
        st.button("Đăng nhập với Microsoft 365", icon=":material/login:", type="primary",
                  width="stretch", on_click=st.login,
                  args=("microsoft",) if "microsoft" in st.secrets["auth"] else ())
    st.stop()

# Chỉ cho tài khoản thuộc tên miền của trường (AUTH_DOMAIN = "igcschool.edu.vn"), nếu có đặt
_domain = str(config.get("AUTH_DOMAIN", "") or "").strip().lower().lstrip("@")
if _has_auth() and _domain:
    _email = str(st.user.get("email") or st.user.get("preferred_username") or "").lower()
    if not _email.endswith("@" + _domain):
        st.error(f"Tài khoản **{_email or 'này'}** không thuộc tên miền **{_domain}** của trường.",
                 icon=":material/block:")
        st.button("Đăng xuất", icon=":material/logout:", on_click=st.logout)
        st.stop()

P = {
    "home": st.Page("views/trang_chu.py", title="Tổng quan", icon=":material/space_dashboard:",
                    default=True),
    "ts": st.Page("views/data_tuyen_sinh.py", title="Data tuyển sinh",
                  icon=":material/person_search:", url_path="data-tuyen-sinh"),
    "sk": st.Page("views/su_kien.py", title="Sự kiện tuyển sinh", icon=":material/qr_code_2:",
                  url_path="su-kien"),
    "em": st.Page("views/email_phhs.py", title="Email phụ huynh", icon=":material/mail:",
                  url_path="email-phu-huynh"),
    "nh": st.Page("views/ho_so_nhap_hoc.py", title="Hồ sơ nhập học",
                  icon=":material/assignment_ind:", url_path="ho-so-nhap-hoc"),
    "gt": st.Page("views/giay_to.py", title="Giấy tờ cần thu", icon=":material/checklist:",
                  url_path="giay-to"),
    "xh": st.Page("views/xu_huong.py", title="Xu hướng", icon=":material/trending_up:",
                  url_path="xu-huong"),
    "nt": st.Page("views/noi_tru.py", title="Nội trú", icon=":material/bed:",
                  url_path="noi-tru"),
    "bc": st.Page("views/bao_cao.py", title="Báo cáo", icon=":material/monitoring:",
                  url_path="bao-cao"),
    "cd": st.Page("views/cai_dat.py", title="Cài đặt & đồng bộ", icon=":material/settings:",
                  url_path="cai-dat"),
}


def _dung_lai():
    """Dừng ở màn hình đăng nhập nhưng vẫn khai báo các trang (ẩn) để giữ trang đang mở trên
    đường dẫn — đăng nhập xong (hoặc F5) quay về đúng trang đó, không về Tổng quan."""
    st.html(ui.ban_quyen().replace('class="tp-ban-quyen"', 'class="tp-ban-quyen giua"'))
    from urllib.parse import urlparse

    try:  # nhớ trang + tham số đang mở (vd ?id=…) để mở lại sau khi tự đăng nhập bằng mã ghi nhớ
        trang = urlparse(st.context.url or "").path.rstrip("/").rsplit("/", 1)[-1]
        S.setdefault("_trang_dich", (trang, st.query_params.to_dict()))
    except Exception:
        log.debug("Không nhớ được trang đích", exc_info=True)
        pass
    st.navigation(list(P.values()), position="hidden")
    st.stop()


# ------------------------------------------------------------------ tài khoản của app
# Khi chưa bật Microsoft 365 ([auth]) mà list DanhMuc_TaiKhoan có tài khoản: bắt đăng nhập.
# "Ghi nhớ đăng nhập": mã đã ký (30 ngày) lưu trong bộ nhớ trình duyệt (localStorage)
# -> F5 / mở lại trên máy đó không phải nhập.
S = st.session_state
if "nam_hoc" in S:  # giữ năm học đang chọn qua các lần chạy không vẽ ô chọn (màn hình đăng nhập)
    S["nam_hoc"] = S["nam_hoc"]
if not _has_auth() and not S.get("tk"):
    from tuyensinh import tai_khoan
    from tuyensinh.schema import TAI_KHOAN

    try:
        _items = ui.records(TAI_KHOAN, optional=True)
        _loi_tk = ui.list_error(TAI_KHOAN)
    except Exception as _e:
        _items, _loi_tk = [], str(_e) or "lỗi kết nối"
    _tks = tai_khoan.dang_hoat_dong(_items)
    # Không đọc được list tài khoản (lỗi mạng / flow): KHÔNG mở cửa — vẫn bắt đăng nhập.
    # Chỉ khi list chưa được tạo (lần cài đặt đầu tiên) mới chạy chế độ không tài khoản.
    _loi_doc_tk = bool(_loi_tk) and "does not exist" not in _loi_tk
    if _tks:
        # Mã ghi nhớ do trình duyệt gửi về (lần chạy đầu là None). Không chờ: vẫn hiện ô đăng
        # nhập, mã tới sau sẽ tự đăng nhập — trình duyệt chặn bộ nhớ cũng không bị kẹt.
        _ma = ui.ghi_nho("ghi_nho_doc", "" if S.pop("_xoa_ghi_nho", False) else None)
        if _ma and not S.get("_da_dang_xuat"):
            S["tk"] = tai_khoan.tu_ma_ghi_nho(_items, _ma, ui.cookie_secret())
    if (_tks or _loi_doc_tk) and not S.get("tk"):
        _, mid, _ = st.columns([1, 1.1, 1])
        with mid, st.container(border=True):
            st.image(_logo, width=260)
            st.markdown("### Đăng nhập")
            if _loi_doc_tk:
                st.warning("Chưa đọc được danh sách tài khoản từ SharePoint (lỗi kết nối). Bấm "
                           "**Thử lại** sau ít phút, hoặc đăng nhập bằng mật khẩu quản trị.",
                           icon=":material/cloud_off:")
                st.button("Thử lại", icon=":material/refresh:", on_click=ui.refresh)
            with st.form("dang_nhap", border=False):
                _u = st.text_input("Tên đăng nhập", autocomplete="username")
                _p = st.text_input("Mật khẩu", type="password", autocomplete="current-password")
                _nho = st.checkbox("Ghi nhớ đăng nhập trên máy này (30 ngày)", value=True)
                _ok = st.form_submit_button("Đăng nhập", type="primary", icon=":material/login:",
                                            width="stretch")
            _khoa = tai_khoan.con_khoa(_u) if _ok else 0
            if _khoa:
                st.error(f"Sai mật khẩu quá {tai_khoan.SAI_TOI_DA} lần — tài khoản tạm khóa, thử "
                         f"lại sau {(_khoa + 59) // 60} phút.", icon=":material/lock_clock:")
            elif _ok:
                _tk = tai_khoan.dang_nhap(_tks, _u, _p)
                if _tk:
                    tai_khoan.xoa_sai(_u)
                    S["tk"] = _tk
                    ui.ghi_nhat_ky("Đăng nhập", _tk.get("TenDangNhap", ""))
                    S["_vua_dang_nhap"] = True
                    S.pop("_da_dang_xuat", None)
                    _t = next(t for t in _items if str(t.get("id")) == _tk["id"])
                    # không tích ghi nhớ -> xóa mã cũ (nếu có) trên máy này
                    S["_ghi_nho"] = tai_khoan.tao_ma_ghi_nho(_t, ui.cookie_secret()) if _nho else ""
                    st.rerun()
                tai_khoan.ghi_sai(_u)
                ui.ghi_nhat_ky("Đăng nhập sai", f"tên đăng nhập: {str(_u)[:60]}")
                st.error("Sai tên đăng nhập hoặc mật khẩu.", icon=":material/error:")
            st.caption("Chưa có tài khoản hoặc quên mật khẩu: liên hệ người quản trị app.")
            # Lối vào dự phòng khi chưa có / quên tài khoản Quản trị: mật khẩu ADMIN_PASSWORD
            _co_qt = any(t.get("VaiTro") == "Quản trị" for t in _tks)
            with st.expander("Đăng nhập bằng mật khẩu quản trị (ADMIN_PASSWORD)",
                             expanded=not _co_qt):
                if not _co_qt:
                    st.warning("Chưa có tài khoản vai trò **Quản trị**. Đăng nhập bằng mật khẩu "
                               "quản trị để vào Cài đặt → Tài khoản & phân quyền và tạo.",
                               icon=":material/warning:")
                _pw = config.get("ADMIN_PASSWORD")
                if not _pw:
                    st.caption("Chưa đặt **ADMIN_PASSWORD** trong Secrets của app "
                               "(Streamlit Cloud → Manage app → Settings → Secrets).")
                else:
                    with st.form("dang_nhap_qt", border=False):
                        _mk = st.text_input("Mật khẩu quản trị", type="password")
                        _ok2 = st.form_submit_button("Vào bằng quyền quản trị",
                                                     icon=":material/admin_panel_settings:")
                    _khoa2 = tai_khoan.con_khoa("__admin__") if _ok2 else 0
                    if _khoa2:
                        st.error(f"Sai mật khẩu quản trị quá {tai_khoan.SAI_TOI_DA} lần — thử lại "
                                 f"sau {(_khoa2 + 59) // 60} phút.", icon=":material/lock_clock:")
                    elif _ok2:
                        if hmac.compare_digest(_mk.encode(), str(_pw).encode()):
                            tai_khoan.xoa_sai("__admin__")
                            S["tk"] = tai_khoan.phien_quan_tri()
                            ui.ghi_nhat_ky("Đăng nhập bằng mật khẩu quản trị")
                            S.pop("_da_dang_xuat", None)
                            st.rerun()
                        tai_khoan.ghi_sai("__admin__")
                        st.error("Sai mật khẩu quản trị.", icon=":material/error:")
        _dung_lai()
if S.get("tk") and not _has_auth():
    # tài khoản bị tắt / xóa hoặc đổi quyền khi đang đăng nhập: áp dụng ngay (list tài khoản lấy
    # từ bộ nhớ đệm, không tốn thêm lần gọi SharePoint)
    from tuyensinh import tai_khoan as _tkm
    from tuyensinh.schema import TAI_KHOAN as _TKL

    _ds_tk = ui.records(_TKL, optional=True)
    if not ui.list_error(_TKL):
        _moi = _tkm.kiem_lai_phien(_ds_tk, S["tk"])
        if _moi is None:
            S.pop("tk", None)
            S["_xoa_ghi_nho"] = True
            st.warning("Tài khoản của bạn đã bị tắt hoặc xóa — vui lòng liên hệ Quản trị.",
                       icon=":material/lock:")
            st.stop()
        if _moi != S["tk"]:
            S["tk"] = _moi
if "_ghi_nho" in S:  # lưu mã ghi nhớ sau khi đăng nhập; giữ đến khi trình duyệt xác nhận
    if ui.ghi_nho("ghi_nho_ghi", S["_ghi_nho"]) == S["_ghi_nho"]:
        S.pop("_ghi_nho")


def _dang_xuat():
    S.pop("tk", None)
    S["_da_dang_xuat"] = True  # mã ghi nhớ cũ của phiên này không tự đăng nhập lại
    S["_xoa_ghi_nho"] = True  # xóa mã ghi nhớ trên máy này


# Menu theo hành trình của một học sinh: Tổng quan · Tuyển sinh (tìm & tư vấn) · Học sinh (sau
# nhập học) · Phân tích · Hệ thống. Phân quyền theo tên trang — nhóm chỉ là cách xếp.
_pages = [P["home"], P["ts"], P["sk"], P["nh"], P["em"], P["nt"], P["bc"], P["xh"], P["gt"],
          P["cd"]]
if S.get("tk"):
    _pages = [p for p in _pages if p.title in S["tk"]["Quyen"]] or [P["home"]]
_FILE = {"home": "trang_chu", "ts": "data_tuyen_sinh", "sk": "su_kien", "nh": "ho_so_nhap_hoc",
         "em": "email_phhs",
         "gt": "giay_to", "xh": "xu_huong",
         "nt": "noi_tru", "bc": "bao_cao", "cd": "cai_dat"}
# liên kết giữa các trang chỉ hiện khi tài khoản được vào trang đích (ui.page_link)
S["_trang_duoc_vao"] = {f"views/{_FILE[k]}.py" for k in P if P[k] in _pages}
# Menu ngang trên cùng (2.33.0, trước là thanh bên trái), nhóm theo hành trình — mỗi nhóm là một
# danh sách thả xuống; nhóm không có trang được phép thì ẩn. Điện thoại: Streamlit tự gom vào ☰.
_NHOM = [("", ["home"]), ("Tuyển sinh", ["ts", "sk"]), ("Học sinh", ["nh", "em", "nt"]),
         ("Phân tích", ["bc", "xh"]), ("Hệ thống", ["gt", "cd"])]
_nav = {}
for _ten, _ks in _NHOM:
    _ds = [P[k] for k in _ks if P[k] in _pages]
    if _ds:
        _nav[_ten] = _ds
pg = st.navigation(_nav, position="top")
# tải trước (nền) dữ liệu của các trang được vào -> chuyển trang không phải chờ SharePoint
from tuyensinh.schema import (GIAY_TO as _GT, NHAP_HOC as _NH, NOI_TRU_DANH_GIA as _NTD,
                              NOI_TRU_PHONG as _NTP, TUYEN_SINH as _TS)
_can = {_TS, _NH, _GT} if any(P[k] in _pages for k in ("ts", "sk", "nh", "bc", "home", "gt")) \
    else set()
if P["nt"] in _pages:
    _can |= {_NH, _NTP, _NTD}
ui.tai_truoc(*sorted(_can, key=lambda x: x.name))
ui.chan_thanh_ben()
# Vừa đăng nhập: mở trang chính của vai trò (vd Kế toán -> Hồ sơ nhập học, GV quản nhiệm -> Nội trú)
_TRANG_VAI_TRO = {"Tuyển sinh": "ts", "Kế toán": "nh", "Giáo vụ": "nh", "GV quản nhiệm": "nt",
                  "Tổ trưởng quản nhiệm": "nt", "Chỉ xem báo cáo": "bc"}
# (chờ trình duyệt lưu xong mã ghi nhớ: lần chạy do lưu mã luôn quay về trang đầu)
if "_ghi_nho" not in S and S.pop("_vua_dang_nhap", False) and pg is P["home"] \
        and not (S.get("_trang_dich") or ("",))[0]:  # không mở link trang cụ thể
    _k = _TRANG_VAI_TRO.get((S.get("tk") or {}).get("VaiTro"))
    if _k and P[_k] in _pages:
        st.switch_page(P[_k])
_dich = S.pop("_trang_dich", None) if S.get("tk") else None
if _dich and _dich[0] and getattr(pg, "url_path", "") != _dich[0]:
    _p = next((x for x in _pages if getattr(x, "url_path", "") == _dich[0]), None)
    if _p is not None:  # vừa đăng nhập: quay lại đúng trang đã mở trước đó
        st.switch_page(_p, query_params=_dich[1] or None)
elif _dich and _dich[1] and not st.query_params:  # đúng trang nhưng mất ?id=… khi tự đăng nhập
    st.query_params.from_dict(_dich[1])

# Thanh công cụ chung: năm học + người thao tác (thay cho thanh bên)
years = config.school_years()
default = config.default_year()
if st.session_state.get("nam_hoc") not in years:
    st.session_state["nam_hoc"] = default if default in years else years[0]
with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center",
                  key="tp_toolbar", gap="small"):
    src = "SharePoint" if config.backend() != "local" else "Máy cục bộ (thử nghiệm)"
    st.caption(f":material/cloud_done: {src}")
    st.selectbox("Năm học", years, key="nam_hoc", label_visibility="collapsed", width=150,
                 help="Mọi trang đều hiển thị dữ liệu của năm học này.")
    if _has_auth():
        with st.popover(ui.current_user() or "Tài khoản", icon=":material/account_circle:"):
            st.button("Đăng xuất", icon=":material/logout:", on_click=st.logout,
                      type="tertiary")
    elif st.session_state.get("tk"):
        _tk = st.session_state["tk"]
        with st.popover(_tk["HoTen"], icon=":material/account_circle:"):
            st.caption(f"{_tk['TenDangNhap']} · {_tk['VaiTro']}")
            if not _tk.get("id"):  # vào bằng ADMIN_PASSWORD
                st.caption("Phiên quản trị tạm — hãy tạo tài khoản Quản trị trong Cài đặt.")
            else:
                with st.form("doi_mk", border=False):
                    _cu = st.text_input("Mật khẩu hiện tại", type="password")
                    _moi = st.text_input("Mật khẩu mới", type="password")
                    if st.form_submit_button("Đổi mật khẩu", icon=":material/key:"):
                        from tuyensinh import tai_khoan
                        from tuyensinh.schema import TAI_KHOAN

                        ui.mutate(tai_khoan.doi_mat_khau, ui.storage(), _tk["id"], _cu, _moi,
                                  ui.records(TAI_KHOAN, optional=True), success="Đã đổi mật khẩu")
            st.button("Đăng xuất", icon=":material/logout:", type="tertiary", on_click=_dang_xuat)
    else:
        who = st.session_state.get("nguoi_dung") or "Người thao tác"
        with st.popover(who, icon=":material/account_circle:"):
            st.text_input("Người thao tác", key="nguoi_dung", placeholder="Họ tên của bạn",
                          help="Ghi vào các cột Người nhận hồ sơ / Người xác nhận.")
    _toi = st.context.theme.type == "dark"
    if st.button("", icon=":material/light_mode:" if _toi else ":material/dark_mode:",
                 key="tp_theme", type="tertiary",
                 help="Chuyển sang giao diện sáng" if _toi else "Chuyển sang giao diện tối"):
        ui.doi_giao_dien("Light" if _toi else "Dark",
                         [getattr(P[k], "url_path", "") for k in P])
    st.button("", icon=":material/refresh:", key="tp_refresh", on_click=ui.refresh,
              help="Tải lại dữ liệu mới nhất từ SharePoint", type="tertiary")

try:
    if pg.url_path not in ("cai-dat", "xu-huong"):  # tải song song 2 list (Cài đặt tự tải; Xu
        # hướng không dùng SharePoint)
        from tuyensinh.schema import GIAY_TO, NHAP_HOC, TUYEN_SINH

        ui.preload(TUYEN_SINH, NHAP_HOC, GIAY_TO, optional=(GIAY_TO,))
    ui.apply_giay_to()
    try:  # dự phòng cho lịch sao lưu GitHub: Quản trị mở app khi đã quá hạn -> tự sao lưu ở nền
        from tuyensinh import ui_quan_tri

        ui_quan_tri.tu_sao_luu()
    except Exception:
        log.warning("Không kiểm tra được lịch sao lưu", exc_info=True)
    pg.run()
except Exception as e:  # lỗi kết nối SharePoint, cấu hình...
    if type(e).__name__ in ("StopException", "RerunException", "RerunData"):
        raise
    ui.error_state(e)
