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
        da = S.get("em_da") or {}
        st.html('<div class="dk-xong"><div class="ico">✅</div><h3>Cảm ơn quý phụ huynh!</h3>'
                '<p>Nhà trường đã nhận email'
                + (f' <b>{escape(da.get("email", ""))}</b> của học sinh '
                   f'<b>{escape(da.get("ten", ""))}</b> (lớp {escape(da.get("lop", ""))})'
                   if da else "") + '.</p></div>')
        if S.get("em_luot", 0) < MAX_LUOT_PHIEN:
            g1, g2 = st.columns(2)
            if da and g1.button("Nhập sai? Sửa lại", icon=":material/edit:", width="stretch"):
                S.pop("em_xong", None)  # mở lại biểu mẫu với thông tin vừa nhập để sửa
                S["em_ten"], S["em_lop"], S["em_mail"] = da["ten"], da["lop"], da["email"]
                st.rerun()
            if g2.button("Cập nhật cho học sinh khác", icon=":material/person_add:",
                         width="stretch"):
                for k in ("em_xong", "em_da", "em_ten", "em_lop", "em_mail"):
                    S.pop(k, None)
                st.rerun()
        USK._chan(muc_dich)
        return
    nh = ui.records(NHAP_HOC)
    lops = CE.ds_lop(nh, dot["nam_hoc"])
    st.html('<p class="dk-loi-moi">Kính chào quý phụ huynh! Vui lòng nhập <b>họ tên học sinh, '
            'lớp và email</b> để nhà trường gửi thông báo, kết quả học tập.</p>')
    with st.form("em_form", border=False):
        ho_ten = st.text_input("Họ và tên học sinh *", max_chars=80, key="em_ten",
                               placeholder="Ghi đầy đủ, có dấu — vd Nguyễn Minh An")
        if S.get("em_lop") not in lops:
            S.pop("em_lop", None)
        lop = st.selectbox("Lớp *", lops, index=None, placeholder="Chọn lớp", key="em_lop")
        email = st.text_input("Email phụ huynh *", max_chars=120, key="em_mail",
                              placeholder="vd tenphuhuynh@gmail.com")
        with st.container(key="dk_hp"):  # ô bẫy chống máy gửi tự động
            bay = st.text_input("Website", key="em_web", label_visibility="collapsed")
        gui = st.form_submit_button("Gửi cập nhật", icon=":material/send:", width="stretch")
    van_gui = False
    if S.get("em_hoi"):  # lần trước không tìm thấy học sinh: phụ huynh xác nhận vẫn gửi
        st.warning(f"Nhà trường **chưa tìm thấy** học sinh **{escape(S['em_hoi'][0])}** lớp "
                   f"**{escape(S['em_hoi'][1])}**. Quý phụ huynh kiểm tra lại họ tên (đầy đủ, có "
                   "dấu) và lớp rồi bấm Gửi lại; nếu chắc chắn đúng, bấm **Vẫn gửi** để nhà "
                   "trường kiểm tra.", icon=":material/search_off:")
        van_gui = st.button("Vẫn gửi", icon=":material/send:", key="em_van_gui")
    if gui or van_gui:
        if gui:
            S.pop("em_hoi", None)
        loi = CE.kiem_tra(ho_ten, lop, email, lops)
        if loi:
            st.error("\n".join(f"- {x}" for x in loi), icon=":material/error:")
        elif gui and not CE.tim_hs(nh, dot["nam_hoc"], ho_ten, lop):
            S["em_hoi"] = (" ".join(ho_ten.split()), lop)  # cho phụ huynh sửa trước khi ghi
            st.rerun()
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
            else:
                S.pop("em_hoi", None)
                S["em_luot"] = S.get("em_luot", 0) + 1
                S["em_da"] = {"ten": " ".join(ho_ten.split()), "lop": lop,
                              "email": email.strip().lower()}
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
    loi_khop = [r for r in log_nam if r.get("KetQua") in (CE.KHONG_THAY, CE.TRUNG_TEN)]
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

    st.markdown("##### Danh sách phụ huynh")
    tt = CE.trang_thai(nh, log, nam_hoc)
    loc = {"Chưa cập nhật": tt["Trạng thái"] != CE.TT_DA,
           "Chưa có email": tt["Trạng thái"] == CE.TT_CHUA,
           "Đã cập nhật": tt["Trạng thái"] == CE.TT_DA,
           "Tất cả": pd.Series(True, index=tt.index)}
    c1, c2 = st.columns([2.4, 1], vertical_alignment="bottom")
    kieu = c1.segmented_control(
        "Danh sách", list(loc), default="Chưa cập nhật", required=True, key=f"{key}_kieu",
        format_func=lambda k: f"{k}  {int(loc[k].sum())}",
        help="Chưa cập nhật: phụ huynh chưa gửi biểu mẫu năm nay (kể cả em đã có email cũ). "
             "Chưa có email: ô Email SLL còn trống. Đã cập nhật: đã gửi biểu mẫu / nhân viên ghép.")
    df = tt[loc[kieu]]
    lops = ["Tất cả lớp", *dict.fromkeys(tt["Lớp"])]
    lop = c2.selectbox("Lớp", lops, key=f"{key}_lop")
    if lop != "Tất cả lớp":
        df = df[df["Lớp"] == lop]
    if df.empty:
        st.info("Không có học sinh nào trong danh sách này.", icon=":material/check:")
    else:
        st.dataframe(df, hide_index=True, width="stretch", height=min(38 + 35 * len(df), 360),
                     column_config={"Trạng thái": st.column_config.TextColumn(width="medium")})
    lop_tt = CE.theo_lop(tt if lop == "Tất cả lớp" else tt[tt["Lớp"] == lop])
    ui.download_excel(f"Xuất Excel — {kieu.lower()} ({len(df)})",
                      {kieu[:31]: df, "Theo_lop": lop_tt, "Tat_ca": tt},
                      f"PHHS_Email_{kieu.replace(' ', '')}_{nam_hoc}.xlsx", key=f"{key}_xls")

    if loi_khop:
        with st.expander(f"{len(loi_khop)} lượt gửi chưa khớp học sinh (sai tên / trùng tên)",
                         icon=":material/help:", expanded=True):
            st.caption("Các lượt này chưa ghi vào hồ sơ. Chọn lượt gửi và đúng học sinh rồi bấm "
                       "Ghép — email được ghi vào hồ sơ em đó.")
            moi_nhat = sorted(loi_khop, key=lambda r: str(r.get("ThoiGian")), reverse=True)
            c1, c2, c3 = st.columns([1.6, 1.6, 0.8], vertical_alignment="bottom")
            i = c1.selectbox("Lượt gửi", range(len(moi_nhat)), key=f"{key}_lg",
                             format_func=lambda k: f"{moi_nhat[k].get('HoTen')} · "
                             f"{moi_nhat[k].get('LopHoc')} · {moi_nhat[k].get('Email')} "
                             f"({moi_nhat[k].get('KetQua')})")
            dong = moi_nhat[i]
            ung = [r for r in dang if str(r.get("LopHoc") or "").strip() == dong.get("LopHoc")]
            ung.sort(key=lambda r: str(r.get("HoTen")))
            hs = c2.selectbox(f"Ghép vào học sinh lớp {dong.get('LopHoc')}", ung, index=None,
                              format_func=lambda r: r.get("HoTen") or "", key=f"{key}_hs_{i}",
                              placeholder="Chọn học sinh")
            if c3.button("Ghép", type="primary", icon=":material/link:", width="stretch",
                         disabled=hs is None, key=f"{key}_ghep"):
                if ui.mutate(CE.ghep, ui.storage(), dong, hs, ui.current_user(),
                             success=f"Đã ghi email cho {hs.get('HoTen')}") is not None:
                    st.rerun()
    da_ghi = sorted([r for r in log_nam if CE.la_da_cap_nhat(r.get("KetQua"))],
                    key=lambda r: str(r.get("ThoiGian")), reverse=True)
    if da_ghi:
        with st.expander("Khôi phục email cũ (lượt gửi nhập nhầm)", icon=":material/undo:"):
            st.caption("Phụ huynh nhập nhầm cho học sinh khác / email sai: chọn lượt gửi → trả lại "
                       "email trước đó của hồ sơ.")
            c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
            i = c1.selectbox("Lượt đã ghi", range(len(da_ghi)), key=f"{key}_kp",
                             format_func=lambda k: f"{da_ghi[k].get('ThoiGian')} · "
                             f"{da_ghi[k].get('HoTen')} · {da_ghi[k].get('LopHoc')} · "
                             f"{da_ghi[k].get('EmailCu') or '(trống)'} → {da_ghi[k].get('Email')}")
            if c2.button("Khôi phục", icon=":material/undo:", width="stretch",
                         key=f"{key}_kp_go"):
                if ui.mutate(CE.khoi_phuc, ui.storage(), da_ghi[i], ui.current_user(),
                             success="Đã trả lại email cũ") is not None:
                    st.rerun()
    if log_nam:
        ui.download_excel("Tải nhật ký cập nhật (Excel)", pd.DataFrame(log_nam).reindex(
            columns=["ThoiGian", "HoTen", "LopHoc", "Email", "EmailCu", "KetQua"]).rename(columns={
                "ThoiGian": "Thời gian", "HoTen": "Họ tên (PH nhập)", "LopHoc": "Lớp",
                "Email": "Email mới", "EmailCu": "Email cũ", "KetQua": "Kết quả"}),
            f"NhatKy_CapNhatEmail_{nam_hoc}.xlsx", key=f"{key}_log")

