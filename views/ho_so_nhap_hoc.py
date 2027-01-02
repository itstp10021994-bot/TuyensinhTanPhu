"""Hồ sơ nhập học — bố cục như app Power Apps cũ.

Trái: lọc Khối / Lớp / Trạng thái + tìm kiếm, danh sách thẻ học sinh (20 thẻ/trang) với nút
Rút HS, Xếp lớp, Đăng ký xe, Nhóm môn, Xóa. Phải: "Thông tin chi tiết học sinh đăng ký nhập
học" theo tab (Thông tin học sinh, Cha mẹ / NGH, Quá trình học tập, Liên hệ khẩn cấp, Tài khoản
ngân hàng, Lựa chọn môn…) và nút Thu hồ sơ, Thanh toán học phí, Lưu hồ sơ. Học sinh đang chọn
nằm ở ?id=... để giữ khi tải lại trang.
"""
from dataclasses import replace
from datetime import date, timedelta

from html import escape

import pandas as pd
import streamlit as st

from tuyensinh import (bien_nhan, config, export_vemis, importer, services, ui, ui_quan_tri,
                       ui_rut_ho_so)
from tuyensinh.schema import (G_CHUNG, G_DIACHI, G_GIADINH, G_GIAYTO, G_HOCPHI, G_HOCTAP,
                              G_KHANCAP, G_LIENLAC, G_MON, G_NGANHANG, GIAY_TO_NHAP_HOC, MON_HOC,
                              NHAP_HOC, NOI_TRU_PHONG, TINH_TRANG_HS, TUYEN_SINH)

S = st.session_state
S.setdefault("nh_v", 0)
GT_LOC = (services.BS_THIEU, services.BS_SAP_HAN, services.BS_QUA_HAN)  # bộ lọc Giấy tờ
qp = st.query_params
nam_hoc = ui.nam_hoc()
storage = ui.storage()
F = NHAP_HOC.get

TT_COLOR = {"Đang nhập hồ sơ": "blue", "Đang đóng phí": "orange", "Đã đóng phí": "green",
            "Đã nhập học": "violet", "Học tiếp": "violet", "Không học tiếp": "gray",
            "Rút hồ sơ": "red"}
TT_HEX = {"Đang nhập hồ sơ": "#0284C7", "Đang đóng phí": "#D97706", "Đã đóng phí": "#16A34A",
          "Đã nhập học": "#0D9488", "Học tiếp": "#7C4DDB", "Không học tiếp": "#7A8699",
          "Rút hồ sơ": "#DC2626"}
TAT_CA = "Tất cả"
NHOM = (services.NHOM_THU_TUC, services.NHOM_CHINH_THUC, TAT_CA)  # 3 danh sách của trang
DANG_HOC = "Đang theo học"  # bộ lọc mặc định: bỏ HS đã rút / không học tiếp

ts = ui.df(TUYEN_SINH, nam_hoc)
rut = ui.memo(TUYEN_SINH, "rut", lambda: set(
    ui.df(TUYEN_SINH).query("TrangThai == 'Rút hồ sơ'")["id"]))


def _nh_frame() -> pd.DataFrame:
    """Hồ sơ của năm + cột tính sẵn (tình trạng rút, % hoàn thiện, khối-phân hệ)."""
    df = ui.df(NHAP_HOC, nam_hoc)
    if df.empty:
        return df.assign(HoanThien=[], KhoiPH=[])
    df["HoanThien"] = (services.completeness(df) * 100).round()
    df["KhoiPH"] = [f"{k}-{p}" if k and p else k or p for k, p in zip(df["Khoi"], df["PhanHe"])]
    return df


nh = ui.memo(NHAP_HOC, ("nh_view", nam_hoc), _nh_frame).copy()
# bước Data tuyển sinh của từng hồ sơ (hồ sơ tạo trước 2.32.0 chỉ có khi đã bấm Nhập học)
ts_buoc = dict(zip(ui.df(TUYEN_SINH)["id"].astype(str), ui.df(TUYEN_SINH)["TrangThai"]))
nh["Nhom"] = [services.nhom(r, ts_buoc.get(str(r["TuyenSinhID"] or ""), ""))
              for r in nh[["TinhTrangHS", "TuyenSinhID"]].to_dict("records")] if len(nh) else []


def open_record(item_id: str):
    qp.clear()
    qp["id"] = item_id


def back_to_list():
    qp.clear()
    S.nh_v += 1


def mo_sau(fn, rec: dict):
    """Hộp thoại không mở lồng trong cửa sổ hồ sơ: đóng cửa sổ rồi mở ở lần chạy sau."""
    ui.mo_sau(fn, rec)
    back_to_list()
    st.rerun()


def noi_tru(rec: dict) -> bool:
    """Chỉ học sinh nội trú mới đăng ký xe đưa đón (về nhà cuối tuần)."""
    return str(rec.get("NoiTruBanTru") or "").startswith("Nội trú")


def done(res):
    if res is not None:
        S.nh_v += 1
        st.rerun()


# ================================================================== hộp thoại thao tác
@ui.dialog("Xếp lớp")
def xep_lop_dialog(rec: dict):
    st.markdown(f"**{rec.get('HoTen')}** · Khối {rec.get('KhoiPH') or rec.get('Khoi') or '—'}")
    khoi = str(rec.get("Khoi") or "")
    lops = sorted({x for x in ui.df(NHAP_HOC, nam_hoc)["LopHoc"] if x})
    goi_y = services.lop_cua_khoi(lops, [khoi])
    cur = rec.get("LopHoc") or None
    lop = st.selectbox("Lớp", goi_y + ([cur] if cur and cur not in goi_y else []),
                       index=None if not cur else (goi_y + [cur]).index(cur),
                       accept_new_options=True, placeholder="Chọn hoặc gõ tên lớp (vd 10A1)")
    if st.button("Lưu lớp", type="primary", icon=":material/check:", width="stretch",
                 disabled=not lop):
        done(ui.mutate(services.cap_nhat_nhap_hoc, storage, rec["id"], {"LopHoc": lop},
                       success=f"Đã xếp {rec.get('HoTen')} vào lớp {lop}"))


def nguoi_ky_nhan() -> str:
    """Người ký nhận trên phiếu: họ tên tài khoản đang thao tác (vd Lê Thị Hương Quỳnh)."""
    return ui.current_user() if ui.logged_in() else ""


@ui.dialog("Thu hồ sơ", width="large")
def thu_ho_so_dialog(rec: dict):
    ngay, docs = services.doc_ho_so(rec.get("HoSoDaNop"))
    can = services.giay_to_cua_hs(rec)
    khoi = rec.get("KhoiPH") or rec.get("Khoi") or "—"
    if services.la_hs_cu(rec):
        st.info(f"**{rec.get('HoTen')}** là học sinh cũ (lên lớp) — không phải nộp lại giấy tờ. "
                "Vẫn ghi nhận được giấy tờ nộp thêm nếu có.", icon=":material/info:")
    elif can:
        st.markdown(f"**{rec.get('HoTen')}** · khối **{khoi}** cần nộp **{len(can)}** giấy tờ. "
                    "Tích giấy tờ đã nhận và chọn **bản gốc / bản sao**.")
    else:
        st.warning(f"Chưa có danh sách giấy tờ cho khối {khoi} — hiện tất cả giấy tờ.",
                   icon=":material/info:")
    tat_ca = st.toggle("Hiện thêm giấy tờ ngoài danh sách của khối", value=not can,
                       key=f"hs_all_{rec['id']}")
    ds = can + [g for g in docs if g not in can]  # giấy tờ đã nộp ngoài danh sách vẫn giữ
    if tat_ca:
        ds += [g for g in GIAY_TO_NHAP_HOC if g not in ds]
    chon: dict[str, str] = {}
    p = f"hs_{rec['id']}_{S.nh_v}"
    with st.container(border=True, height=min(520, 54 * len(ds) + 20)):
        for i, g in enumerate(ds):
            c1, c2 = st.columns([3.2, 1.3], vertical_alignment="center")
            nhan = c1.checkbox(g + ("" if g in can else "  ·  ngoài danh sách"), value=g in docs,
                               key=f"{p}_c{i}")
            ban = c2.segmented_control("Bản", ["Bản gốc", "Bản sao"],
                                       default=docs.get(g, "Bản gốc"), required=True,
                                       key=f"{p}_b{i}", label_visibility="collapsed",
                                       disabled=not nhan)
            if nhan:
                chon[g] = ban or "Bản gốc"
    thieu = [g for g in can if g not in chon]
    so_da = sum(g in chon for g in can)
    if can and not thieu:
        st.success(f"Đã nhận **{so_da}/{len(can)}** giấy tờ — **đầy đủ**.",
                   icon=":material/check_circle:")
    else:
        st.caption(f"Đã nhận **{so_da}/{len(can)}** giấy tờ phải nộp" if can else
                   f"Đã nhận **{len(chon)}** giấy tờ")
        if thieu:
            st.caption(f"Còn thiếu {len(thieu)}: " + "; ".join(thieu))
    # Tình trạng hồ sơ: tuyển sinh chọn giấy tờ cần bổ sung, hoặc xác nhận đã thu đủ
    tt0, bs0, han0 = services.doc_bo_sung(rec.get("HoSoDaNop"))
    if can and not thieu:  # tick đủ giấy tờ phải nộp (vd 5/5) -> tự là Đã thu đủ
        du = True
    else:
        tinh = st.segmented_control(
            "Tình trạng hồ sơ", ["Cần bổ sung", "Đã thu đủ"], required=True, key=f"{p}_tt",
            default="Đã thu đủ" if tt0 == "du" or (not tt0 and not thieu) else "Cần bổ sung",
            help="Đã thu đủ: xác nhận không cần nộp thêm dù chưa tick đủ (vd em được miễn)")
        du = tinh == "Đã thu đủ"
    bo_sung: list[str] = []
    if can and not thieu:
        pass  # đã báo "đầy đủ" ở trên
    elif du:
        st.caption(":material/check_circle: Phiếu ký nhận **không có mục hồ sơ cần bổ sung**"
                   + (f" (dù còn {len(thieu)} giấy tờ của khối chưa tick đã nhận)." if thieu
                      else "."))
    else:
        # gợi ý = giấy tờ của khối còn thiếu (+ giấy tờ đã chọn bổ sung lần trước); tick chọn
        goi_y = list(dict.fromkeys([*thieu, *[g for g in bs0 if g not in chon]]))
        da_chon = set(bs0) if tt0 == "bo_sung" else set(thieu)
        kb = f"{p}_bs_{abs(hash(tuple(goi_y)))}"
        st.markdown(f"**Hồ sơ cần bổ sung** · tick giấy tờ phụ huynh phải nộp bổ sung "
                    f"({len(goi_y)} giấy tờ còn thiếu)")
        if goi_y:
            with st.container(border=True, key=f"{p}_bs_box"):
                h = st.container(horizontal=True, gap="small")
                if h.button("Chọn tất cả", key=f"{kb}_all", type="tertiary",
                            icon=":material/select_all:"):
                    for i in range(len(goi_y)):
                        S[f"{kb}_{i}"] = True
                if h.button("Bỏ chọn", key=f"{kb}_none", type="tertiary",
                            icon=":material/deselect:"):
                    for i in range(len(goi_y)):
                        S[f"{kb}_{i}"] = False
                cols = st.columns(2)
                for i, g in enumerate(goi_y):
                    S.setdefault(f"{kb}_{i}", g in da_chon)
                    if cols[i % 2].checkbox(g + ("" if g in can else "  ·  ngoài danh sách"),
                                            key=f"{kb}_{i}"):
                        bo_sung.append(g)
        else:
            st.caption("Đã nhận đủ giấy tờ của khối — không còn giấy tờ gợi ý cần bổ sung.")
        them = st.multiselect(
            "Giấy tờ khác cần bổ sung (không bắt buộc)",
            [g for g in GIAY_TO_NHAP_HOC if g not in chon and g not in goi_y],
            accept_new_options=True, key=f"{kb}_them",
            placeholder="Chọn hoặc gõ tên giấy tờ khác rồi Enter")
        bo_sung += [g for g in them if g not in bo_sung]
    c1, c2, c3 = st.columns(3)
    ngay = c1.date_input("Ngày nộp", date.today(), format="DD/MM/YYYY", key=f"{p}_ngay",
                         help="Mặc định hôm nay — ngày in trên phiếu ký nhận")
    han = c2.date_input("Bổ sung trước ngày", han0 or date.today() + timedelta(days=20),
                        format="DD/MM/YYYY", key=f"{p}_han", disabled=du or not bo_sung)
    nguoi = nguoi_ky_nhan()
    if nguoi:  # người ký nhận = tài khoản đang thao tác (không sửa tay)
        c3.text_input("Người nhận hồ sơ", nguoi, disabled=True,
                      key=f"{p}_nguoi_{abs(hash(nguoi))}",
                      help="Tên tài khoản đang đăng nhập — in ở mục Đơn vị nhận hồ sơ trên phiếu")
    else:  # app chưa dùng tài khoản: nhập tay
        nguoi = c3.text_input("Người nhận hồ sơ", key=f"{p}_nguoi",
                              placeholder="Họ tên người nhận hồ sơ")
    b1, b2 = st.columns(2)
    luu_in = b1.button("Lưu & in bảng ký nhận", type="primary", icon=":material/print:",
                       width="stretch")
    luu = b2.button("Chỉ lưu", icon=":material/check:", width="stretch")
    if luu or luu_in:
        upd = {"HoSoDaNop": services.ghi_ho_so(ngay, chon, bo_sung, han, du)
               if chon or du or bo_sung else "",
               "NgayNhanHoSo": ngay, "NguoiNhanHoSo": nguoi}
        if not rec.get("TinhTrangHS"):
            upd["TinhTrangHS"] = "Đang nhập hồ sơ"
        res = ui.mutate(services.cap_nhat_nhap_hoc, storage, rec["id"], upd,
                        success=f"Đã lưu {len(chon)} giấy tờ của {rec.get('HoTen')}")
        if res is not None:
            if luu_in:
                S["_in_bien_nhan"] = dict(rec=rec, da_nhan=chon, thieu=bo_sung, han=han,
                                          nguoi=nguoi, ngay=ngay)
            done(res)


@ui.dialog("Bảng ký nhận hồ sơ học sinh", width="large")
def bien_nhan_dialog(info: dict):
    import streamlit.components.v1 as components

    page = bien_nhan.html(info["rec"], info["da_nhan"], info["thieu"], info.get("han"),
                          info.get("nguoi", ""), nam_hoc, info.get("ngay"))
    st.caption("Bấm **In bảng ký nhận** trong khung dưới (chọn máy in, hoặc *Lưu dưới dạng "
               "PDF*).")
    components.html(page, height=980, scrolling=True)
    st.download_button("Tải file (HTML) để in sau", page.encode("utf-8"),
                       file_name=f"KyNhanHoSo_{info['rec'].get('HoTen', '')}.html",
                       mime="text/html", icon=":material/download:", on_click="ignore")


def in_bien_nhan(rec: dict):
    """Mở bảng ký nhận theo giấy tờ đã lưu của hồ sơ (in lại)."""
    can, da, thieu = services.tien_do_giay_to(rec)
    ngay, _ = services.doc_ho_so(rec.get("HoSoDaNop"))
    han = services.doc_bo_sung(rec.get("HoSoDaNop"))[2]
    bien_nhan_dialog(dict(rec=rec, da_nhan=da, thieu=thieu,
                          han=han or date.today() + timedelta(days=20),
                          nguoi=nguoi_ky_nhan() or rec.get("NguoiNhanHoSo") or "",
                          ngay=ngay))


def _num(v):
    try:
        return None if v is None or pd.isna(v) or v == "" else float(v)
    except (TypeError, ValueError):
        return None


@ui.dialog("Thanh toán học phí")
def hoc_phi_dialog(rec: dict):
    st.markdown(f"**{rec.get('HoTen')}**")
    kw = {"min_value": 0.0, "step": 100000.0, "format": "%.0f"}
    c1, c2 = st.columns(2)
    phai = c1.number_input("Số tiền PHHS thanh toán (đ)", value=_num(rec.get("SoTienThanhToan")),
                           **kw)
    thu = c2.number_input("Tổng số tiền đã thu (đ)", value=_num(rec.get("TongDaThu")), **kw)
    goi_y = max((phai or 0) - (thu or 0), 0) if phai is not None and thu is not None else None
    con = c1.number_input("Số tiền còn lại (đ)",
                          value=goi_y if goi_y is not None else _num(rec.get("SoTienConLai")),
                          **kw, help="Tự tính = PHHS thanh toán − đã thu (có thể sửa)")
    ngay = c2.date_input("Ngày đóng", ui._to_date(rec.get("NgayDongPhi")) or date.today(),
                         format="DD/MM/YYYY")
    nguoi = st.text_input("Kế toán xác nhận", rec.get("KeToanXacNhan") or ui.current_user())
    de_xuat = services.tinh_trang_sau_hoc_phi(rec, con, phai)
    ds_tt = list(TINH_TRANG_HS) + ([de_xuat] if de_xuat not in TINH_TRANG_HS else [])
    tt = st.selectbox("Tình trạng hồ sơ", ds_tt, index=ds_tt.index(de_xuat),
                      help="Tự đề xuất theo số tiền còn lại. Em đã chính thức nhập học giữ "
                           "nguyên tình trạng (đóng nốt học phí không đưa em về Hoàn tất thủ tục).")
    if st.button("Lưu thanh toán", type="primary", icon=":material/payments:", width="stretch"):
        done(ui.mutate(services.cap_nhat_nhap_hoc, storage, rec["id"],
                       {"SoTienThanhToan": phai, "TongDaThu": thu, "SoTienConLai": con,
                        "NgayDongPhi": ngay, "KeToanXacNhan": nguoi, "TinhTrangHS": tt},
                       success=f"Đã lưu học phí của {rec.get('HoTen')}"))


def _xac_nhan(rec: dict):
    done(ui.mutate(services.xac_nhan_nhap_hoc, storage, rec["id"], ui.current_user(),
                   success=f"{rec.get('HoTen') or 'Học sinh'} đã chính thức nhập học"))


@ui.dialog("Xác nhận nhập học")
def nhap_hoc_dialog(rec: dict):
    """Bước cuối của Hoàn tất thủ tục: kiểm lại học phí + giấy tờ rồi chuyển em sang danh sách
    Chính thức nhập học. Còn thiếu vẫn cho nhập học (vd bổ sung giấy tờ sau) nhưng nói rõ."""
    st.markdown(f"**{rec.get('HoTen')}** · Khối {rec.get('KhoiPH') or rec.get('Khoi') or '—'}")
    thieu = services.con_thieu(rec)
    tt_hp, _ = services.hoc_phi(rec)
    can, da, con = services.tien_do_giay_to(rec)
    st.html('<ul class="tp-kiem">'
            + f'<li class="{"ok" if tt_hp == "du" else "no"}">Học phí: '
            + {"du": "đã đóng đủ", "con": "đang đóng", "chua": "chưa thanh toán"}[tt_hp]
            + '</li>'
            + f'<li class="{"no" if con else "ok"}">Giấy tờ: '
            + (f"còn thiếu {len(con)}" if con else "đã thu đủ" if can else "không phải nộp")
            + '</li></ul>')
    if thieu:
        st.warning("Chưa hoàn tất thủ tục: " + "; ".join(thieu) + ". Vẫn nhập học được (vd phụ "
                   "huynh bổ sung sau) — em sẽ sang **Chính thức nhập học**, phần còn thiếu vẫn "
                   "theo dõi ở bộ lọc Giấy tờ / Thanh toán học phí.", icon=":material/warning:")
    else:
        st.success("Đã hoàn tất thủ tục.", icon=":material/check_circle:")
    st.caption("Tình trạng hồ sơ → **Đã nhập học**; Data tuyển sinh của em → bước **Nhập học**.")
    if st.button("Vẫn nhập học" if thieu else "Xác nhận chính thức nhập học", type="primary",
                 icon=":material/how_to_reg:", width="stretch", key=f"nh_ok_{rec['id']}"):
        _xac_nhan(rec)


@ui.dialog("Đăng ký xe đưa đón")
def xe_dialog(rec: dict):
    st.markdown(f"**{rec.get('HoTen')}**")
    tuyen = sorted({x for x in ui.df(NHAP_HOC)["DangKyXe"] if x})
    cur = rec.get("DangKyXe") or None
    opts = tuyen + ([cur] if cur and cur not in tuyen else [])
    xe = st.selectbox("Tuyến xe", opts, index=opts.index(cur) if cur else None,
                      accept_new_options=True, placeholder="Chọn tuyến hoặc gõ tuyến mới")
    diem = st.text_input("Điểm đón trả", rec.get("DiemDonTra") or "",
                         placeholder="Vd: Chợ Mới Long Thành")
    c1, c2 = st.columns(2)
    if c1.button("Lưu đăng ký xe", type="primary", icon=":material/directions_bus:", width="stretch",
                 disabled=not xe):
        done(ui.mutate(services.cap_nhat_nhap_hoc, storage, rec["id"],
                       {"DangKyXe": xe, "DiemDonTra": diem},
                       success=f"Đã đăng ký xe {xe} cho {rec.get('HoTen')}"))
    if cur and c2.button("Hủy đăng ký xe", width="stretch"):
        done(ui.mutate(services.cap_nhat_nhap_hoc, storage, rec["id"],
                       {"DangKyXe": "", "DiemDonTra": ""}, success="Đã hủy đăng ký xe"))


@ui.dialog("Rút hồ sơ")
def rut_dialog(rec: dict):
    st.markdown(f"Rút hồ sơ của **{rec.get('HoTen')}**?")
    st.caption("Hồ sơ được giữ lại với tình trạng *Rút hồ sơ*; Data tuyển sinh cũng chuyển sang "
               "Rút hồ sơ; em được bỏ khỏi phòng nội trú (nếu có). Lý do được ghi vào Ghi chú.")
    ly_do = st.text_area("Lý do", placeholder="Vd: chuyển trường gần nhà")
    c1, c2 = st.columns(2)
    if c1.button("Rút hồ sơ", type="primary", icon=":material/person_remove:", width="stretch"):
        done(ui.mutate(services.rut_ho_so_nhap_hoc, storage, rec, ly_do.strip(),
                       ui.current_user(), success=f"Đã rút hồ sơ {rec.get('HoTen')}"))
    if c2.button("Quay lại", width="stretch"):
        st.rerun()


@ui.dialog("Xóa hồ sơ nhập học")
def delete_dialog(rec: dict):
    if not ui.duoc_xoa(ui.XOA_NH):
        st.error("Chỉ **Quản trị / Giáo vụ** được xóa hồ sơ. Học sinh nghỉ: dùng **Rút hồ sơ**.",
                 icon=":material/lock:")
        return
    st.write(f"Xóa vĩnh viễn hồ sơ của **{rec.get('HoTen')}**?")
    st.caption("Không thể hoàn tác.")
    c1, c2 = st.columns(2)
    if c1.button("Xóa vĩnh viễn", type="primary", icon=":material/delete:", width="stretch"):
        if ui.mutate(storage.delete_item, NHAP_HOC.name, rec["id"], success="Đã xóa hồ sơ") \
                is not None:
            back_to_list()
            st.rerun()
    if c2.button("Giữ lại", width="stretch"):
        st.rerun()


# ================================================================== chi tiết
ADDRESS = [
    ("Chỗ ở hiện nay", ["ChoO_SoNha", "ChoO_KhuDanCu", "ChoO_Tinh", "ChoO_Xa"]),
    ("Hộ khẩu thường trú", ["HK_SoNha", "HK_KhuDanCu", "HK_Tinh", "HK_Xa"]),
    ("Nơi sinh", ["NoiSinh_ThongTin", "NoiSinh_Tinh", "NoiSinh_Xa"]),
    ("Quê quán", ["QueQuan_ThongTin", "QueQuan_Tinh", "QueQuan_Xa"]),
    ("Nơi khai sinh", ["NoiKS_Tinh", "NoiKS_Xa"]),
]
T_HS, T_CHAME = "Thông tin học sinh", "Cha mẹ / NGH"
TABS = [(T_HS, (G_CHUNG,)), (G_DIACHI, (G_DIACHI,)), (G_GIAYTO, (G_GIAYTO,)),
        (T_CHAME, (G_GIADINH, G_LIENLAC)), (G_HOCTAP, (G_HOCTAP,)),
        (G_KHANCAP, (G_KHANCAP,)), (G_NGANHANG, (G_NGANHANG,)), (G_MON, (G_MON,)),
        (G_HOCPHI, (G_HOCPHI,))]
TRUONG = ("TruongCu_Tinh", "TruongCu_PhuongXa", "TruongCu")
SHORT = lambda keys: {k: F(k).label.split(" - ")[-1] for k in keys}  # noqa: E731


def render_tab(name: str, groups: tuple, rec: dict, prefix: str) -> dict:
    form = ui.record_form
    v = {}
    if name == T_HS:
        skip = set(TRUONG) | {"LopCu"}
        v.update(form([f for f in NHAP_HOC.fields if f.group == G_CHUNG and f.key not in skip],
                      rec, prefix, 3))
        v.update(form([F("GhiChu")], rec, prefix, 1))
    elif name == G_DIACHI:
        for i, (title_g, keys) in enumerate(ADDRESS):
            if i:
                st.divider()
            st.markdown(f"**{title_g}**")
            fs = [replace(F(k), label=F(k).label.split(" - ")[-1]) for k in keys]
            v.update(form(fs, rec, prefix, 4))
        st.caption("Chọn Tỉnh/Tp trước để hiện danh sách Xã/Phường tương ứng.")
    elif name == G_GIAYTO:
        v.update(form([F(k) for k in ("CanCuoc", "NgayCapCanCuoc", "NoiCapCanCuoc", "MaBHYT",
                                      "DienChinhSach", "KhuyetTat", "NoiTruBanTru",
                                      "NgayVaoNoiTru")],
                      rec, prefix, 3))
        st.markdown("**Đối tượng**")
        v.update(form([F(k) for k in ("CanNgheo", "DoanVien", "DoiVien")], rec, prefix, 3))
    elif name == T_CHAME:
        for who, keys in [
                ("Cha", ["TenCha", "NamSinhCha", "NgheNghiepCha", "CanCuocCha", "DienThoaiBo",
                         "EmailCha", "DonViCongTacCha"]),
                ("Mẹ", ["TenMe", "NamSinhMe", "NgheNghiepMe", "CanCuocMe", "DienThoaiMe",
                        "EmailMe", "DonViCongTacMe"]),
                ("Người giám hộ", ["NguoiGiamHo", "NamSinhNGH", "NgheNghiepNGH", "CanCuocNGH",
                                   "DienThoaiNGH", "EmailNGH"]),
                ("Liên lạc", ["DienThoaiSLL", "EmailSLL", "DienThoaiHS"])]:
            st.markdown(f"**{who}**")
            v.update(form([F(k) for k in keys], rec, prefix, 4))
    elif name == G_HOCTAP:
        st.markdown("**Trường cũ**")
        v.update(form([F(k) for k in (*TRUONG, "LopCu")], rec, prefix, 4, SHORT(TRUONG)))
        for dot in ("1", "2"):
            st.divider()
            st.markdown(f"**Kết quả {dot}**")
            v.update(form([F(f"HocLuc{dot}"), F(f"HanhKiem{dot}")], rec, prefix, 4))
            v.update(form([F(f"{k}{dot}") for k, _ in MON_HOC], rec, prefix, 5,
                          {f"{k}{dot}": ten for k, ten in MON_HOC}))
    elif name == G_KHANCAP:
        v.update(form([f for f in NHAP_HOC.fields if f.group == G_KHANCAP], rec, prefix, 3,
                      SHORT(["KhanCap_Ten", "KhanCap_SDT", "KhanCap_QuanHe"])))
    elif name in (G_NGANHANG, G_MON):
        if name == G_NGANHANG:
            st.caption("Tài khoản nhận hoàn phí (khi rút hồ sơ).")
        else:
            st.caption("Tổ hợp môn lựa chọn (THPT), theo thứ tự ưu tiên.")
        v.update(form([f for f in NHAP_HOC.fields if f.group == name], rec, prefix, 3))
    else:  # Hồ sơ & học phí
        ngay, docs = services.doc_ho_so(rec.get("HoSoDaNop"))
        can, _, thieu = services.tien_do_giay_to(rec)
        tt_bs, _, han_bs = services.doc_bo_sung(rec.get("HoSoDaNop"))
        c1, c2 = st.columns([2, 1])
        with c1:
            khoi = rec.get("KhoiPH") or rec.get("Khoi") or "—"
            n_da = sum(g in docs for g in can)
            st.markdown(f"**Giấy tờ cần nộp — khối {khoi}**" + (
                f" · đã nộp {n_da}/{len(can)}" if can else
                " · học sinh cũ, không phải nộp lại" if services.la_hs_cu(rec) else ""))
            if tt_bs == "du":
                st.badge("Đã thu đủ — không cần bổ sung", icon=":material/check_circle:",
                         color="green")
            elif thieu:
                st.badge(f"Cần bổ sung {len(thieu)} giấy tờ"
                         + (f" · hạn {han_bs:%d/%m/%Y}" if han_bs else ""),
                         icon=":material/pending_actions:", color="red")
            if can:
                st.progress(n_da / len(can))
                st.markdown("  \n".join(
                    f":green[:material/check_circle:] {g} — *{docs[g]}*" if g in docs
                    else f":red[:material/radio_button_unchecked:] {g} — :red[cần bổ sung]"
                    if g in thieu else
                    f":gray[:material/remove_circle_outline:] {g} — :gray[không cần bổ sung]"
                    for g in can))
                ngoai = [g for g in thieu if g not in can]
                if ngoai:
                    st.caption("Cần bổ sung thêm: " + "; ".join(ngoai))
            khac = [g for g in docs if g not in can]
            if khac:
                st.caption("Nộp thêm: " + "; ".join(f"{g} ({docs[g]})" for g in khac))
            if not can and not docs:
                st.caption("Chưa ghi nhận giấy tờ nào — bấm **Thu hồ sơ** bên dưới.")
        c2.markdown("**Ngày nộp**")
        c2.markdown(ui.fmt_date(ngay or rec.get("NgayNhanHoSo")))
        st.divider()
        st.markdown("**Học phí**")
        v.update(form([F(k) for k in ("SoTienThanhToan", "TongDaThu",
                                      "SoTienConLai", "NgayDongPhi", "KeToanXacNhan")],
                      rec, prefix, 3))
        st.markdown("**Xe đưa đón**")
        if noi_tru(rec):
            v.update(form([F("DangKyXe"), F("DiemDonTra")], rec, prefix, 2))
        else:
            st.caption("Chỉ học sinh nội trú mới đăng ký xe đưa đón.")
    return v


@ui.dialog("Nhóm môn (tổ hợp môn lựa chọn)")
def mon_dialog(rec: dict):
    st.markdown(f"**{rec.get('HoTen')}** · Khối {rec.get('KhoiPH') or '—'}")
    vals = ui.record_form([F(k) for k in ("LuaChon1", "LuaChon2", "LuaChon3")], rec,
                          f"mon_{rec['id']}", 1)
    if st.button("Lưu nhóm môn", type="primary", icon=":material/check:", width="stretch"):
        done(ui.mutate(services.cap_nhat_nhap_hoc, storage, rec["id"], vals,
                       success=f"Đã lưu nhóm môn của {rec.get('HoTen')}"))


# ================================================================== giao diện (như app cũ)
@ui.dialog("Chuyển chế độ nội trú / bán trú")
def che_do_dialog(rec: dict):
    cu = str(rec.get("NoiTruBanTru") or "")
    nhom = "Nội trú" if cu.startswith("Nội trú") else "Bán trú" if cu.startswith("Bán trú") else ""
    st.markdown(f"**{rec.get('HoTen')}** · {rec.get('LopHoc') or 'Khối ' + str(rec.get('Khoi') or '—')}"
                f" · đang là **{cu or 'chưa ghi chế độ'}**")
    lua_chon = [x for x in ("Nội trú", "Bán trú") if x != nhom]
    if len(lua_chon) == 1:
        moi = lua_chon[0]
        st.markdown(f"Chuyển sang **{moi}**")
    else:
        moi = st.segmented_control("Chuyển sang", lua_chon, key=f"cd_moi_{rec['id']}")
        if moi is None:
            return
    hau_qua = [f"Hồ sơ nhập học: **N.trú, B.trú** = **{moi}**"]
    if rec.get("TuyenSinhID"):
        hau_qua.append("Data tuyển sinh: **Chế độ** đổi theo")
    if moi == "Bán trú" and nhom == "Nội trú":
        hau_qua.append("Nội trú: em được **bỏ khỏi phòng** và không còn trong danh sách nhận xét")
        if rec.get("DangKyXe"):
            hau_qua.append(f"Đăng ký xe hiện có ({rec.get('DangKyXe')}) giữ nguyên — xem lại nếu "
                           "cần")
    if moi == "Nội trú":
        hau_qua.append("Nội trú: em hiện ở mục **chưa xếp phòng** để Tổ trưởng xếp phòng")
    st.warning("Sau khi xác nhận:\n\n" + "\n".join(f"- {x}" for x in hau_qua),
               icon=":material/swap_horiz:")
    ok = st.checkbox(f"Tôi xác nhận chuyển {rec.get('HoTen')} sang {moi}",
                     key=f"cd_ok_{rec['id']}")
    c1, c2 = st.columns(2)
    if c1.button("Hủy", width="stretch", key=f"cd_huy_{rec['id']}"):
        st.rerun()
    if c2.button("Xác nhận chuyển", type="primary", icon=":material/check:", width="stretch",
                 disabled=not ok, key=f"cd_go_{rec['id']}"):
        done(ui.mutate(services.cap_nhat_nhap_hoc, storage, rec["id"], {"NoiTruBanTru": moi},
                       success=f"Đã chuyển {rec.get('HoTen')} sang {moi}"))


def card(r: dict, selected: bool):
    """Thẻ học sinh ở cột trái: thông tin + nút thao tác nhanh."""
    rid = r["id"]
    with ui.card_box(rid, selected):
        menu = ui.card_head(r["HoTen"] or "(Chưa có tên)", rid, open_record)
        lop = f'Lớp <b>{escape(r["LopHoc"])}</b>' if r["LopHoc"] else '<span class="red">Chưa xếp lớp</span>'
        tt = r["TinhTrangHS"]
        can, da, thieu = services.tien_do_giay_to(r)
        tt_bs = services.doc_bo_sung(r["HoSoDaNop"])[0]
        # số giấy tờ đã nhận / số giấy tờ khối phải nộp (mục Giấy tờ cần thu), vd 5/5 = đủ
        so_da = sum(g in da for g in can)
        if not can:
            gt = ""
        elif not thieu:
            gt = f' · Giấy tờ <b>{so_da}/{len(can)} đủ</b>' if tt_bs != "du" or so_da == len(can) \
                else ' · Giấy tờ <b>đã thu đủ</b>'
        else:
            gt = f' · Giấy tờ <b class="red">{so_da}/{len(can)}</b>'

        xe = (f' · <span class="ms" aria-label="Xe đưa đón">directions_bus</span> '
              f'{escape(r["DangKyXe"])}' if noi_tru(r) and r["DangKyXe"] else "")
        thu_tuc = r.get("Nhom") == services.NHOM_THU_TUC and tt not in services.NGHI
        # em đã chính thức (bấm Nhập học ở Data tuyển sinh trước 2.32.0) mà tình trạng còn ghi
        # bước thủ tục: nhãn hiện "Đã nhập học" cho khỏi rối (dữ liệu giữ nguyên)
        nhan = services.DA_NHAP_HOC if not thu_tuc and tt in services.THU_TUC else tt
        tt_hp, con = services.hoc_phi(r)
        hp = {"du": " · Học phí <b>đã đủ</b>",
              "con": ' · Học phí <b class="red">còn '
                     + (f"{con:,.0f} đ".replace(",", ".") if con else "thiếu") + "</b>",
              "chua": ' · Học phí <b class="red">chưa đóng</b>' if thu_tuc else ""}[tt_hp]
        st.html(
            f'<p class="tp-card">Khối <b>{escape(r["KhoiPH"] or "—")}</b> · '
            f'{escape(r["NoiTruBanTru"] or "—")} · {lop}<br>'
            + (ui.pill(nhan, TT_HEX.get(nhan, ui.TOKENS["text_3"])) + " &nbsp;" if nhan else "")
            + f'<span class="k">{escape(r["DienThoaiSLL"] or "—")}{gt}{hp}{xe}</span></p>')
        if thu_tuc:  # Hoàn tất thủ tục: học phí · thu hồ sơ · nhập học ngay trên thẻ
            xong = not services.con_thieu(r)
            # 2 nút trên một hàng khi thẻ đủ rộng, tự xuống hàng (không cắt chữ) khi thẻ hẹp
            hang = st.container(horizontal=True, gap="small", key=f"nh_ttbtn_{rid}")
            c1 = c2 = hang
            if c1.button("Thanh toán học phí", key=f"nhanh_hp_{rid}", width="stretch",
                         icon=":material/check_circle:" if tt_hp == "du" else ":material/payments:",
                         help="Đã đóng đủ — bấm để xem / sửa" if tt_hp == "du"
                         else "Nhập số tiền phụ huynh đã đóng"):
                hoc_phi_dialog(r)
            if c2.button("Thu hồ sơ", key=f"nhanh_hs_{rid}", width="stretch",
                         icon=":material/check_circle:" if not thieu else ":material/folder_open:",
                         help="Tick giấy tờ phụ huynh đã nộp"):
                thu_ho_so_dialog(r)
            if st.button("Xác nhận chính thức nhập học", key=f"nhanh_nhap_{rid}", type="primary",
                         icon=":material/how_to_reg:", width="stretch",
                         help="Chuyển em sang Chính thức nhập học" + (
                             "" if xong else " (còn thiếu thủ tục — sẽ hỏi lại)")):
                nhap_hoc_dialog(r)
        elif not r["LopHoc"] and tt not in ("Rút hồ sơ", "Không học tiếp") and st.button(
                "Xếp lớp", key=f"nhanh_lop_{rid}", icon=":material/school:",
                help="Chọn lớp cho em — không cần mở menu ⋯"):
            xep_lop_dialog(r)
        with menu:
            # lưới 2 cột dạng ô: gọn, không phải cuộn (thao tác thường dùng trước, rút / xóa sau)
            khoi = int(r["Khoi"]) if str(r["Khoi"]).isdigit() else 0
            o = [("Mở hồ sơ", ":material/open_in_new:", "mo", None),
                 ("Xếp lớp", ":material/school:", "lop", xep_lop_dialog)]
            if noi_tru(r):
                o.append(("Đăng ký xe", ":material/directions_bus:", "xe", xe_dialog))
            if khoi >= 10:
                o.append(("Nhóm môn", ":material/menu_book:", "mon", mon_dialog))
            o.append(("Chế độ", ":material/swap_horiz:", "cd", che_do_dialog))
            nguy = []
            if tt != "Rút hồ sơ":
                nguy.append(("Rút hồ sơ…", ":material/block:", "rut", rut_dialog))
            if ui.duoc_xoa(ui.XOA_NH):
                nguy.append(("Xóa hồ sơ…", ":material/delete:", "xoa", delete_dialog))
            for nhom in (o, nguy):
                for i in range(0, len(nhom), 2):
                    cot = st.columns(2, gap="small")
                    for c, (nhan, icon, k, dlg) in zip(cot, nhom[i:i + 2]):
                        if dlg is None:
                            c.button(nhan, key=f"{k}_{rid}", width="stretch", icon=icon,
                                     on_click=open_record, args=(rid,))
                        elif c.button(nhan, key=f"{k}_{rid}", width="stretch", icon=icon):
                            dlg(r)

def filters() -> pd.DataFrame:
    # thanh lọc gọn: tìm kiếm nổi bật · Bộ lọc (thu gọn) · kiểu hiển thị Thẻ / Bảng
    for k, v in (("nh_khoi", "Tất cả"), ("nh_lop", "Tất cả"), ("nh_tt", DANG_HOC),
                 ("nh_gt", "Tất cả")):
        S.setdefault(k, v)
    S.setdefault("nh_nhom", services.NHOM_THU_TUC)
    if qp.get("gt") in GT_LOC:  # mở từ "Việc cần làm" ở Tổng quan: lọc sẵn (cả hai danh sách)
        S["nh_gt"] = qp["gt"]
        S["nh_nhom"] = TAT_CA
        del qp["gt"]
    if qp.get("loc") == "thieu_tin":
        S["nh_thieu_tin"] = True
        S["nh_nhom"] = TAT_CA
        del qp["loc"]
    if qp.get("ds") in ("thu_tuc", "chinh_thuc"):
        S["nh_nhom"] = NHOM[0] if qp["ds"] == "thu_tuc" else NHOM[1]
        del qp["ds"]
    con_hoc = nh[~nh["TinhTrangHS"].isin(services.NGHI)]
    dem = {g: int((con_hoc["Nhom"] == g).sum()) for g in NHOM[:2]}
    dem[TAT_CA] = len(con_hoc)
    nhom = st.segmented_control(
        "Danh sách", NHOM, key="nh_nhom", required=True, label_visibility="collapsed",
        format_func=lambda g: f"{g} · {dem[g]}",
        help="Hoàn tất thủ tục: đã nộp hồ sơ, đang thanh toán học phí / thu giấy tờ, chưa bấm "
             "Nhập học · Chính thức nhập học: đã bấm Nhập học (và học sinh cũ lên lớp)")
    top = st.container(horizontal=True, vertical_alignment="center", gap="small", key="nh_loc")
    q = top.text_input("Tìm kiếm", icon=":material/search:", key="nh_q", width="stretch",
                       label_visibility="collapsed",
                       placeholder="Tìm theo tên học sinh, mã học sinh, SĐT, tên cha mẹ / NGH")
    n_loc = (S["nh_khoi"] != "Tất cả") + (S["nh_lop"] != "Tất cả") + (S["nh_tt"] != DANG_HOC) \
        + (S["nh_gt"] != "Tất cả")
    with top.popover("Bộ lọc" + (f" · {n_loc}" if n_loc else ""), icon=":material/tune:",
                     type="primary" if n_loc else "secondary"):
        khois = sorted({x for x in nh["KhoiPH"] if x},
                       key=lambda s: (int(s.split("-")[0]) if s.split("-")[0].isdigit() else 99,
                                      s))
        khoi = st.selectbox("Khối", ["Tất cả", *khois], key="nh_khoi")
        lops = sorted(x for x in nh["LopHoc"].unique() if x)
        lop = st.selectbox("Lớp", ["Tất cả", "Chưa xếp lớp", *lops], key="nh_lop")
        tt = st.selectbox("Trạng thái", [DANG_HOC, "Tất cả", *TINH_TRANG_HS], key="nh_tt",
                          help=f"{DANG_HOC}: bỏ học sinh đã rút hồ sơ / không học tiếp")
        gt_loc = st.selectbox("Giấy tờ", ["Tất cả", *GT_LOC], key="nh_gt",
                              help=f"Còn thiếu: chưa nộp đủ giấy tờ của khối · Sắp đến hạn: hạn bổ "
                                   f"sung trong {services.SAP_HAN_NGAY} ngày tới · Quá hạn: đã qua "
                                   "hạn bổ sung mà vẫn thiếu")
    top.segmented_control("Hiển thị", ["Thẻ", "Bảng"], key="nh_kieu", required=True,
                          default="Thẻ", label_visibility="collapsed",
                          help="Thẻ: xem nhanh từng em · Bảng: sắp xếp theo cột, chọn nhiều dòng")
    goc = nh if nhom == TAT_CA else nh[nh["Nhom"] == nhom]
    dang_hoc = goc[~goc["TinhTrangHS"].isin(["Rút hồ sơ", "Không học tiếp"])]
    view = dang_hoc if tt == DANG_HOC else goc if tt == "Tất cả" else goc[goc["TinhTrangHS"] == tt]
    if khoi != "Tất cả":
        view = view[view["KhoiPH"] == khoi]
    if gt_loc != "Tất cả":
        tinh = view.apply(lambda r: services.tinh_trang_bo_sung(r.to_dict()), axis=1) \
            if len(view) else pd.Series(dtype=str)
        # "Còn thiếu" gồm cả em sắp / quá hạn (đều là còn thiếu giấy tờ)
        view = view[tinh != ""] if gt_loc == services.BS_THIEU else view[tinh == gt_loc]
    if lop == "Chưa xếp lớp":
        view = view[view["LopHoc"] == ""]
    elif lop != "Tất cả":
        view = view[view["LopHoc"] == lop]
    if q.strip():
        view, chinh_xac = services.tim_ho_so(
            view, q, ("HoTen", "TenCha", "TenMe", "NguoiGiamHo", "KhanCap_Ten"), ("MaHocSinh",),
            ("DienThoaiSLL", "DienThoaiBo", "DienThoaiMe", "DienThoaiNGH"))
        if not chinh_xac:
            st.caption(f"Không có tên nào đúng “{q.strip()}” — đang hiện {len(view)} kết quả "
                       "gần giống. Kiểm tra lại dấu / chính tả.")
    if S.get("nh_thieu_tin"):
        view = view[services.ho_so_thieu_tin(view)]
        ui.chip_loc("Hồ sơ còn thiếu thông tin (mức hoàn thiện dưới 100%)", "nh_thieu_tin",
                    lambda: S.update(nh_thieu_tin=False), len(view))
    S["_nh_filter"] = (nhom, khoi, lop, tt, gt_loc, q, bool(S.get("nh_thieu_tin")))
    S["_nh_goc_rong"] = nhom if goc.empty else ""
    return view.sort_values(["LopHoc", "HoTen"]).reset_index(drop=True)




def render_left(view: pd.DataFrame, selected: str | None):
    rong = S.get("_nh_goc_rong")
    if rong:  # danh sách này chưa có em nào (không phải do bộ lọc)
        ui.empty_state("how_to_reg" if rong == NHOM[0] else "school", f"Chưa có học sinh ở {rong}",
                       "Học sinh vào đây khi chuyển sang Nộp hồ sơ ở Data tuyển sinh."
                       if rong == NHOM[0] else
                       "Bấm Nhập học ở Hoàn tất thủ tục để chuyển em sang đây.")
        return
    if S.get("nh_kieu") == "Bảng":
        bang(view)
    else:
        ui.card_list(view, "nh", card, selected, filter_state=S.get("_nh_filter"), cols=3)


def bang(view: pd.DataFrame):
    """Chế độ bảng: sắp xếp theo cột, chọn nhiều dòng để mở / xuất VEMIS."""
    hien = pd.DataFrame({
        "id": view["id"], "Họ tên": view["HoTen"],
        "Ngày sinh": pd.to_datetime(view["NgaySinh"], errors="coerce").dt.strftime("%d/%m/%Y")
        .fillna(""),  # chữ dd/mm/yyyy: ô trống hiện trống (không "None")
        "Khối": view["KhoiPH"], "Lớp": view["LopHoc"], "Chế độ": view["NoiTruBanTru"],
        "Tình trạng": ui.tag_col(view["TinhTrangHS"]), "Hoàn thiện": view["HoanThien"],
        "SĐT": view["DienThoaiSLL"]})
    if S.get("nh_nhom") == services.NHOM_THU_TUC:  # thủ tục còn thiếu: học phí · giấy tờ
        rs = view.to_dict("records")
        hp = [services.hoc_phi(r) for r in rs]
        hien.insert(6, "Học phí", ["Đã đủ" if t == "du" else "Chưa đóng" if t == "chua" else
                                   "Còn " + (f"{c:,.0f}".replace(",", ".") if c else "thiếu")
                                   for t, c in hp])
        hien.insert(7, "Giấy tờ thiếu", [len(services.tien_do_giay_to(r)[2]) for r in rs])
    chon = ui.bang_chon(hien, "nh_bang", {
        "Họ tên": st.column_config.TextColumn(width="medium", pinned=True),
        "Ngày sinh": st.column_config.TextColumn(width="small"),
        "Khối": st.column_config.TextColumn(width="small"),
        "Lớp": st.column_config.TextColumn(width="small"),
        "Tình trạng": st.column_config.MultiselectColumn(
            options=list(TINH_TRANG_HS), color=[TT_HEX.get(t, ui.TOKENS["text_3"]) for t in TINH_TRANG_HS]),
        "Hoàn thiện": st.column_config.ProgressColumn(format="%d%%", min_value=0, max_value=100,
                                                      help="Mức đủ thông tin theo VEMIS")})
    loi = S.pop("nh_bang_loi", None)
    if loi:  # lần xếp trước dừng giữa chừng: giữ thông báo sau khi tải lại
        xong, tong, lop_loi, e = loi
        viec = lop_loi if str(lop_loi).startswith(("giấy tờ", "nhập học")) else f"lớp {lop_loi}"
        st.warning(f"Đã ghi **{xong}/{tong}** em ({viec}) thì bị lỗi kết nối. Bấm lại lần nữa "
                   "(chọn lại nếu cần) — em đã ghi xong sẽ được bỏ qua.",
                   icon=":material/sync_problem:")
        ui.error_state(e, compact=True)
    thanh = st.container(horizontal=True, vertical_alignment="center", gap="small")
    if not chon:
        thanh.caption(f"{len(hien)} hồ sơ · tick ô đầu dòng để chọn (xếp lớp, xuất VEMIS cả nhóm); "
                      "bấm tiêu đề cột để sắp xếp.")
        return
    thanh.markdown(f"**Đã chọn {len(chon)}**")
    if len(chon) == 1:
        thanh.button("Mở hồ sơ", icon=":material/open_in_full:", type="primary",
                     on_click=open_record, args=(chon[0],), key="nh_bang_mo")
    xuat = view[view["id"].isin(chon)].drop(columns=["HoanThien", "KhoiPH", "Nhom"], errors="ignore")
    thanh.download_button(f"Xuất VEMIS ({len(chon)})", lambda: export_vemis.to_bytes(xuat),
                          file_name=f"VEMIS_chon_{nam_hoc}.xlsx", mime=ui.XLSX,
                          icon=":material/download:", on_click="ignore", key="nh_bang_vemis")
    with thanh.popover("Thu giấy tờ", icon=":material/fact_check:"):
        chon_df = view[view["id"].isin(chon)]
        recs = chon_df.to_dict("records")
        can = list(dict.fromkeys(g for r in recs for g in services.giay_to_cua_hs(r)))
        gt = st.multiselect("Giấy tờ đã nhận (cho tất cả em đang chọn)",
                            can + [g for g in GIAY_TO_NHAP_HOC if g not in can],
                            key="nh_bang_gt", placeholder="Chọn giấy tờ, vd Ảnh thẻ 3x4")
        c1, c2 = st.columns(2, vertical_alignment="bottom")
        ban = c1.segmented_control("Bản", ["Bản gốc", "Bản sao"], default="Bản gốc",
                                   required=True, key="nh_bang_gt_ban")
        ngay = c2.date_input("Ngày nộp", date.today(), format="DD/MM/YYYY", key="nh_bang_gt_ngay",
                             help="Chỉ điền cho em chưa có ngày nộp")
        them = {g: ban for g in gt}
        bo_qua = sum(services.gop_giay_to(r.get("HoSoDaNop"), them) is None
                     for r in recs) if them else 0
        st.caption("Chỉ THÊM giấy tờ: giấy tờ đã có của từng em giữ nguyên; giấy tờ vừa nhận "
                   "được bỏ khỏi mục cần bổ sung."
                   + (f" {bo_qua} em đã có đủ các giấy tờ này — sẽ bỏ qua." if bo_qua else ""))
        if st.button(f"Ghi nhận cho {len(chon) - bo_qua} em", type="primary", key="nh_bang_gt_go",
                     disabled=not gt or bo_qua == len(chon), width="stretch",
                     icon=":material/check:"):
            _thu_giay_to_nhieu(recs, them, ngay)
    chon_df = view[view["id"].isin(chon)]
    cho = chon_df[(chon_df["Nhom"] == services.NHOM_THU_TUC)
                  & ~chon_df["TinhTrangHS"].isin(services.NGHI)]
    if len(cho):
        with thanh.popover(f"Xác nhận nhập học ({len(cho)})", icon=":material/how_to_reg:",
                           type="primary"):
            recs = cho.to_dict("records")
            chua_xong = sum(bool(services.con_thieu(r)) for r in recs)
            bo_qua = len(chon) - len(cho)
            st.caption(f"Chuyển **{len(cho)} em** sang **Chính thức nhập học** (tình trạng hồ sơ → "
                       "Đã nhập học; Data tuyển sinh → bước Nhập học)."
                       + (f" {bo_qua} em đã chính thức / đã nghỉ — bỏ qua." if bo_qua else ""))
            if chua_xong:
                st.warning(f"{chua_xong} em chưa hoàn tất thủ tục (học phí / giấy tờ) — vẫn "
                           "nhập học được, phần còn thiếu tiếp tục theo dõi.",
                           icon=":material/warning:")
            if st.button(f"Xác nhận nhập học {len(cho)} em", type="primary", key="nh_bang_nh_go",
                         width="stretch", icon=":material/check:"):
                _nhap_hoc_nhieu(recs)
    with thanh.popover("Xếp lớp", icon=":material/school:"):
        khois = {str(k) for k in chon_df["Khoi"] if str(k)}
        lops = sorted({x for x in ui.df(NHAP_HOC, nam_hoc)["LopHoc"] if x})
        goi_y = services.lop_cua_khoi(lops, khois)
        lop = st.selectbox("Lớp", goi_y, index=None, accept_new_options=True, key="nh_bang_lop",
                           placeholder="Chọn hoặc gõ tên lớp (vd 10A1)")
        if len(khois) > 1:
            st.caption(f"Đang chọn học sinh của {len(khois)} khối ({', '.join(sorted(khois))}) — "
                       "kiểm tra lại trước khi xếp chung một lớp.")
        da_o = int((chon_df["LopHoc"].str.strip() == (lop or "").strip()).sum()) if lop else 0
        if da_o:
            st.caption(f"{da_o} em đã ở lớp {lop} — sẽ bỏ qua.")
        if st.button(f"Xếp {len(chon) - da_o} em vào lớp {lop or '…'}", type="primary",
                     key="nh_bang_lop_go", disabled=not lop or da_o == len(chon), width="stretch"):
            _xep_lop_nhieu(view, chon, lop)


def _thu_giay_to_nhieu(recs: list[dict], them: dict, ngay):
    """Thu giấy tờ hàng loạt: chỉ thêm; lỗi giữa chừng báo rõ đã ghi bao nhiêu em."""
    ten = ", ".join(them)
    try:
        with st.spinner(f"Đang ghi nhận giấy tờ cho {len(recs)} em…"):
            xong, bo_qua = services.thu_giay_to_nhieu(storage, recs, them, ngay, nguoi_ky_nhan())
    except services.LoiGiuaChung as e:
        ui.invalidate()
        ui.ghi_nhat_ky(f"Thu giấy tờ ({ten}) cho {e.xong}/{e.tong} em (dừng vì lỗi)")
        S["nh_bang_loi"] = (e.xong, e.tong, f"giấy tờ: {ten}", e.loi)
        st.rerun()
    except ValueError as e:
        st.error(str(e), icon=":material/error:")
        return
    ui.invalidate()
    ui.ghi_nhat_ky(f"Thu giấy tờ ({ten}) cho {xong} em" + (f" (bỏ qua {bo_qua} em đã có)"
                                                          if bo_qua else ""))
    st.toast(f"Đã ghi nhận {ten} cho {xong} em" + (f" · {bo_qua} em đã có" if bo_qua else ""),
             icon=":material/check_circle:")
    st.rerun()


def _nhap_hoc_nhieu(recs: list[dict]):
    """Nhập học hàng loạt (vd chuyển cả lớp đã học sang Chính thức nhập học)."""
    try:
        with st.spinner(f"Đang xác nhận nhập học {len(recs)} em…"):
            xong, bo_qua = services.xac_nhan_nhap_hoc_nhieu(storage, recs, ui.current_user(),
                                                            ts_buoc)
    except services.LoiGiuaChung as e:
        ui.invalidate()
        ui.ghi_nhat_ky(f"Nhập học {e.xong}/{e.tong} em (dừng vì lỗi)")
        S["nh_bang_loi"] = (e.xong, e.tong, "nhập học", e.loi)
        st.rerun()
    except ValueError as e:
        st.error(str(e), icon=":material/error:")
        return
    ui.invalidate()
    ui.ghi_nhat_ky(f"Nhập học {xong} em" + (f" (bỏ qua {bo_qua})" if bo_qua else ""))
    st.toast(f"{xong} em đã chính thức nhập học", icon=":material/how_to_reg:")
    st.rerun()


def _xep_lop_nhieu(view: pd.DataFrame, ids: list, lop: str):
    """Xếp lớp hàng loạt: bỏ qua em đã ở lớp đó; lỗi giữa chừng báo rõ đã xếp bao nhiêu em."""
    hien_tai = dict(zip(view["id"], view["LopHoc"]))
    try:
        with st.spinner(f"Đang xếp {len(ids)} em vào lớp {lop}…"):
            xong, bo_qua = services.xep_lop_nhieu(storage, ids, lop, hien_tai)
    except services.LoiGiuaChung as e:
        ui.invalidate()  # một phần đã ghi: tải lại để danh sách đúng với SharePoint
        ui.ghi_nhat_ky(f"Xếp {e.xong}/{e.tong} em vào lớp {lop} (dừng vì lỗi)")
        S["nh_bang_loi"] = (e.xong, e.tong, lop, e.loi)
        st.rerun()
    except ValueError as e:
        st.error(str(e), icon=":material/error:")
        return
    ui.invalidate()
    ui.ghi_nhat_ky(f"Xếp {xong} em vào lớp {lop}" + (f" (bỏ qua {bo_qua} em đã ở lớp này)"
                                                     if bo_qua else ""))
    st.toast(f"Đã xếp {xong} em vào lớp {lop}" + (f" · {bo_qua} em đã ở lớp này" if bo_qua else ""),
             icon=":material/check_circle:")
    st.rerun()


def load_record(item_id: str) -> tuple[dict | None, pd.DataFrame]:
    if item_id == "new":
        return ({"NamHoc": nam_hoc, "QuocTich": "Việt Nam", "DanToc": "Kinh",
                 "TonGiao": "Không", "DienChinhSach": "Không",
                 "NgayVaoTruong": date.today().isoformat(), "TinhTrangHS": "Đang nhập hồ sơ"},
                pd.DataFrame())
    hit = ui.df(NHAP_HOC)
    hit = hit[hit["id"] == item_id]
    if hit.empty:
        return None, hit
    rec = hit.iloc[0].to_dict()
    rec["KhoiPH"] = "-".join(x for x in (rec.get("Khoi"), rec.get("PhanHe")) if x)
    # Hồ sơ tạo trước khi có cột Trường cũ: lấy từ Data tuyển sinh (lưu khi bấm Lưu)
    src = ts[ts["id"] == rec.get("TuyenSinhID")]
    if len(src):
        for k in TRUONG:
            if not rec.get(k):
                rec[k] = src.iloc[0].get(k, "")
    return rec, hit


def render_right(item_id: str | None):
    h2 = ui.detail_head("Thông tin chi tiết học sinh đăng ký nhập học", "nh")
    save_top = h2.button("Lưu hồ sơ", icon=":material/save:", key="save_top",
                             width="stretch", disabled=not item_id)
    if not item_id:
        with st.container(border=True, height=700):
            ui.empty_state("touch_app", "Chọn một học sinh",
                           "Bấm vào tên học sinh ở danh sách bên trái để xem và cập nhật hồ sơ.")
        return
    rec, hit = load_record(item_id)
    if rec is None:
        with st.container(border=True):
            ui.empty_state("person_off", "Không tìm thấy hồ sơ",
                           "Hồ sơ có thể đã bị xóa hoặc thuộc năm học khác.")
        return

    new = item_id == "new"
    missing = [] if new else services.missing_fields(rec)
    with st.container(border=True):
        t1, t2 = st.columns([3, 1], vertical_alignment="center")
        sub = " · ".join(x for x in [f"Khối {rec['KhoiPH']}" if rec.get("KhoiPH") else "",
                                     rec.get("LopHoc") or ("" if new else "Chưa xếp lớp"),
                                     rec.get("NoiTruBanTru") or ""] if x)
        t1.markdown(f"**{rec.get('HoTen') or 'Hồ sơ mới'}**" + (f"  \n:gray[{sub}]" if sub else ""))
        if not new:
            with t2.popover("Khác", icon=":material/more_horiz:", width="stretch"):
                if rec.get("TuyenSinhID"):
                    ui.page_link("views/data_tuyen_sinh.py", label="Xem liên hệ tuyển sinh",
                                 icon=":material/person_search:",
                                 query_params={"id": rec["TuyenSinhID"]})
                st.download_button("Xuất Excel VEMIS (1 HS)",
                                   lambda: export_vemis.to_bytes(hit),
                                   file_name=f"VEMIS_{rec.get('HoTen')}.xlsx", mime=ui.XLSX,
                                   on_click="ignore", icon=":material/download:", width="stretch")
                if st.button("In bảng ký nhận hồ sơ", icon=":material/print:", width="stretch"):
                    mo_sau(in_bien_nhan, rec)
            pct = 1 - len(missing) / len(services.NHAP_HOC_CAN_CO)
            st.progress(pct, text=f"Hoàn thiện {pct:.0%}" + (
                " · còn thiếu: " + ", ".join(services.NHAP_HOC_NHAN_NGAN[k] for k in missing)
                if missing else ""))

    prefix = f"nh_{item_id}_{S.nh_v}"
    values = {"TuyenSinhID": rec.get("TuyenSinhID", "")}
    n_miss = {name: sum(1 for k in missing if F(k).group in groups) for name, groups in TABS}
    tabs = st.tabs([f"{name} ({n_miss[name]})" if n_miss[name] else name for name, _ in TABS])
    for tab, (name, groups) in zip(tabs, TABS):
        with tab, st.container(border=True, height=560, key=f"nh_tab_{TABS.index((name, groups))}"):
            values.update(render_tab(name, groups, rec, prefix))

    thu_tuc = not new and not services.la_chinh_thuc(
        rec, ts_buoc.get(str(rec.get("TuyenSinhID") or ""), "")) \
        and rec.get("TinhTrangHS") not in services.NGHI
    # thanh nút dính đáy cửa sổ (màn 16:9 thấp vẫn thấy Lưu hồ sơ mà không phải cuộn)
    bar = st.container(key="nh_bar").columns(5 if thu_tuc else 4, gap="small")
    if thu_tuc and bar[4].button("Xác nhận nhập học", icon=":material/how_to_reg:",
                                 width="stretch",
                                 type="primary", key="nh_nhap_bot",
                                 help="Hoàn tất thủ tục: chuyển em sang Chính thức nhập học"):
        mo_sau(nhap_hoc_dialog, rec)
    if not new:
        if bar[0].button("Thu hồ sơ", icon=":material/folder_open:", width="stretch"):
            mo_sau(thu_ho_so_dialog, rec)
        if bar[1].button("Thanh toán học phí", icon=":material/payments:", width="stretch"):
            mo_sau(hoc_phi_dialog, rec)
        da_rut = rec.get("TinhTrangHS") == "Rút hồ sơ"
        if bar[2].button("Đã rút hồ sơ" if da_rut else "Rút hồ sơ…",
                         icon=":material/person_remove:", width="stretch", disabled=da_rut,
                         key="rut_bot", help="Học sinh nghỉ / không nhập học nữa: hồ sơ được giữ "
                                             "lại với tình trạng Rút hồ sơ"):
            mo_sau(rut_dialog, rec)
    save_bottom = bar[3].button("Lưu hồ sơ", type="secondary" if thu_tuc else "primary",
                                icon=":material/save:", key="save_bot", width="stretch")

    if not new:
        ui_quan_tri.xem_ho_so(NHAP_HOC.name, item_id)  # chỉ Quản trị thấy
    confirmed = S.pop("_nh_dup_ok", False)
    if save_top or save_bottom or confirmed:
        values["NamHoc"] = values.get("NamHoc") or nam_hoc
        dups = services.trung_nhap_hoc(ui.records(NHAP_HOC), values) if new and not confirmed \
            else []
        if dups:  # thêm mới trùng họ tên + ngày sinh (hoặc mã HS): hỏi trước khi lưu
            ten = ", ".join(f"{d.get('HoTen')} ({d.get('LopHoc') or 'chưa xếp lớp'})" for d in dups[:3])
            st.warning(f"Năm học {values['NamHoc']} đã có {len(dups)} hồ sơ trùng họ tên + ngày sinh "
                       f"hoặc mã học sinh: {ten}. Bạn vẫn muốn thêm hồ sơ mới?",
                       icon=":material/content_copy:")
            c1, c2 = st.columns(2)
            c1.button("Vẫn lưu", type="primary", width="stretch", key="nh_dup_ok",
                      on_click=lambda: S.update(_nh_dup_ok=True))
            c2.button("Quay lại sửa", width="stretch", key="nh_dup_no")
            return
        res = ui.mutate(services.save_nhap_hoc, storage, values, None if new else item_id,
                        success="Đã lưu hồ sơ")
        if res is not None:
            S.nh_v += 1
            if new:
                open_record(res["id"])
            st.rerun()


@ui.dialog("Lên lớp: chuyển học sinh cũ sang năm học mới", width="large")
def len_lop_dialog():
    years = [y for y in config.school_years() if y < nam_hoc]
    if not years:
        st.info("Không có năm học trước năm đang chọn.", icon=":material/info:")
        return
    c1, c2, c3 = st.columns([1.2, 1.2, 1.6], vertical_alignment="bottom")
    nam_cu = c1.selectbox("Lấy học sinh của năm", years, index=len(years) - 1, key="ll_nam")
    c2.text_input("Sang năm học", nam_hoc, disabled=True)
    goi_y = c3.checkbox("Gợi ý lớp mới (6A1 → 7A1)", value=True, key="ll_goi_y",
                        help="Bỏ chọn nếu xếp lớp lại từ đầu (để trống lớp, xếp sau).")
    rows = services.ds_len_lop(ui.records(NHAP_HOC), nam_cu, nam_hoc, goi_y_lop=goi_y,
                               rut_ids={str(x) for x in rut})
    ok = [r for r in rows if not r["_ly_do"]]
    loai = [r for r in rows if r["_ly_do"]]
    st.caption(f"Năm {nam_cu}: **{len(rows)}** hồ sơ · **{len(ok)}** em sẽ lên lớp · "
               f"{len(loai)} em không chuyển. Hồ sơ năm mới chép thông tin cá nhân, gia đình, "
               "địa chỉ, giấy tờ đã nộp; khối tăng 1, lớp cũ ghi vào ô Lớp cũ, tình trạng "
               "\"Học tiếp\". Không chép học phí, ghi chú.")
    if loai:
        with st.expander(f"{len(loai)} em không chuyển (đã nghỉ, học xong khối 12, đã có hồ sơ…)"):
            st.dataframe(pd.DataFrame([{"Họ tên": r.get("HoTen"), "Khối": r["_khoi_cu"],
                                        "Lớp": r.get("LopCu"), "Lý do": r["_ly_do"]}
                                       for r in loai]), hide_index=True, width="stretch",
                         height=min(38 + 35 * len(loai), 300))
    if not ok:
        st.success(f"Không còn học sinh nào cần chuyển sang {nam_hoc}.",
                   icon=":material/check_circle:")
        return
    bang = pd.DataFrame([{"Chọn": True, "Họ tên": r.get("HoTen"),
                          "Ngày sinh": str(r.get("NgaySinh") or "")[:10],
                          "Khối cũ": r["_khoi_cu"], "Lớp cũ": r.get("LopCu"),
                          "Khối mới": r["Khoi"], "Lớp mới": r.get("LopHoc") or "",
                          "N.trú, B.trú": r.get("NoiTruBanTru") or ""} for r in ok])
    sua = st.data_editor(bang, hide_index=True, width="stretch", height=380,
                         disabled=["Họ tên", "Ngày sinh", "Khối cũ", "Lớp cũ", "Khối mới",
                                   "N.trú, B.trú"],
                         column_config={"Chọn": st.column_config.CheckboxColumn(width="small"),
                                        "Lớp mới": st.column_config.TextColumn(
                                            help="Sửa được; để trống thì xếp lớp sau")},
                         key=f"ll_ed_{nam_cu}_{goi_y}_{ui.data_version()}")
    chon = [dict(r, LopHoc=str(lop or "").strip()) for r, c, lop in
            zip(ok, sua["Chọn"], sua["Lớp mới"]) if c]
    if st.button(f"Tạo {len(chon)} hồ sơ năm {nam_hoc}", type="primary",
                 icon=":material/upgrade:", width="stretch", disabled=not chon):
        bar = st.progress(0.0, text="Đang tạo hồ sơ…")
        n = ui.mutate(services.tao_len_lop, storage, chon, nam_hoc,
                      progress=lambda d, t: bar.progress(d / max(t, 1),
                                                         text=f"Đã tạo {d}/{t} hồ sơ"),
                      success=f"Đã chuyển {len(chon)} học sinh sang {nam_hoc}")
        if n is not None:
            st.rerun()


def render_cap_nhat(bang_kq: pd.DataFrame, ds: pd.DataFrame, file_id: str):
    """Cập nhật hồ sơ đã khớp theo file: mọi cột của biểu mẫu VEMIS (lớp, các mã, địa chỉ…)."""
    st.markdown("##### 1. Cập nhật hồ sơ theo file")
    xoa = st.checkbox("Ô trống trong file thì xóa ô tương ứng trong app", key="dc_cn_xoa",
                      help="Mặc định ô trống trong file không xóa dữ liệu đang có trong app.")
    thay = importer.thay_doi_tu_file(bang_kq, ds, ui.records(NHAP_HOC), xoa_o_trong=xoa)
    if not thay:
        st.success("Các hồ sơ đã khớp đều giống file.", icon=":material/check_circle:")
        return
    dem = {k: sum(k in t["thay"] for t in thay) for k in importer.COT_CAP_NHAT}
    st.caption(f"**{len(thay)} hồ sơ** khác file: " + ", ".join(
        f"{importer.COT_CAP_NHAT[k]} {n}" for k, n in sorted(dem.items(), key=lambda x: -x[1])
        if n) + ". Mọi cột của biểu mẫu VEMIS theo file (trừ Ghi chú của app). Em đổi sang "
        "không còn Nội trú được bỏ khỏi phòng nội trú; em mới thành Nội trú hiện ở Nội trú → "
        "Phòng & giáo viên để xếp phòng.")

    def hien(v):
        return "x" if v is True else (v or "(trống)")

    def lech(t):
        """Khớp theo họ tên mà khối đổi hơn 1 (vd 6 → 10): có thể khớp nhầm em trùng tên —
        mặc định không chọn. Khớp theo mã là chắc chắn đúng em: chỉ là khối trong app sai."""
        cu, moi = t["thay"].get("Khoi", ("", ""))
        return (t["Kết quả"] != importer.KQ_MA and cu.isdigit() and moi.isdigit()
                and abs(int(moi) - int(cu)) > 1)
    n_lech = sum(lech(t) for t in thay)
    ca_lech = False
    if n_lech:
        st.warning(f"**{n_lech} hồ sơ** khớp theo họ tên nhưng khối đổi hơn 1 bậc (vd 6 → 10) — "
                   "có thể là em trùng tên bị khớp nhầm, hoặc khối trong app đang sai. Mặc định "
                   "không chọn: kiểm tra rồi tick từng em, hoặc chọn cả.", icon=":material/warning:")
        ca_lech = st.checkbox(f"Chọn cả {n_lech} hồ sơ khối lệch", key="dc_cn_lech")
    bang = pd.DataFrame([{
        "Chọn": ca_lech or not lech(t), "id": t["id"], "Họ tên": t["Họ tên"], "Số ô đổi": len(t["thay"]),
        "Thay đổi": " · ".join(f"{importer.COT_CAP_NHAT[k]}: {hien(cu)} → {hien(moi)}"
                               for k, (cu, moi) in t["thay"].items()),
        "Khớp theo": t["Kết quả"].removeprefix("Có (").rstrip(")")
        + (" — khối lệch, kiểm tra" if lech(t) else "")} for t in thay])
    sua = st.data_editor(bang, hide_index=True, width="stretch",
                         height=min(38 + 35 * len(bang), 380),
                         disabled=[c for c in bang.columns if c != "Chọn"],
                         column_config={"id": None,
                                        "Chọn": st.column_config.CheckboxColumn(width="small"),
                                        "Số ô đổi": st.column_config.NumberColumn(width="small"),
                                        "Thay đổi": st.column_config.TextColumn(width="large")},
                         key=f"dc_cn_{file_id}_{xoa}_{ca_lech}_{ui.data_version()}")
    ids = set(sua.loc[sua["Chọn"], "id"])
    chon = [t for t in thay if t["id"] in ids]
    if any(t["Kết quả"] == importer.KQ_TEN for t in chon):
        st.caption(":material/info: Có em chỉ khớp theo họ tên (cột *Khớp theo*) — kiểm tra lại, "
                   "bỏ chọn nếu không đúng em.")
    if st.button(f"Cập nhật {len(chon)} hồ sơ theo file", type="primary", icon=":material/sync:",
                 width="stretch", disabled=not chon, key="dc_cn_go"):
        bar = st.progress(0.0, text="Đang ghi lên SharePoint…")
        n = ui.mutate(importer.cap_nhat_tu_file, storage, chon,
                      ui.records(NOI_TRU_PHONG, optional=True),
                      progress=lambda d, t: bar.progress(d / max(t, 1), text=f"Đã cập nhật {d}/{t}"),
                      success=f"Đã cập nhật {len(chon)} hồ sơ theo file")
        if n is not None:
            st.rerun(scope="fragment")


@ui.dialog("Đối chiếu với danh sách học sinh hiện hữu", width="large")
def doi_chieu_dialog():
    st.caption(f"Tải file **Danh sách học sinh** xuất từ VEMIS (học sinh đang học toàn trường). "
               f"App so với hồ sơ nhập học năm **{nam_hoc}** theo mã VEMIS / mã học sinh, rồi họ "
               "tên + ngày sinh: (1) cập nhật hồ sơ đã khớp theo file (lớp, các mã, địa chỉ…), "
               "(2) liệt kê em có hồ sơ mà **không có trong file** để xóa.")
    up = st.file_uploader("File VEMIS (.xls, .xlsx)", type=["xls", "xlsx"], key="dc_up")
    if up is None:
        return
    try:
        ds = importer.read_vemis(up)
    except Exception as e:
        ui.error_state(e, compact=True)
        return
    if ds.empty:
        st.error("Không đọc được học sinh nào — file cần đúng biểu mẫu Danh sách học sinh VEMIS "
                 "(tiêu đề ở dòng 7–8, dữ liệu từ dòng 9).", icon=":material/error:")
        return
    bang, thua = importer.doi_chieu_hien_huu(ui.records(NHAP_HOC), ds, nam_hoc)
    khong = bang[bang["Kết quả"] == importer.KQ_KHONG]
    chi_ten = bang[bang["Kết quả"] == importer.KQ_TEN]
    k = st.columns(4)
    ui.kpi(k[0], "Học sinh trong file", len(ds))
    ui.kpi(k[1], f"Hồ sơ {nam_hoc} trong app", len(bang))
    ui.kpi(k[2], "Có trong file", len(bang) - len(khong),
           f"{len(chi_ten)} em chỉ trùng họ tên" if len(chi_ten) else None)
    ui.kpi(k[3], "Không có trong file", len(khong))
    if len(chi_ten):
        with st.expander(f"{len(chi_ten)} em chỉ trùng họ tên (khác / thiếu ngày sinh) — vẫn giữ, "
                         "nên kiểm tra"):
            st.dataframe(chi_ten.drop(columns=["id", "Kết quả", "_dong"]), hide_index=True,
                         width="stretch", height=min(38 + 35 * len(chi_ten), 300))
    if len(thua):
        with st.expander(f"{len(thua)} em trong file chưa có hồ sơ {nam_hoc} trong app",
                         expanded=True):
            st.caption("Thường là học sinh mới / chuyển đến chưa nhập vào app, hoặc hồ sơ đã bị "
                       "xóa. Tạo hồ sơ thì mọi thông tin lấy theo file, tình trạng *Học tiếp*.")
            st.dataframe(thua.drop(columns=["_dong"]), hide_index=True, width="stretch",
                         height=min(38 + 35 * len(thua), 300))
            c1, c2 = st.columns(2)
            ui.download_excel("Tải danh sách", thua.drop(columns=["_dong"]),
                              f"ChuaCoHoSo_{nam_hoc}.xlsx", container=c1, key="dc_thua")
            if c2.button(f"Tạo hồ sơ cho {len(thua)} em", type="primary",
                         icon=":material/person_add:", width="stretch", key="dc_tao"):
                n = ui.mutate(importer.tao_tu_file, storage, ds, thua["_dong"].tolist(), nam_hoc,
                              success=f"Đã tạo {len(thua)} hồ sơ")
                if n is not None:
                    st.rerun(scope="fragment")
    render_cap_nhat(bang, ds, up.file_id)
    st.markdown("##### 2. Hồ sơ không còn trong danh sách")
    if khong.empty:
        st.success("Mọi hồ sơ nhập học đều có trong danh sách hiện hữu.",
                   icon=":material/check_circle:")
        return
    st.markdown(f"**{len(khong)} hồ sơ không có trong file** — bỏ chọn em nào cần giữ "
                "(vd học sinh mới nhập học chưa có trên VEMIS):")
    sua = st.data_editor(khong.drop(columns=["Lớp (file)", "Kết quả", "_dong"]).assign(Chọn=True)[
                             ["Chọn", "id", "Họ tên", "Ngày sinh", "Khối", "Lớp (app)",
                              "Tình trạng"]],
                         hide_index=True, width="stretch",
                         height=min(38 + 35 * len(khong), 380),
                         disabled=["Họ tên", "Ngày sinh", "Khối", "Lớp (app)", "Tình trạng"],
                         column_config={"id": None,
                                        "Chọn": st.column_config.CheckboxColumn(width="small")},
                         key=f"dc_ed_{up.file_id}_{ui.data_version()}")
    chon = sua[sua["Chọn"]]
    cach = st.radio("Cách xử lý", (["Xóa hẳn hồ sơ"] if ui.duoc_xoa(ui.XOA_NH) else [])
                    + ["Giữ hồ sơ, đánh dấu \"Không học tiếp\""],
                    horizontal=True, key="dc_cach",
                    help="Đánh dấu Không học tiếp: hồ sơ ẩn khỏi danh sách đang học và báo cáo, "
                         "vẫn xem lại được. Xóa hẳn: không khôi phục được.")
    ngung = not cach.startswith("Xóa") or not ui.duoc_xoa(ui.XOA_NH)  # kiểm tra lại quyền
    ui.download_excel(f"Tải danh sách {len(chon)} em (lưu lại trước khi xử lý)",
                      chon.drop(columns=["Chọn", "id"]), f"KhongCoTrongVEMIS_{nam_hoc}.xlsx",
                      key="dc_tai")
    if not ngung:
        st.warning("Xóa hẳn **không hoàn tác được**. Các em cũng được bỏ khỏi phòng nội trú. "
                   "Nên tải danh sách ở trên (hoặc bản sao lưu ở Cài đặt) trước.",
                   icon=":material/warning:")
    ok = st.checkbox(f"Tôi đã kiểm tra danh sách {len(chon)} em ở trên", key="dc_ok")
    if st.button(("Đánh dấu Không học tiếp" if ngung else "Xóa") + f" {len(chon)} hồ sơ",
                 type="primary", icon=":material/person_remove:", width="stretch",
                 disabled=chon.empty or not ok, key="dc_go"):
        bar = st.progress(0.0, text="Đang ghi lên SharePoint…")
        n = ui.mutate(importer.xoa_ho_so, storage, chon["id"].tolist(), ngung,
                      ui.records(NOI_TRU_PHONG, optional=True),
                      progress=lambda d, t: bar.progress(d / max(t, 1), text=f"Đã xử lý {d}/{t}"),
                      success=f"Đã {'đánh dấu Không học tiếp' if ngung else 'xóa'} "
                              f"{len(chon)} hồ sơ")
        if n is not None:
            S.pop("dc_ok", None)
            st.rerun()


@ui.dialog("Đối chiếu với Data tuyển sinh", width="large")
def lech_dialog():
    lech = services.lech_tinh_trang(ui.records(NHAP_HOC), ui.records(TUYEN_SINH), nam_hoc)
    if not lech:
        st.success("Hồ sơ nhập học và Data tuyển sinh đã khớp nhau.", icon=":material/check:")
        return
    st.markdown("Hồ sơ nhập học ghi **đang học**, Data tuyển sinh ghi **Rút hồ sơ**. Chọn em "
                "rồi bấm cách sửa.")
    bang_l = pd.DataFrame([{
        "id": str(c["nh"]["id"]), "Họ tên": c["nh"].get("HoTen") or "",
        "Lớp": c["nh"].get("LopHoc") or "", "Tình trạng hồ sơ": c["nh"].get("TinhTrangHS") or "",
        "Data tuyển sinh": "Rút hồ sơ",
        "Ghi chú Data tuyển sinh": (str(c["ts"].get("GhiChu") or "").strip().splitlines()
                                    or [""])[-1]} for c in lech])
    chon = set(ui.bang_chon(bang_l, "lech_bang", {
        "Ghi chú Data tuyển sinh": st.column_config.TextColumn(width="large")}))
    cap = [c for c in lech if str(c["nh"]["id"]) in chon]
    st.caption(f"Đã chọn **{len(cap)}**/{len(lech)} em (bấm ô đầu dòng để chọn; ô tiêu đề để "
               "chọn tất cả).")
    c1, c2 = st.columns(2)
    if c1.button("Vẫn đang học → Data tuyển sinh về Nhập học",
                 icon=":material/school:", width="stretch", disabled=not cap,
                 help="Giữ nguyên hồ sơ nhập học; sửa bước ở Data tuyển sinh thành Nhập học"):
        if ui.mutate(services.sua_lech_ve_nhap_hoc, storage, cap,
                     success=f"Đã đưa {len(cap)} em về Nhập học ở Data tuyển sinh") is not None:
            st.rerun()
    if c2.button("Đã rút thật → hồ sơ nhập học Rút hồ sơ", type="primary",
                 icon=":material/person_remove:",
                 width="stretch", disabled=not cap,
                 help="Đổi Tình trạng hồ sơ thành Rút hồ sơ, bỏ khỏi phòng nội trú, ghi lưu trữ"):
        if ui.mutate(services.sua_lech_rut_ho_so, storage, cap, ui.current_user(),
                     success=f"Đã chuyển {len(cap)} hồ sơ sang Rút hồ sơ") is not None:
            st.rerun()


@ui.dialog("Lưu trữ rút hồ sơ", width="large")
def luu_tru_rut_dialog():
    ui_rut_ho_so.render(storage, key="nh_rut")


def render_page():
    actions = ui.page_header("Hồ sơ nhập học", f"Hồ sơ học sinh, giấy tờ, xếp lớp · năm học {nam_hoc}",
                             eyebrow="Học sinh")
    view_all = nh
    # Việc ít dùng gom vào "Công cụ"; nút chính để riêng
    so_dang_hoc = int((~nh["TinhTrangHS"].isin(["Rút hồ sơ", "Không học tiếp"])).sum())
    actions.html(f'<div class="tp-dang-hoc" title="Học sinh đang học năm {escape(nam_hoc)} '
                 f'(không tính rút hồ sơ / không học tiếp)"><span>Đang học</span>'
                 f'<b>{so_dang_hoc:,}</b></div>'.replace(",", "."), width="content")
    cong_cu = actions.popover("Công cụ", icon=":material/construction:")
    export_slot = cong_cu.container()
    tk = S.get("tk")
    if not tk or tk.get("VaiTro") in ("Quản trị", "Giáo vụ"):
        if cong_cu.button("Lên lớp từ năm trước", icon=":material/upgrade:", width="stretch",
                          help="Chuyển học sinh đang học của năm trước sang năm học này"):
            len_lop_dialog()
        if cong_cu.button("Đối chiếu danh sách hiện hữu", icon=":material/rule:", width="stretch",
                          help="So với file VEMIS học sinh đang học, xóa hồ sơ không còn học"):
            doi_chieu_dialog()
    if cong_cu.button("Đối chiếu Data tuyển sinh", icon=":material/rule:", width="stretch",
                      help="Tìm hồ sơ lệch tình trạng giữa Hồ sơ nhập học và Data tuyển sinh"):
        lech_dialog()
    if cong_cu.button("Lưu trữ rút hồ sơ", icon=":material/inventory_2:", width="stretch",
                      help="Danh sách học sinh đã rút hồ sơ và lý do"):
        luu_tru_rut_dialog()
    actions.button("Thêm hồ sơ", icon=":material/add:", on_click=open_record, args=("new",),
                   shortcut="Alt+N",
                   type="primary", help="Thêm học sinh nhập học không qua Data tuyển sinh · phím tắt Alt+N")

    chua_co = ts[ts["TrangThai"].isin(["Nộp hồ sơ", "Nhập học"])
                 & ~ts["id"].isin(nh["TuyenSinhID"])]
    if len(chua_co):
        c1, c2 = st.columns([4, 1], vertical_alignment="center")
        c1.info(f"**{len(chua_co)} học sinh** đã nộp hồ sơ / nhập học ở Data tuyển sinh nhưng chưa "
                "có hồ sơ nhập học (em nộp hồ sơ vào Hoàn tất thủ tục, em đã nhập học vào Chính "
                "thức nhập học).", icon=":material/info:")
        if c2.button("Tạo hồ sơ", icon=":material/sync:", width="stretch"):
            bar = st.progress(0.0, text="Đang tạo hồ sơ…")
            n = ui.mutate(services.tao_ho_so_hang_loat, storage,
                          [r.to_dict() for _, r in chua_co.iterrows()],
                          progress=lambda d, t: bar.progress(d / max(t, 1),
                                                             text=f"Đã tạo {d}/{t} hồ sơ"),
                          success=f"Đã tạo {len(chua_co)} hồ sơ")
            if n is not None:
                st.rerun()

    lech = services.lech_tinh_trang(ui.records(NHAP_HOC), ui.records(TUYEN_SINH), nam_hoc)
    if lech:
        c1, c2 = st.columns([4, 1], vertical_alignment="center")
        c1.warning(f"**{len(lech)} học sinh** đang học theo hồ sơ nhập học nhưng ở Data tuyển "
                   "sinh lại ở bước **Rút hồ sơ** — cần thống nhất.", icon=":material/sync_problem:")
        if c2.button("Đối chiếu & sửa", icon=":material/rule:", width="stretch", key="lech_mo"):
            lech_dialog()

    if view_all.empty:
        ui.empty_state("assignment_ind", "Chưa có hồ sơ nhập học",
                       "Hồ sơ được tạo tự động khi xác nhận Nhập học ở Data tuyển sinh.")
        view = view_all
    else:
        view = filters()
        render_left(view, qp.get("id"))

    export = view.drop(columns=["HoanThien", "KhoiPH", "Nhom"], errors="ignore")
    export_slot.download_button(
        f"Xuất VEMIS ({len(view)})", lambda: export_vemis.to_bytes(export),
        file_name=f"DanhSachHocSinh_{nam_hoc}.xlsx", mime=ui.XLSX,
        icon=":material/download:", on_click="ignore", disabled=view.empty, width="stretch",
        help="Tải file Excel đúng biểu mẫu Danh sách học sinh (VEMIS) theo bộ lọc hiện tại")


# ================================================================== cửa sổ hồ sơ
def _dong_ho_so():
    qp.clear()


@ui.dialog("Hồ sơ nhập học", width="large", on_dismiss=_dong_ho_so)
def ho_so_dialog(item_id: str):
    render_right(item_id)


render_page()
if S.get("_in_bien_nhan"):  # vừa lưu "Thu hồ sơ" -> mở bảng ký nhận để in
    bien_nhan_dialog(S.pop("_in_bien_nhan"))
ui.chay_mo_sau()
if qp.get("id") and not ui.dialog_da_mo():  # bấm tên học sinh -> mở hồ sơ, nền phía sau mờ đi
    ho_so_dialog(qp.get("id"))
