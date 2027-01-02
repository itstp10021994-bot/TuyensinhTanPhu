"""Giao diện Quản trị (2.34.0): Lịch sử sửa hồ sơ · Sao lưu định kỳ.

Chỉ hiện ở Cài đặt & đồng bộ (trang đã chặn cho vai trò Quản trị) và mục "Lịch sử sửa" trong cửa
sổ hồ sơ (chỉ Quản trị thấy).
"""
from __future__ import annotations

import threading
from datetime import date, datetime, timedelta

import pandas as pd
import streamlit as st

from . import importer, lich_su, sao_luu, services, ui
from .schema import LICH_SU_HS, NHAP_HOC

S = st.session_state
COT = {"ThoiGian": "Thời gian", "NguoiDung": "Người sửa", "DanhSach": "Danh sách",
       "HoTen": "Học sinh", "HanhDong": "Hành động", "Truong": "Trường", "Cu": "Giá trị cũ",
       "Moi": "Giá trị mới"}


def _chua_co_list(key: str) -> bool:
    """List lịch sử chưa tạo trên SharePoint: hiện nút tạo (một lần). Trả về True nếu chưa có."""
    items = ui.records(LICH_SU_HS, optional=True)
    err = ui.list_error(LICH_SU_HS)
    if not (err and ("does not exist" in err or "404" in err or not items)):
        return False
    st.info("Cần tạo list **LichSu_SuaHoSo** trên SharePoint (một lần) để app bắt đầu ghi lịch "
            "sử sửa hồ sơ.", icon=":material/info:")
    if st.button("Tạo list lịch sử", type="primary", icon=":material/playlist_add:", key=key):
        with st.status("Đang tạo list…", expanded=True) as stt:
            try:
                importer.setup_lists(ui.storage(), log=stt.write, lists=[LICH_SU_HS])
                stt.update(label="Đã tạo list", state="complete")
            except Exception as e:
                stt.update(label="Không tạo được list", state="error")
                ui.error_state(e, compact=True)
                return True
        ui.refresh()
        st.rerun()
    return True


def _khoi_phuc(r: dict):
    """Ghi lại giá trị cũ của một trường (qua đúng hàm nghiệp vụ; lịch sử ghi dòng Khôi phục)."""
    ds = lich_su.ds_goc(r["DanhSach"])
    ld = lich_su.THEO_DOI.get(ds)
    f = ld.get(r["_k"]) if ld else None
    if f is None:
        st.error("Không xác định được trường cần khôi phục.", icon=":material/error:")
        return
    gia_tri = r["Cu"] or None
    kho = ui.storage()
    if ds == NHAP_HOC.name and f.key == "NoiTruBanTru":  # kéo theo phân phòng nội trú
        ui.mutate(services.cap_nhat_nhap_hoc, kho, r["_id"], {f.key: gia_tri},
                  success=f"Đã khôi phục {f.label} của {r['HoTen']}")
    else:
        ui.mutate(kho.update_item, ds, r["_id"], services._clean(ld, {f.key: gia_tri}),
                  _hanh_dong=lich_su.KHOI_PHUC, success=f"Đã khôi phục {f.label} của {r['HoTen']}")
    ui.ghi_nhat_ky("Khôi phục giá trị cũ", f"{r['DanhSach']} · {r['HoTen']} · {f.label}: "
                   f"{r['Moi']} → {r['Cu']}")


def _bang(rows: list[dict], key: str, chon: bool = True, height: int = 460):
    df = pd.DataFrame(rows or [], columns=[*COT, "_k", "_id", "_dong"])
    df.insert(0, "id", range(len(df)))
    hien = df[["id", *COT]].rename(columns=COT)
    if not chon:
        st.dataframe(hien.drop(columns=["id"]), hide_index=True, width="stretch",
                     height=min(38 + 35 * max(len(hien), 1), height))
        return df, []
    sel = ui.bang_chon(hien, key, {
        "Thời gian": st.column_config.TextColumn(width="medium"),
        "Giá trị cũ": st.column_config.TextColumn(width="medium"),
        "Giá trị mới": st.column_config.TextColumn(width="medium")}, height=height)
    return df, sel


def render_lich_su():
    """Cài đặt → Lịch sử sửa hồ sơ: lọc theo danh sách / người sửa / hành động / ngày / tìm, xem từng
    trường đổi từ gì sang gì, khôi phục giá trị cũ của một trường."""
    with ui.section("Lịch sử sửa hồ sơ", "Mỗi lần lưu Data tuyển sinh / Hồ sơ nhập học (kể cả "
                    "thao tác hàng loạt) app tự ghi: ai sửa, lúc nào, trường nào đổi từ gì sang "
                    "gì. Tên trường, giá trị cũ / mới lấy đúng như trên biểu mẫu."):
        if _chua_co_list("ls_tao"):
            return
        rows = lich_su.trai_phang(ui.records(LICH_SU_HS, optional=True))
        if not rows:
            ui.empty_state("history", "Chưa có lần sửa nào",
                           "Lịch sử bắt đầu ghi từ lần lưu hồ sơ tiếp theo.")
            return
        df = pd.DataFrame(rows)
        c1, c2, c3, c4 = st.columns([1.1, 1.2, 1, 1.4], vertical_alignment="bottom")
        ds = c1.selectbox("Danh sách", ["Tất cả", *sorted(set(df["DanhSach"]) - {""})],
                          key="ls_ds")
        ai = c2.selectbox("Người sửa", ["Tất cả", *sorted(set(df["NguoiDung"]) - {""})],
                          key="ls_ai")
        hd = c3.selectbox("Hành động", ["Tất cả", lich_su.SUA, lich_su.TAO, lich_su.XOA,
                                        lich_su.KHOI_PHUC], key="ls_hd")
        hom_nay = date.today()
        tu_den = c4.date_input("Khoảng ngày", (hom_nay - timedelta(days=30), hom_nay),
                               format="DD/MM/YYYY", key="ls_ngay")
        tim = st.text_input("Tìm", key="ls_tim", icon=":material/search:",
                            placeholder="Tìm học sinh, trường (vd Lớp học), giá trị cũ / mới…")
        x = df
        if ds != "Tất cả":
            x = x[x["DanhSach"] == ds]
        if ai != "Tất cả":
            x = x[x["NguoiDung"] == ai]
        if hd != "Tất cả":
            x = x[x["HanhDong"] == hd]
        if isinstance(tu_den, (list, tuple)) and len(tu_den) == 2:
            ngay = x["ThoiGian"].str[:10]
            x = x[(ngay >= tu_den[0].isoformat()) & (ngay <= tu_den[1].isoformat())]
        if tim.strip():
            x = services.loc_bang(x, tim)
        so_hs = x[["DanhSach", "_id"]].drop_duplicates().shape[0]
        st.caption(f"{len(x)} thay đổi · {so_hs} hồ sơ · mới nhất trước. Tick một dòng để khôi "
                   "phục giá trị cũ của trường đó.")
        bang, sel = _bang(x.head(2000).to_dict("records"), "ls_bang")
        if len(sel) == 1:
            r = bang.iloc[int(sel[0])].to_dict()
            if lich_su.co_the_khoi_phuc(r):
                with st.popover("Khôi phục giá trị cũ", icon=":material/restore:", type="primary"):
                    st.markdown(f"**{r['HoTen']}** · {r['DanhSach']}  \n**{r['Truong']}**: "
                                f"“{r['Moi'] or '(trống)'}” → “{r['Cu'] or '(trống)'}”")
                    st.caption("Chỉ đổi đúng trường này về giá trị cũ; lịch sử ghi thêm một dòng "
                               "Khôi phục. Nếu trường đã được sửa tiếp sau lần này, giá trị mới "
                               "nhất sẽ bị thay.")
                    if st.button("Khôi phục", type="primary", icon=":material/restore:",
                                 key="ls_kp", width="stretch"):
                        _khoi_phuc(r)
                        st.rerun()
            else:
                st.caption("Dòng này không khôi phục lẻ được (tạo / xóa hồ sơ, đổi bước, năm học "
                           "hoặc liên kết Data tuyển sinh — các thay đổi kéo theo nghiệp vụ khác).")
        elif len(sel) > 1:
            st.caption("Chọn đúng một dòng để khôi phục.")
        ui.download_excel("Tải lịch sử (Excel)", x[list(COT)].rename(columns=COT),
                          "LichSuSuaHoSo.xlsx", key="ls_tai")


def xem_ho_so(danh_sach: str, item_id) -> None:
    """Mục "Lịch sử sửa" trong cửa sổ hồ sơ — chỉ Quản trị thấy."""
    if not ui.duoc_xoa(("Quản trị",)) or not item_id or item_id == "new":
        return
    rows = lich_su.cua_ho_so(ui.records(LICH_SU_HS, optional=True), danh_sach, item_id)
    with st.expander(f"Lịch sử sửa ({len(rows)})", icon=":material/history:"):
        if not rows:
            st.caption("Chưa có lần sửa nào được ghi (lịch sử ghi từ bản 2.34.0).")
        else:
            _bang(rows, f"ls_hs_{item_id}", chon=False, height=320)
            st.caption("Khôi phục giá trị cũ: Cài đặt → Lịch sử sửa hồ sơ.")


# ------------------------------------------------------------------ sao lưu
def render_sao_luu():
    kho = ui.storage()
    with ui.section("Sao lưu dữ liệu", f"Toàn bộ dữ liệu app (mỗi list một trang tính, không chép "
                    f"mật khẩu) ra một file Excel. Tự sao lưu mỗi {sao_luu.CHU_KY_NGAY} ngày, giữ "
                    f"{sao_luu.GIU_LAI} bản mới nhất."):
        try:
            ds = sao_luu.danh_sach(kho)
            loi = None
        except Exception as e:
            ds, loi = [], e
        noi = ("thư viện tài liệu SharePoint · " + sao_luu._thu_muc_sp(kho)) \
            if sao_luu._la_sp(kho) else f"máy chạy app · {sao_luu._thu_muc_cuc_bo()}"
        k = ui.kpi_row(3)
        ui.kpi(k[0], "Bản gần nhất", f"{ds[0].luc:%d/%m/%Y}" if ds else "Chưa có",
               f"{ds[0].luc:%H:%M} · {(datetime.now() - ds[0].luc).days} ngày trước" if ds else "")
        ui.kpi(k[1], "Số bản đang giữ", len(ds), f"tối đa {sao_luu.GIU_LAI}")
        han = (ds[0].luc + timedelta(days=sao_luu.CHU_KY_NGAY)) if ds else datetime.now()
        ui.kpi(k[2], "Lần tự sao lưu tới", f"{han:%d/%m/%Y}" if han > datetime.now() else "Đến hạn",
               "khi Quản trị mở app / lịch GitHub hằng tuần")
        st.caption(f"Nơi lưu: {noi}")
        if loi:
            st.warning("Chưa đọc được thư mục sao lưu trên SharePoint — vẫn tải file về máy được.",
                       icon=":material/cloud_off:")
            ui.error_state(loi, compact=True)
        c1, c2 = st.columns(2)
        if c1.button("Sao lưu ngay", type="primary", icon=":material/backup:", width="stretch",
                     key="sl_ngay", help="Tạo file và lưu vào nơi lưu ở trên"):
            try:
                with st.spinner("Đang đọc toàn bộ dữ liệu và lưu file…"):
                    b, dem, xoa = sao_luu.sao_luu(ui._base_storage())
            except Exception as e:
                st.error("Sao lưu không thành công — dữ liệu không bị ảnh hưởng. Bấm **Tải file "
                         "sao lưu về máy** để giữ một bản.", icon=":material/error:")
                ui.error_state(e, compact=True)
            else:
                ui.ghi_nhat_ky("Sao lưu dữ liệu", f"{b.ten} · {sum(dem.values())} dòng"
                               + (f" · xóa {xoa} bản cũ" if xoa else ""))
                st.toast(f"Đã sao lưu {sum(dem.values()):,} dòng ({len(dem)} list)".replace(
                    ",", "."), icon=":material/cloud_done:")
                st.rerun()
        c2.download_button("Tải file sao lưu về máy",
                           lambda: sao_luu.tao_file(ui._base_storage())[0],
                           file_name=sao_luu.ten_file(), mime=sao_luu.XLSX,
                           icon=":material/download:", on_click="ignore", width="stretch",
                           key="sl_tai", help="Tạo file mới từ dữ liệu hiện tại rồi tải về")
        if ds:
            st.dataframe(pd.DataFrame([{"File": b.ten, "Lúc": f"{b.luc:%d/%m/%Y %H:%M}",
                                        "Dung lượng": f"{max(b.kich_thuoc // 1024, 1):,} KB"
                                        .replace(",", "."), "Mở": b.duong_dan} for b in ds]),
                         hide_index=True, width="stretch",
                         column_config={"Mở": st.column_config.LinkColumn(
                             display_text="Mở trên SharePoint")} if sao_luu._la_sp(kho) else None)
        st.caption("Khôi phục: mở file sao lưu, chép các dòng cần lấy lại sang file mẫu nhập (Cài "
                   "đặt → Nhập / xuất dữ liệu) rồi nhập lại. File có dữ liệu học sinh — chỉ lưu "
                   "trong SharePoint của trường, không gửi ra ngoài.")


def tu_sao_luu() -> None:
    """Dự phòng cho lịch GitHub: Quản trị mở app khi bản mới nhất đã quá chu kỳ -> sao lưu ở nền
    (mỗi máy chủ kiểm tra tối đa một lần mỗi 6 giờ; lỗi chỉ ghi log)."""
    if not ui.duoc_xoa(("Quản trị",)):  # Quản trị, hoặc app chưa dùng tài khoản
        return
    store = ui._data_store()
    bay_gio = datetime.now()
    with store["lock"]:
        lan = store.get("sao_luu_kiem")
        if lan and (bay_gio - lan).total_seconds() < 6 * 3600:
            return
        store["sao_luu_kiem"] = bay_gio
    kho = ui._base_storage()

    def chay():
        try:
            if sao_luu.den_han(sao_luu.danh_sach(kho)):
                b, dem, _ = sao_luu.sao_luu(kho)
                ui.log.info("Tự sao lưu %s (%s dòng)", b.ten, sum(dem.values()))
        except Exception:
            ui.log.warning("Tự sao lưu không thành công", exc_info=True)

    threading.Thread(target=chay, daemon=True, name="tu_sao_luu").start()
