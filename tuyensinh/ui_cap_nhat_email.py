"""Giao diện cập nhật email phụ huynh: biểu mẫu cho phụ huynh (?em=<mã>, không đăng nhập) và hộp
quản lý cho nhân viên (đường dẫn + QR, số liệu, danh sách chưa cập nhật)."""
from __future__ import annotations

from datetime import date, timedelta
from html import escape
from urllib.parse import urlencode

import pandas as pd
import streamlit as st

from . import cap_nhat_email as CE, ui, ui_su_kien as USK
from .schema import CAP_NHAT_EMAIL, NHAP_HOC

NGUOI_GHI = "PHHS (biểu mẫu email)"
MAX_LUOT_PHIEN = 10


@st.cache_resource
def _gioi_han():
    from .su_kien import GioiHan
    return GioiHan(n=60, giay=60)


def duong_dan(ma: str) -> str:
    goc = USK.duong_dan("x").split("?", 1)[0]
    return f"{goc}?{urlencode({CE.THAM_SO: ma})}"


# ------------------------------------------------------------------ phụ huynh
def trang_phhs(ma: str):
    st.html(USK._CSS)
    S = st.session_state
    dot, loi = CE.doc_ma(ma, ui.cookie_secret())
    USK._hero(None, "Cập nhật email phụ huynh",
              f"📧 Năm học {dot['nam_hoc']}" if dot else None)
    muc_dich = "nhà trường gửi thông tin học tập, thông báo cho phụ huynh"
    if not dot:
        st.html(f'<div class="dk-xong"><div class="ico">🔒</div><h3>Không mở được biểu mẫu</h3>'
                f'<p>{escape(loi)} Vui lòng liên hệ giáo viên chủ nhiệm để được hỗ trợ.</p></div>')
        USK._chan(muc_dich)
        return
    if S.get("em_xong"):
        st.html('<div class="dk-xong"><div class="ico">✅</div><h3>Cảm ơn quý phụ huynh!</h3>'
                '<p>Nhà trường đã nhận email. Thông báo của trường sẽ được gửi tới địa chỉ này.'
                '</p></div>')
        if S.get("em_luot", 0) < MAX_LUOT_PHIEN:
            _, g, _ = st.columns([1, 2, 1])
            if g.button("Cập nhật cho học sinh khác", icon=":material/person_add:",
                        width="stretch"):
                S.pop("em_xong", None)
                st.rerun()
        USK._chan(muc_dich)
        return
    nh = ui.records(NHAP_HOC)
    lops = CE.ds_lop(nh, dot["nam_hoc"])
    st.html('<p class="dk-loi-moi">Kính chào quý phụ huynh! Vui lòng nhập <b>họ tên học sinh, '
            'lớp và email</b> để nhà trường gửi thông báo, kết quả học tập.</p>')
    with st.form("em_form", border=False):
        ho_ten = st.text_input("Họ và tên học sinh *", max_chars=80,
                               placeholder="Ghi đầy đủ, có dấu — vd Nguyễn Minh An")
        lop = st.selectbox("Lớp *", lops, index=None, placeholder="Chọn lớp")
        email = st.text_input("Email phụ huynh *", max_chars=120,
                              placeholder="vd tenphuhuynh@gmail.com")
        with st.container(key="dk_hp"):  # ô bẫy chống máy gửi tự động
            bay = st.text_input("Website", key="em_web", label_visibility="collapsed")
        gui = st.form_submit_button("Gửi cập nhật", icon=":material/send:", width="stretch")
    if gui:
        loi = CE.kiem_tra(ho_ten, lop, email, lops)
        if loi:
            st.error("\n".join(f"- {x}" for x in loi), icon=":material/error:")
        elif bay or S.get("em_luot", 0) >= MAX_LUOT_PHIEN:
            S["em_xong"] = True
            st.rerun()
        elif not _gioi_han().cho_phep(dot["nam_hoc"]):
            st.warning("Hệ thống đang nhận nhiều lượt, quý phụ huynh vui lòng gửi lại sau ít phút.",
                       icon=":material/hourglass_top:")
        else:
            try:
                with st.spinner("Đang gửi…"):
                    kho = ui._UserStorage(ui._base_storage(), NGUOI_GHI)
                    CE.ghi(kho, nh, dot["nam_hoc"], ho_ten, lop, email)
            except Exception:  # noqa: BLE001 — không hiện chi tiết lỗi cho phụ huynh
                st.error("Chưa gửi được, quý phụ huynh vui lòng thử lại sau ít phút.",
                         icon=":material/cloud_off:")
            else:  # khớp hay không đều cảm ơn như nhau (không lộ danh sách học sinh)
                S["em_luot"] = S.get("em_luot", 0) + 1
                S["em_xong"] = True
                st.rerun()
    USK._chan(muc_dich)


# ------------------------------------------------------------------ nhân viên
def quan_ly(key: str = "em"):
    nam_hoc = ui.nam_hoc()
    nh = ui.records(NHAP_HOC)
    log = ui.records(CAP_NHAT_EMAIL, optional=True)
    dang = CE.dang_hoc(nh, nam_hoc)
    co_email = sum(1 for r in dang if str(r.get("EmailSLL") or "").strip())
    log_nam = [r for r in log if str(r.get("NamHoc") or "") == nam_hoc]
    loi_khop = [r for r in log_nam if r.get("KetQua") != CE.DA_CAP_NHAT]
    k = ui.kpi_row(4, key=f"{key}_kpis")
    ui.kpi(k[0], "Học sinh đang học", len(dang))
    ui.kpi(k[1], "Đã có email", co_email, f"{co_email / len(dang):.0%}" if dang else None)
    ui.kpi(k[2], "Chưa có email", len(dang) - co_email)
    ui.kpi(k[3], "Lượt gửi chưa khớp", len(loi_khop), "cần kiểm tra" if loi_khop else None)

    st.markdown("##### Đường dẫn biểu mẫu")
    han = st.date_input("Nhận cập nhật đến hết ngày", date.today() + timedelta(days=30),
                        min_value=date.today(), format="DD/MM/YYYY", key=f"{key}_han")
    url = duong_dan(CE.tao_ma(nam_hoc, han, ui.cookie_secret()))
    q, tt = st.columns([1, 2.4], vertical_alignment="center", gap="medium")
    q.image(USK.qr_png(url), width=170)
    with tt:
        st.caption(f"Năm học **{nam_hoc}** · gửi đường dẫn qua Zalo nhóm lớp hoặc in mã QR. Phụ "
                   "huynh nhập họ tên HS, chọn lớp, nhập email → ghi vào cột Email SLL của hồ "
                   "sơ.")
        st.code(url, language=None, wrap_lines=True)
        b = st.container(horizontal=True, gap="small")
        b.download_button("Tải mã QR", USK.qr_png(url, scale=24), "QR_CapNhatEmail.png",
                          mime="image/png", icon=":material/qr_code_2:", on_click="ignore",
                          key=f"{key}_qr")
        b.link_button("Mở thử biểu mẫu", url, icon=":material/open_in_new:")

    st.markdown("##### Phụ huynh chưa cập nhật")
    c1, c2 = st.columns([2, 1], vertical_alignment="bottom")
    kieu = c1.segmented_control("Danh sách", ["Chưa có email", "Chưa gửi biểu mẫu"],
                                default="Chưa có email", required=True, key=f"{key}_kieu",
                                help="Chưa gửi biểu mẫu: kể cả em đã có email cũ nhưng phụ "
                                     "huynh chưa xác nhận qua biểu mẫu năm nay")
    df = CE.chua_cap_nhat(nh, log, nam_hoc,
                          "chua_gui" if kieu == "Chưa gửi biểu mẫu" else "chua_co_email")
    lops = ["Tất cả lớp", *dict.fromkeys(df["Lớp"])]
    lop = c2.selectbox("Lớp", lops, key=f"{key}_lop")
    if lop != "Tất cả lớp":
        df = df[df["Lớp"] == lop]
    if df.empty:
        st.success("Tất cả phụ huynh trong danh sách đã cập nhật.", icon=":material/check:")
    else:
        st.dataframe(df, hide_index=True, width="stretch", height=min(38 + 35 * len(df), 360))
        tong = (df.groupby("Lớp").size().rename("Số HS chưa cập nhật").reset_index())
        ui.download_excel(f"Xuất Excel ({len(df)})", {"Chua_cap_nhat": df, "Theo_lop": tong},
                          f"PHHS_ChuaCapNhatEmail_{nam_hoc}.xlsx", key=f"{key}_xls")

    if loi_khop:
        with st.expander(f"{len(loi_khop)} lượt gửi chưa khớp học sinh (sai tên / trùng tên)",
                         icon=":material/help:"):
            st.caption("Các lượt này chưa ghi vào hồ sơ. Kiểm tra tên rồi nhập email trực tiếp "
                       "trong hồ sơ học sinh.")
            st.dataframe(pd.DataFrame(loi_khop).reindex(
                columns=["ThoiGian", "HoTen", "LopHoc", "Email", "KetQua"]).rename(columns={
                    "ThoiGian": "Thời gian", "HoTen": "Họ tên (PH nhập)", "LopHoc": "Lớp",
                    "KetQua": "Kết quả"}).sort_values("Thời gian", ascending=False),
                hide_index=True, width="stretch")
    if log_nam:
        ui.download_excel("Tải nhật ký cập nhật (Excel)", pd.DataFrame(log_nam).reindex(
            columns=["ThoiGian", "HoTen", "LopHoc", "Email", "EmailCu", "KetQua"]).rename(columns={
                "ThoiGian": "Thời gian", "HoTen": "Họ tên (PH nhập)", "LopHoc": "Lớp",
                "Email": "Email mới", "EmailCu": "Email cũ", "KetQua": "Kết quả"}),
            f"NhatKy_CapNhatEmail_{nam_hoc}.xlsx", key=f"{key}_log")

