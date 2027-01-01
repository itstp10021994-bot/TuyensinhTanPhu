"""Giao diện cập nhật email phụ huynh: biểu mẫu cho phụ huynh (?em=<mã>, không đăng nhập) và hộp
quản lý cho nhân viên (đường dẫn + QR, số liệu, danh sách chưa cập nhật)."""
from __future__ import annotations

from datetime import date, timedelta
from html import escape
from urllib.parse import urlencode

import pandas as pd
import streamlit as st

from . import cap_nhat_email as CE, services, ui, ui_su_kien as USK
from .schema import CAP_NHAT_EMAIL, NHAP_HOC
import logging as _logging

log = _logging.getLogger(__name__)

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
/* Khung bảng nổi 3D: viền sáng phía trên, bóng nhiều lớp */
[class*="st-key-em_bang"] {background: linear-gradient(180deg, #FFFFFF 0%, #F4F8FF 100%);
  border: 1px solid #C9D8F2; border-radius: 20px; padding: 0 16px 14px; overflow: hidden;
  box-shadow: 0 1px 0 #FFFFFF inset, 0 -2px 0 rgba(11,59,140,.06) inset,
    0 2px 4px rgba(11,59,140,.06), 0 10px 24px rgba(11,59,140,.12),
    0 24px 48px -20px rgba(11,59,140,.25)}
.em-dau {margin: 0 -16px 12px; padding: 14px 18px 12px; color:#fff;
  background: linear-gradient(180deg, #3A7BEA 0%, #1A55C2 22%, #0B3B8C 70%, #082C6B 100%);
  border-bottom: 1px solid rgba(255,255,255,.25);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.45), inset 0 -3px 0 rgba(0,0,0,.2);
  text-shadow: 0 1px 1px rgba(0,0,0,.35)}
.em-dau .dong {display:flex; justify-content:space-between; align-items:baseline; gap:.6rem;
  flex-wrap: wrap}
.em-dau b {font-size: 1.08rem; letter-spacing: .01em}
.em-dau .so {font-size: .86rem; opacity: .95}
.em-tien {height: 10px; border-radius: 999px; margin-top: 9px; overflow: hidden;
  background: rgba(255,255,255,.22); box-shadow: inset 0 1px 3px rgba(0,0,0,.35)}
.em-tien i {display:block; height:100%; border-radius:999px;
  background: linear-gradient(180deg, #8EF0B2 0%, #34C759 55%, #1E9E46 100%);
  box-shadow: 0 0 8px rgba(52,199,89,.6), inset 0 1px 0 rgba(255,255,255,.6)}
[class*="st-key-em_bang"] [data-testid="stDataFrame"] {border-radius: 12px;
  box-shadow: 0 0 0 1px #D5E2F7, 0 3px 10px rgba(11,59,140,.08)}
[class*="st-key-em_luu_nut"] button {min-height: 48px; border-radius: 12px !important;
  font-size: 1.02rem; font-weight: 700; border: 0 !important; color: #fff !important;
  background: linear-gradient(180deg, #3A7BEA 0%, #1256C4 45%, #0B3B8C 100%) !important;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.45), inset 0 -3px 0 rgba(0,0,0,.25),
    0 6px 14px rgba(11,59,140,.35); text-shadow: 0 1px 1px rgba(0,0,0,.35)}
[class*="st-key-em_luu_nut"] button:active {transform: translateY(1px);
  box-shadow: inset 0 2px 4px rgba(0,0,0,.3)}
.em-cam-on {border-radius: 18px; padding: 18px 20px; margin: 4px 0 14px; display:flex; gap:14px;
  align-items:center; color:#0F3D24; border: 1px solid #BFE8CC;
  background: linear-gradient(135deg, #F0FBF4 0%, #DDF5E6 100%);
  box-shadow: inset 0 1px 0 #fff, 0 8px 20px rgba(30,158,70,.15)}
.em-cam-on .ico {font-size: 38px; line-height: 1}
.em-cam-on h4 {margin: 0 0 4px; color:#136C33; font-size: 1.12rem}
.em-cam-on p {margin: 0; font-size: .92rem; color:#24563A}
.em-cam-on p b.do {color:#C62828}
.em-lop {display:flex; flex-wrap:wrap; gap:.4rem .9rem; align-items:center; color:#3B4A63;
  margin: 2px 2px 8px}
.em-lop b {color:#0B3B8C; font-size:1.15rem}
[class*="st-key-em_chon"] {background:#fff; border:1px solid #DCE5F3; border-radius:18px;
  padding: 14px 16px; box-shadow: 0 6px 22px rgba(15,40,90,.07); margin-bottom: 6px}
.em-lop span {background:#E8F0FC; color:#0B3B8C; border-radius:999px; padding:2px 10px;
  font-size:.82rem; font-weight:600}
</style>"""


# Màu tô (nền đỏ nhạt / chữ đỏ / nền xanh nhạt / chữ xanh). Máy bật chế độ tối: bảng bị đảo màu
# (invert + hue-rotate 180°) để nền sáng, nên dùng màu "bù" — sau khi đảo ra đúng màu sáng.
_MAU = {"sang": ("#FDE7E7", "#8A1C1C", "#C62828", "#E6F7EC", "#1E7B3C"),
        "toi": ("#250F0F", "#FFB4B4", "#FF9494", "#001106", "#58B576")}


def _to_dong(r: pd.Series, toi: bool = False) -> list[str]:
    """Tô dòng chưa nhập: nền đỏ nhạt, trạng thái chữ đỏ; đã nhập: trạng thái xanh."""
    do_nen, do_chu, do_tt, xanh_nen, xanh_chu = _MAU["toi" if toi else "sang"]
    chua = str(r.get("Trạng thái", "")).startswith("✗")
    nen = f"background-color: {do_nen}; color: {do_chu}" if chua else ""
    out = []
    for c in r.index:
        if c == "Trạng thái":
            out.append(f"background-color: {do_nen}; color: {do_tt}; font-weight: 700" if chua
                       else f"background-color: {xanh_nen}; color: {xanh_chu}; font-weight: 700")
        elif c in ("Họ và tên học sinh", "Ngày sinh"):
            out.append(nen)
        else:
            out.append("")
    return out


def _ngay(v) -> str:
    d = pd.to_datetime(v, errors="coerce")
    return "" if pd.isna(d) else f"{d:%d/%m/%Y}"


_ICO = USK._ICO  # biểu tượng Material thay cho emoji


@st.cache_resource(show_spinner=False)
def _gioi_han_pin() -> CE.GioiHanPin:
    return CE.GioiHanPin()


def _mo_khoa_pin(ma: str) -> bool:
    """Đường dẫn chung: hỏi mã PIN 6 số (nhân viên gửi riêng). Đúng -> nhớ trong phiên."""
    S = st.session_state
    khoa = f"em_pin_ok_{ma.split('.', 1)[0][-16:]}"
    if S.get(khoa):
        return True
    gh = _gioi_han_pin()
    if gh.bi_khoa(ma):
        st.html(f'<div class="dk-xong"><div class="ico">{_ICO("lock_clock")}</div><h3>Tạm khóa'
                '</h3><p>Nhập sai mã PIN quá nhiều lần. Vui lòng thử lại sau 15 phút hoặc liên hệ '
                'bộ phận Tuyển sinh.</p></div>')
        return False
    st.html('<p class="dk-loi-moi">Kính chào thầy cô! Nhập <b>mã PIN 6 số</b> bộ phận Tuyển sinh '
            'đã gửi để mở danh sách lớp. Thầy cô có đường dẫn riêng của lớp thì không cần PIN.</p>')
    with st.container(key="em_chon"), st.form("em_pin_form", border=False):
        pin = st.text_input("Mã PIN *", type="password", max_chars=6, placeholder="6 chữ số")
        ok = st.form_submit_button("Mở biểu mẫu", icon=":material/lock_open:", type="primary")
    if ok:
        if CE.dung_pin(ma, ui.cookie_secret(), pin):
            S[khoa] = True
            st.rerun()
        gh.ghi_sai(ma)
        st.error("Mã PIN chưa đúng. Kiểm tra lại tin nhắn của bộ phận Tuyển sinh.",
                 icon=":material/error:")
    return False


def trang_phhs(ma: str):
    """Biểu mẫu cho GVCN (?em=<mã>): chọn lớp → bảng học sinh điền email."""
    st.html(USK.css_cong_khai() + _CSS_GVCN)
    S = st.session_state
    dot, loi = CE.doc_ma(ma, ui.cookie_secret())
    USK._hero(None, "Cập nhật email phụ huynh",
              f"Dành cho GVCN · năm học {dot['nam_hoc']}" + (f" · lớp {dot['lop']}" if dot.get("lop") else "")
              if dot else None)
    muc_dich = "nhà trường gửi thông tin học tập, thông báo cho phụ huynh"
    if not dot:
        st.html(f'<div class="dk-xong"><div class="ico">{_ICO("lock")}</div><h3>Không mở được biểu mẫu</h3>'
                f'<p>{escape(loi)} Vui lòng liên hệ bộ phận Tuyển sinh.</p></div>')
        USK._chan(muc_dich)
        return
    nam = dot["nam_hoc"]
    nh = ui.records(NHAP_HOC)
    lops = CE.ds_lop(nh, nam)
    if dot.get("lop"):  # đường dẫn RIÊNG của một lớp: không chọn được lớp khác
        lop = dot["lop"]
        if lop not in lops:
            st.html(f'<div class="dk-xong"><div class="ico">{_ICO("person_off")}</div>'
                    f'<h3>Lớp {escape(lop)} chưa có học sinh</h3><p>Năm học {escape(nam)} chưa có '
                    'học sinh đang học trong lớp này. Vui lòng liên hệ bộ phận Tuyển sinh.</p></div>')
            USK._chan(muc_dich)
            return
        st.html(f'<p class="dk-loi-moi">Kính chào thầy cô! Dưới đây là danh sách học sinh lớp '
                f'<b>{escape(lop)}</b> — điền email phụ huynh vào bảng rồi bấm Lưu.</p>')
    else:  # đường dẫn CHUNG: phải nhập mã PIN trước khi xem danh sách lớp
        if not _mo_khoa_pin(ma):
            USK._chan(muc_dich)
            return
        if S.get("em_lop") not in lops:
            S.pop("em_lop", None)
        if not S.get("em_lop"):
            st.html('<p class="dk-loi-moi">Kính chào thầy cô! Chọn <b>lớp chủ nhiệm</b> để mở '
                    'danh sách học sinh, sau đó điền email phụ huynh vào bảng.</p>')
        with st.container(key="em_chon"):
            lop = st.selectbox("GVCN lớp *", lops, index=None, placeholder="Chọn lớp",
                               key="em_lop", on_change=lambda: S.pop("em_luu", None))
        if not lop:
            USK._chan(muc_dich)
            return

    # bước 2: bảng học sinh của lớp
    hs = CE.hs_lop(nh, nam, lop)
    # nhập mới 100%: chỉ hiện email đã nhập trong đợt này (không hiện email cũ trong hồ sơ)
    da_nhap = CE.nhap_moi(ui.records(CAP_NHAT_EMAIL, optional=True), nam)
    co = sum(1 for r in hs if str(r["id"]) in da_nhap)
    con = len(hs) - co
    if "em_luu" in S:  # lời cảm ơn giữ đến lần lưu / đổi lớp sau
        n = S["em_luu"]
        thieu = (f'Còn <b class="do">{con} em chưa nhập</b> (tô đỏ trong bảng) — thầy cô nhập bổ '
                 'sung bất cứ lúc nào.' if con else 'Lớp đã nhập <b>đủ 100%</b> email phụ huynh.')
        st.html(f'<div class="em-cam-on"><div class="ico">{_ICO("celebration")}</div><div>'
                '<h4>Cảm ơn thầy cô!</h4>'
                + (f'<p>Đã lưu email của <b>{n}</b> học sinh lớp <b>{escape(lop)}</b>. '
                   if n else '<p>Không có thay đổi nào cần lưu. ')
                + f'{thieu}</p></div></div>')
    bang = pd.DataFrame([{"id": str(r["id"]), "Họ và tên học sinh": r.get("HoTen") or "",
                          "Ngày sinh": _ngay(r.get("NgaySinh")),
                          "Email phụ huynh": da_nhap.get(str(r["id"]), {}).get("moi", ""),
                          "Trạng thái": "✓ Đã nhập" if str(r["id"]) in da_nhap else "✗ Chưa nhập"}
                         for r in hs])
    st.caption("**Nhập mới** email phụ huynh cho từng em (bấm vào ô để gõ, có thể dán cả cột từ "
               "Excel) rồi bấm **Lưu email**. Đã lưu vẫn sửa được hoặc nhập bổ sung các em còn "
               "thiếu. App kiểm tra tên miền (vd gmail.com) trước khi lưu.")
    phan = round(100 * co / len(hs)) if hs else 0
    with st.container(key="em_bang"):
        st.html(f'<div class="em-dau"><div class="dong"><b>Lớp {escape(lop)} · {len(hs)} học sinh'
                f'</b><span class="so">{co}/{len(hs)} đã nhập · {phan}%</span></div>'
                f'<div class="em-tien"><i style="width:{phan}%"></i></div></div>')
        sua = st.data_editor(
            bang.style.apply(_to_dong, axis=1, toi=USK.may_toi()), hide_index=True, width="stretch", num_rows="fixed",
            height=min(40 + 35 * len(bang), 720),
            disabled=["Họ và tên học sinh", "Ngày sinh", "Trạng thái"],
            column_order=["Họ và tên học sinh", "Ngày sinh", "Email phụ huynh", "Trạng thái"],
            column_config={
                "Họ và tên học sinh": st.column_config.TextColumn(width=150, pinned=True),
                "Ngày sinh": st.column_config.TextColumn(width=92),
                "Email phụ huynh": st.column_config.TextColumn(
                    width=230, validate=r"^$|^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$",
                    help="Vd tenphuhuynh@gmail.com"),
                "Trạng thái": st.column_config.TextColumn(width=95)},
            key=f"em_ed_{lop}_{ui.data_version()}")
        luu = st.button("Lưu email", type="primary", icon=":material/save:", width="stretch",
                        key="em_luu_nut")
    if luu:
        if not _gioi_han().cho_phep(f"luu|{nam}|{lop}"):
            st.warning("Đang có nhiều lượt lưu, thầy cô vui lòng bấm lại sau ít phút.",
                       icon=":material/hourglass_top:")
        else:
            emails = dict(zip(sua["id"], sua["Email phụ huynh"].fillna("").astype(str)))
            bar = st.progress(0.0, text="Đang lưu…")
            try:
                kho = ui._UserStorage(ui._base_storage(), f"GVCN lớp {lop}")
                n, sai = CE.luu_lop(kho, hs, emails, nam, lop, f"lớp {lop}",
                                    ui.records(CAP_NHAT_EMAIL, optional=True),
                                    progress=lambda d, t: bar.progress(d / t,
                                                                       text=f"Đã lưu {d}/{t}"))
            except Exception:  # noqa: BLE001 — không hiện chi tiết lỗi
                log.debug("Không cập nhật được thanh tiến độ", exc_info=True)
                bar.empty()
                st.error("Chưa lưu được, thầy cô vui lòng thử lại sau ít phút.",
                         icon=":material/cloud_off:")
            else:
                bar.empty()
                if sai:
                    st.error("Chưa lưu — thầy cô kiểm tra lại các email sau:\n" +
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
    kieu_dd = st.segmented_control(
        "Loại đường dẫn", ["Riêng từng lớp", "Chung + mã PIN"], default="Riêng từng lớp",
        required=True, key=f"{key}_kieu_dd",
        help="Riêng từng lớp (khuyên dùng): mỗi GVCN chỉ mở được đúng lớp mình. Chung: một "
             "đường dẫn cho mọi lớp, GVCN phải nhập mã PIN gửi riêng.")
    if kieu_dd == "Riêng từng lớp":
        lops = CE.ds_lop(nh, nam_hoc)
        ds = pd.DataFrame([{"Lớp": lp, "Số HS": len(CE.hs_lop(nh, nam_hoc, lp)),
                            "Đường dẫn": duong_dan(CE.tao_ma(nam_hoc, han, ui.cookie_secret(), lp))}
                           for lp in lops])
        if ds.empty:
            st.info("Năm học này chưa có lớp nào có học sinh đang học.", icon=":material/info:")
        else:
            st.caption(f"Gửi mỗi GVCN **đường dẫn của lớp mình** — mở ra là bảng học sinh lớp đó, "
                       f"không xem được lớp khác. {len(ds)} lớp · hết hạn {han:%d/%m/%Y}.")
            c1, c2 = st.columns([2.4, 1], vertical_alignment="top", gap="medium")
            c1.dataframe(ds, hide_index=True, width="stretch", height=min(38 + 35 * len(ds), 320),
                         column_config={"Đường dẫn": st.column_config.LinkColumn(
                             display_text="Mở biểu mẫu lớp"),
                             "Số HS": st.column_config.NumberColumn(width="small")})
            with c2:
                lp = st.selectbox("Mã QR của lớp", lops, key=f"{key}_qr_lop")
                url = ds.loc[ds["Lớp"] == lp, "Đường dẫn"].iloc[0]
                st.image(USK.qr_png(url), width=150)
                st.download_button(f"Tải QR lớp {lp}", USK.qr_png(url, scale=24),
                                   f"QR_Email_{lp}.png", mime="image/png",
                                   icon=":material/qr_code_2:", on_click="ignore",
                                   key=f"{key}_qr_dl")
            ui.download_excel(f"Tải danh sách đường dẫn ({len(ds)} lớp)", ds,
                              f"DuongDan_EmailPHHS_{nam_hoc}.xlsx", key=f"{key}_dd_xls")
    else:
        ma = CE.tao_ma(nam_hoc, han, ui.cookie_secret())
        url = duong_dan(ma)
        q, tt = st.columns([1, 2.4], vertical_alignment="center", gap="medium")
        q.image(USK.qr_png(url), width=170)
        with tt:
            st.caption(f"Năm học **{nam_hoc}** · một đường dẫn cho mọi GVCN. Người mở phải nhập "
                       "**mã PIN** mới xem được danh sách lớp — gửi PIN **riêng** (vd tin nhắn Zalo), "
                       "không gửi chung với đường dẫn.")
            st.code(url, language=None, wrap_lines=True)
            st.markdown(f":material/password: Mã PIN: **`{CE.ma_pin(ma, ui.cookie_secret())}`**")
            b = st.container(horizontal=True, gap="small")
            b.download_button("Tải mã QR", USK.qr_png(url, scale=24), "QR_CapNhatEmail.png",
                              mime="image/png", icon=":material/qr_code_2:", on_click="ignore",
                              key=f"{key}_qr")
            b.link_button("Mở thử biểu mẫu", url, icon=":material/open_in_new:")

    tt = CE.trang_thai(nh, log, nam_hoc)
    st.markdown("##### Danh sách phụ huynh")
    loc = {"Chưa cập nhật": tt["Trạng thái"] != CE.TT_DA,
           "Chưa có email": tt["Trạng thái"] == CE.TT_CHUA,
           "Đã cập nhật": tt["Trạng thái"] == CE.TT_DA,
           "Tất cả": pd.Series(True, index=tt.index)}
    kieu = st.segmented_control(
        "Danh sách", list(loc), default="Chưa cập nhật", required=True, key=f"{key}_kieu",
        format_func=lambda k: f"{k}  {int(loc[k].sum())}",
        help="Chưa cập nhật: phụ huynh chưa gửi biểu mẫu năm nay (kể cả em đã có email cũ). "
             "Chưa có email: ô Email SLL còn trống. Đã cập nhật: đã gửi biểu mẫu / nhân viên ghép.")
    df = tt[loc[kieu]]
    c2, c3 = st.columns([1, 2], vertical_alignment="bottom")
    lops = ["Tất cả lớp", *dict.fromkeys(tt["Lớp"])]
    lop = c2.selectbox("Lớp", lops, key=f"{key}_lop", label_visibility="collapsed")
    if lop != "Tất cả lớp":
        df = df[df["Lớp"] == lop]
    tim = c3.text_input("Tìm", key=f"{key}_tim", icon=":material/search:",
                        placeholder="Tên HS, lớp, email…", label_visibility="collapsed")
    df = services.loc_bang(df, tim)
    if df.empty:
        st.info("Không có học sinh nào trong danh sách này.", icon=":material/check:")
    else:
        st.dataframe(df, hide_index=True, width="stretch", height=min(38 + 35 * len(df), 360),
                     column_config={"Trạng thái": st.column_config.TextColumn(width="medium")})
    lop_tt = CE.theo_lop(tt if lop == "Tất cả lớp" else tt[tt["Lớp"] == lop])
    ui.download_excel(f"Xuất Excel — {kieu.lower()} ({len(df)})",
                      {kieu[:31]: df, "Theo_lop": lop_tt, "Tat_ca": tt},
                      f"PHHS_Email_{kieu.replace(' ', '')}_{nam_hoc}.xlsx", key=f"{key}_xls")

    st.markdown("##### So sánh email cũ – nhập mới")
    ss = CE.so_sanh(nh, log, nam_hoc)
    if lop != "Tất cả lớp":
        ss = ss[ss["Lớp"] == lop]
    loai = [CE.SS_KHAC, CE.SS_KHOP, CE.SS_MOI, CE.SS_CHUA]
    k2 = ui.kpi_row(4, key=f"{key}_ss_kpis")
    for o, ten in zip(k2, loai):
        ui.kpi(o, ten, int((ss["So sánh"] == ten).sum()))
    xem = st.segmented_control("Xem", ["Khác email cũ", "Tất cả đã nhập", "Tất cả"],
                               default="Khác email cũ", required=True, key=f"{key}_ss_xem")
    v = (ss[ss["So sánh"] == CE.SS_KHAC] if xem == "Khác email cũ" else
         ss[ss["So sánh"] != CE.SS_CHUA] if xem == "Tất cả đã nhập" else ss)
    if v.empty:
        st.caption("Không có học sinh nào trong mục này.")
    else:
        st.dataframe(v, hide_index=True, width="stretch", height=min(38 + 35 * len(v), 360))
    ui.download_excel(f"Xuất so sánh (Excel, {len(ss)})", {"So_sanh": ss, "Khac_email_cu": ss[
        ss["So sánh"] == CE.SS_KHAC]}, f"SoSanh_EmailPHHS_{nam_hoc}.xlsx", key=f"{key}_ss_xls")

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

