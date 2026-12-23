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


# ------------------------------------------------------------------ giáo viên chủ nhiệm
_CSS_GVCN = """<style>
.block-container {max-width: 860px !important}
[class*="st-key-em_bang"] {background:#fff; border:1px solid #DCE5F3; border-radius:18px;
  padding: 16px 16px 10px; box-shadow: 0 6px 22px rgba(15,40,90,.07)}
.em-lop {display:flex; flex-wrap:wrap; gap:.4rem .9rem; align-items:center; color:#3B4A63;
  margin: 2px 2px 8px}
.em-lop b {color:#0B3B8C; font-size:1.15rem}
.em-lop span {background:#E8F0FC; color:#0B3B8C; border-radius:999px; padding:2px 10px;
  font-size:.82rem; font-weight:600}
</style>"""


@st.cache_resource
def _sai_ma():
    from .su_kien import GioiHan
    return GioiHan(n=8, giay=600)  # tối đa 8 lần nhập sai mã / 10 phút mỗi lớp


def _bi_khoa(khoa: str) -> bool:
    import time
    g = _sai_ma()
    return len([t for t in g.luot.get(khoa, []) if time.time() - t < g.giay]) >= g.n


def _ngay(v) -> str:
    d = pd.to_datetime(v, errors="coerce")
    return "" if pd.isna(d) else f"{d:%d/%m/%Y}"


def trang_phhs(ma: str):
    """Biểu mẫu cho GVCN (?em=<mã>): chọn lớp + mã lớp → bảng học sinh điền email."""
    st.html(USK._CSS + _CSS_GVCN)
    S = st.session_state
    bm = ui.cookie_secret()
    dot, loi = CE.doc_ma(ma, bm)
    USK._hero(None, "Cập nhật email phụ huynh",
              f"👩‍🏫 Dành cho GVCN · năm học {dot['nam_hoc']}" if dot else None)
    muc_dich = "nhà trường gửi thông tin học tập, thông báo cho phụ huynh"
    if not dot:
        st.html(f'<div class="dk-xong"><div class="ico">🔒</div><h3>Không mở được biểu mẫu</h3>'
                f'<p>{escape(loi)} Vui lòng liên hệ bộ phận Tuyển sinh.</p></div>')
        USK._chan(muc_dich)
        return
    nam = dot["nam_hoc"]
    nh = ui.records(NHAP_HOC)
    lops = CE.ds_lop(nh, nam)
    lop = S.get("em_lop_ok")
    if lop not in lops:  # bước 1: chọn lớp + mã lớp
        S.pop("em_lop_ok", None)
        st.html('<p class="dk-loi-moi">Kính chào thầy cô! Chọn <b>lớp chủ nhiệm</b> và nhập '
                '<b>mã lớp</b> (bộ phận Tuyển sinh gửi) để mở danh sách học sinh, sau đó điền '
                'email phụ huynh vào bảng.</p>')
        with st.form("em_vao", border=False):
            lop_chon = st.selectbox("GVCN lớp *", lops, index=None, placeholder="Chọn lớp")
            gv = st.text_input("Họ tên giáo viên chủ nhiệm *", max_chars=80,
                               placeholder="Vd Nguyễn Thị Hoa")
            ma_lop = st.text_input("Mã lớp *", max_chars=8, type="password",
                                   placeholder="6 số do bộ phận Tuyển sinh gửi")
            vao = st.form_submit_button("Mở danh sách lớp", icon=":material/login:",
                                        width="stretch")
        if vao:
            if not lop_chon or not gv.strip() or not ma_lop.strip():
                st.error("Chọn lớp, nhập họ tên và mã lớp.", icon=":material/error:")
            elif _bi_khoa(f"{nam}|{lop_chon}"):
                st.error("Nhập sai mã quá nhiều lần — vui lòng thử lại sau 10 phút.",
                         icon=":material/lock_clock:")
            elif not CE.dung_ma_lop(nam, lop_chon, ma_lop, bm):
                _sai_ma().cho_phep(f"{nam}|{lop_chon}")  # đếm lần sai
                st.error("Mã lớp chưa đúng. Kiểm tra lại mã bộ phận Tuyển sinh đã gửi.",
                         icon=":material/error:")
            else:
                S["em_lop_ok"], S["em_gv"] = lop_chon, " ".join(gv.split())
                st.rerun()
        USK._chan(muc_dich)
        return

    # bước 2: bảng học sinh của lớp
    hs = CE.hs_lop(nh, nam, lop)
    co = sum(1 for r in hs if str(r.get("EmailSLL") or "").strip())
    st.html(f'<div class="em-lop">Lớp <b>{escape(lop)}</b><span>{len(hs)} học sinh</span>'
            f'<span>{co} đã có email</span><span>GVCN: {escape(S.get("em_gv", ""))}</span>'
            '</div>')
    if "em_luu" in S:  # giữ thông báo đến lần lưu / đổi lớp sau
        n = S["em_luu"]
        st.success(f"Đã lưu email của **{n}** học sinh lớp {lop}. Cảm ơn thầy cô!" if n else
                   "Không có thay đổi nào cần lưu.", icon=":material/check_circle:")
    bang = pd.DataFrame([{"id": str(r["id"]), "STT": i, "Họ và tên học sinh": r.get("HoTen") or "",
                          "Ngày sinh": _ngay(r.get("NgaySinh")),
                          "Email phụ huynh": str(r.get("EmailSLL") or "")}
                         for i, r in enumerate(hs, 1)])
    st.caption("Điền / sửa cột **Email phụ huynh** (bấm vào ô để gõ, có thể dán cả cột từ Excel). "
               "Ô để trống: chưa có email. Xong bấm **Lưu email**.")
    with st.container(key="em_bang"):
        sua = st.data_editor(
            bang, hide_index=True, width="stretch", num_rows="fixed",
            height=min(40 + 35 * len(bang), 720), disabled=["STT", "Họ và tên học sinh",
                                                            "Ngày sinh"],
            column_order=["STT", "Họ và tên học sinh", "Ngày sinh", "Email phụ huynh"],
            column_config={
                "STT": st.column_config.NumberColumn(width=50),
                "Họ và tên học sinh": st.column_config.TextColumn(width="medium"),
                "Ngày sinh": st.column_config.TextColumn(width=100),
                "Email phụ huynh": st.column_config.TextColumn(
                    width="large", validate=r"^$|^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$",
                    help="Vd tenphuhuynh@gmail.com")},
            key=f"em_ed_{lop}_{ui.data_version()}")
        luu = st.button("Lưu email", type="primary", icon=":material/save:", width="stretch",
                        key="em_luu_nut")
    c1, _ = st.columns([1, 2])
    if c1.button("Đổi lớp", icon=":material/swap_horiz:", key="em_doi"):
        S.pop("em_lop_ok", None)
        S.pop("em_luu", None)
        st.rerun()
    if luu:
        if not _gioi_han().cho_phep(f"luu|{nam}|{lop}"):
            st.warning("Đang có nhiều lượt lưu, thầy cô vui lòng bấm lại sau ít phút.",
                       icon=":material/hourglass_top:")
        else:
            emails = dict(zip(sua["id"], sua["Email phụ huynh"].fillna("").astype(str)))
            bar = st.progress(0.0, text="Đang lưu…")
            try:
                kho = ui._UserStorage(ui._base_storage(), f"GVCN {S.get('em_gv', '')}".strip())
                n, sai = CE.luu_lop(kho, hs, emails, nam, lop, S.get("em_gv", ""),
                                    ui.records(CAP_NHAT_EMAIL, optional=True),
                                    progress=lambda d, t: bar.progress(d / t,
                                                                       text=f"Đã lưu {d}/{t}"))
            except Exception:  # noqa: BLE001 — không hiện chi tiết lỗi
                bar.empty()
                st.error("Chưa lưu được, thầy cô vui lòng thử lại sau ít phút.",
                         icon=":material/cloud_off:")
            else:
                bar.empty()
                if sai:
                    st.error("Chưa lưu — email chưa đúng định dạng:\n" +
                             "\n".join(f"- {x}" for x in sai), icon=":material/error:")
                else:
                    S["em_luu"] = n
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
        st.caption(f"Năm học **{nam_hoc}** · gửi đường dẫn **kèm mã lớp** (bảng bên dưới) cho "
                   "từng giáo viên chủ nhiệm. GVCN chọn lớp, nhập mã → điền email phụ huynh "
                   "vào bảng học sinh → ghi vào cột Email SLL của hồ sơ.")
        st.code(url, language=None, wrap_lines=True)
        b = st.container(horizontal=True, gap="small")
        b.download_button("Tải mã QR", USK.qr_png(url, scale=24), "QR_CapNhatEmail.png",
                          mime="image/png", icon=":material/qr_code_2:", on_click="ignore",
                          key=f"{key}_qr")
        b.link_button("Mở thử biểu mẫu", url, icon=":material/open_in_new:")

    tt = CE.trang_thai(nh, log, nam_hoc)
    with st.expander("Mã lớp gửi giáo viên chủ nhiệm", icon=":material/key:"):
        bm = ui.cookie_secret()
        ml = CE.theo_lop(tt)[["Lớp", "Sĩ số", "Đã cập nhật"]]
        ml = ml[ml["Lớp"] != "Chưa xếp lớp"]
        ml.insert(1, "Mã lớp", [CE.ma_lop(nam_hoc, x, bm) for x in ml["Lớp"]])
        st.caption("Mỗi lớp một mã 6 số (cố định theo năm học) — chỉ gửi riêng cho GVCN lớp đó. "
                   "Sai mã 8 lần trong 10 phút thì lớp tạm khóa.")
        st.dataframe(ml, hide_index=True, width="stretch", height=min(38 + 35 * len(ml), 360))
        ui.download_excel("Tải bảng mã lớp (Excel)", ml.assign(**{"Đường dẫn": url}),
                          f"MaLop_GVCN_Email_{nam_hoc}.xlsx", key=f"{key}_ma_xls")

    st.markdown("##### Danh sách phụ huynh")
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

