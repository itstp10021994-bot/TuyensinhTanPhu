"""Data tuyển sinh — bố cục như app cũ: danh sách thẻ bên trái, chi tiết bên phải.

Lọc theo bước / khối / chế độ, tìm kiếm; học sinh đang chọn nằm ở ?id=...
Thêm liên hệ mới bằng hộp thoại nhập nhanh (?new=1 để mở từ trang khác).
"""
from html import escape

import pandas as pd
import streamlit as st

from tuyensinh import services, ui, ui_quan_tri, ui_rut_ho_so
from tuyensinh.schema import (CHE_DO, KHOI, NGUON, NGUON_SU_KIEN, NHAP_HOC, TRANG_THAI,
                              TUYEN_SINH)

S = st.session_state
S.setdefault("ts_v", 0)  # tăng để nạp lại form / xóa lựa chọn trong bảng
S.setdefault("ts_sua_id", None)  # học sinh đang ở chế độ sửa (mặc định chỉ xem)
qp = st.query_params
nam_hoc = ui.nam_hoc()
storage = ui.storage()
ts = ui.df(TUYEN_SINH, nam_hoc)
F = TUYEN_SINH.get


def open_record(item_id: str):
    qp.clear()
    qp["id"] = item_id


def back_to_list():
    qp.clear()
    S.ts_v += 1


def _find(item_id: str) -> dict | None:
    hit = ts[ts["id"] == item_id]
    if hit.empty:  # có thể thuộc năm học khác
        all_ts = ui.df(TUYEN_SINH)
        hit = all_ts[all_ts["id"] == item_id]
    return hit.iloc[0].to_dict() if len(hit) else None


# ================================================================== hộp thoại
TRUONG_LABELS = {"TruongCu_Tinh": "Tỉnh/Thành phố", "TruongCu_PhuongXa": "Phường/Xã",
                 "TruongCu": "Tên trường"}


@ui.dialog("Thêm liên hệ mới", width="large", on_dismiss="rerun")
def new_contact_dialog():
    S.setdefault("new_v", 0)
    prefix = f"new_{S.new_v}"
    record = {"NamHoc": nam_hoc, "NgayLienHe": services.today(), "TrangThai": "Tư vấn",
              "NguoiNhanHoSo": ui.current_user()}
    st.caption("Nhập thông tin tối thiểu để lưu liên hệ. Các thông tin khác bổ sung sau "
               "trong hồ sơ.")
    # Không dùng st.form: ô Phường/Xã và gợi ý trường phải đổi ngay khi chọn Tỉnh
    st.markdown("**Học sinh**")
    values = ui.record_form([F(k) for k in ("HoTenHS", "Khoi", "PhanHe", "GioiTinh")],
                            record, prefix, 4)
    st.markdown("**Liên hệ**")
    values.update(ui.record_form([F(k) for k in ("SDT", "TenLienHe", "Nguon")],
                                 record, prefix, 3))
    values.update(ui.record_form([F(k) for k in ("NgayLienHe", "NamHoc", "CheDo")],
                                 record, prefix, 3))
    st.markdown("**Trường cũ**")
    values.update(ui.record_form([F(k) for k in ("TruongCu_Tinh", "TruongCu_PhuongXa",
                                                 "TruongCu")], record, prefix, 3, TRUONG_LABELS))
    values.update(ui.record_form([F("GhiChu")], record, prefix, 1))
    ui.required_hint()
    c1, c2 = st.columns(2)
    save_open = c1.button("Lưu và mở hồ sơ", type="primary", width="stretch",
                          icon=":material/check:", key=f"{prefix}_save_open")
    save_more = c2.button("Lưu và thêm tiếp", width="stretch", icon=":material/add:",
                          key=f"{prefix}_save_more")
    values.update(TrangThai="Tư vấn", NguoiNhanHoSo=ui.current_user())
    confirmed = S.pop("_dup_confirm", False)
    if not (save_open or save_more or confirmed):
        return
    if not confirmed:
        S.pop("_dup_pending", None)
        dups = services.find_duplicates(ui.records(TUYEN_SINH), values)
        if dups:
            S["_dup_pending"] = (save_open, len(dups))
            st.warning(f"Đã có {len(dups)} liên hệ trùng họ tên và SĐT trong năm học "
                       f"{values.get('NamHoc')}. Bạn vẫn muốn lưu?",
                       icon=":material/content_copy:")
            c1, c2 = st.columns(2)
            c1.button("Vẫn lưu", type="primary", width="stretch",
                      on_click=lambda: S.update(_dup_confirm=True))
            c2.button("Quay lại sửa", width="stretch", on_click=lambda: S.pop("_dup_pending", None))
            return
    rec = ui.mutate(services.save_tuyen_sinh, storage, values,
                    success=f"Đã thêm {values.get('HoTenHS')}")
    if rec is None:
        return
    pending = S.pop("_dup_pending", None)
    open_after = pending[0] if pending else save_open
    S.new_v += 1
    if open_after:
        open_record(rec["id"])
        st.rerun()
    st.rerun(scope="fragment")  # "Lưu và thêm tiếp": giữ hộp thoại, form trống


@ui.dialog("Rút hồ sơ")
def withdraw_dialog(rec: dict):
    st.write(f"Chuyển **{rec['HoTenHS']}** sang trạng thái **Rút hồ sơ**.")
    ly_do = st.text_area("Lý do rút hồ sơ *", placeholder="Ví dụ: chuyển sang trường khác gần nhà",
                         help="Được ghi thêm vào mục Nội dung đã trao đổi.")
    c1, c2 = st.columns(2)
    if c1.button("Xác nhận rút hồ sơ", type="primary", width="stretch", disabled=not ly_do.strip()):
        if ui.mutate(services.set_trang_thai, storage, rec["id"], "Rút hồ sơ", ly_do.strip(),
                     success="Đã chuyển sang Rút hồ sơ") is not None:
            S.ts_v += 1
            st.rerun()
    if c2.button("Hủy", width="stretch"):
        st.rerun()


@ui.dialog("Xóa liên hệ")
def delete_dialog(rec: dict):
    if not ui.duoc_xoa(ui.XOA_TS):
        st.error("Chỉ **Quản trị** được xóa liên hệ. Học sinh không theo học nữa: dùng **Rút hồ "
                 "sơ**.", icon=":material/lock:")
        return
    st.write(f"Xóa vĩnh viễn **{rec['HoTenHS']}** ({rec['SDT']}) khỏi Data tuyển sinh?")
    st.caption("Không thể hoàn tác. Nếu học sinh chỉ không theo học nữa, hãy dùng **Rút hồ sơ**.")
    c1, c2 = st.columns(2)
    if c1.button("Xóa vĩnh viễn", type="primary", icon=":material/delete:", width="stretch"):
        if ui.mutate(storage.delete_item, TUYEN_SINH.name, rec["id"],
                     success="Đã xóa liên hệ") is not None:
            back_to_list()
            st.rerun()
    if c2.button("Giữ lại", width="stretch"):
        st.rerun()


# ================================================================== thẻ danh sách (trái)
STEP_COLOR = {s: ui.STATUS[s]["hex"] for s in TRANG_THAI if "hex" in ui.STATUS.get(s, {})}


def set_step(item_id: str, step: str):
    if ui.mutate(services.set_trang_thai, storage, item_id, step, nguoi=ui.current_user(),
                 success=f"Đã chuyển sang {step}") is not None:
        if step == "Nộp hồ sơ":
            st.toast("Đã tạo hồ sơ nhập học — thu học phí, giấy tờ ở Hồ sơ nhập học → Hoàn tất "
                     "thủ tục.", icon=":material/assignment_ind:")
        elif step == "Nhập học":
            st.toast("Em đã sang Hồ sơ nhập học → Chính thức nhập học.", icon=":material/school:")
        S.ts_v += 1
        st.rerun()


def _chuyen_nhanh(r: dict):
    """Nút trên thẻ: Tư vấn -> Nộp hồ sơ, một lần bấm; nhớ trạng thái cũ để Hoàn tác."""
    ten = r["HoTenHS"] or "học sinh"
    co_nh = str(r["id"]) in set(ui.df(NHAP_HOC)["TuyenSinhID"].astype(str))
    if ui.mutate(services.set_trang_thai, storage, r["id"], "Nộp hồ sơ", nguoi=ui.current_user(),
                 success=f"Đã chuyển {ten} sang Nộp hồ sơ") is not None:
        S["ts_hoan_tac"] = {"id": r["id"], "ten": ten, "cu": r["TrangThai"] or "Tư vấn",
                            "nguoi": r.get("NguoiNhanHoSo") or "", "nh_moi": not co_nh}
        S.ts_v += 1


def _nhap_hoc_nhanh(r: dict):
    """Nút trên thẻ: Nộp hồ sơ -> Nhập học (đã bấm xác nhận) — tạo hồ sơ nhập học, không hoàn tác."""
    if ui.mutate(services.set_trang_thai, storage, r["id"], "Nhập học", nguoi=ui.current_user(),
                 success=f"Đã chuyển {r['HoTenHS'] or 'học sinh'} sang Nhập học") is not None:
        st.toast("Em đã sang Hồ sơ nhập học → Chính thức nhập học.", icon=":material/school:")
        S.pop("ts_hoan_tac", None)
        S.ts_v += 1


def _hoan_tac():
    h = S.pop("ts_hoan_tac", None)
    if h and ui.mutate(services.hoan_tac_buoc, storage, h["id"], "Nộp hồ sơ", h["cu"], h["nguoi"],
                       xoa_ho_so_moi=h.get("nh_moi", False), success=f"Đã hoàn tác: {h['ten']} về {h['cu']}") is not None:
        S.ts_v += 1


def _thanh_hoan_tac():
    """Thanh nhỏ đầu danh sách sau khi chuyển bước nhanh trên thẻ: Hoàn tác / Đóng."""
    h = S.get("ts_hoan_tac")
    if not h:
        return
    with st.container(horizontal=True, vertical_alignment="center", gap="small",
                      key="ts_hoan_tac_bar"):
        st.markdown(f":material/check_circle: Đã chuyển **{h['ten']}** sang "
                    f"**Nộp hồ sơ**.")
        st.button("Hoàn tác", icon=":material/undo:", on_click=_hoan_tac, key="ts_undo")
        st.button("Đóng", type="tertiary", key="ts_undo_x",
                  on_click=lambda: S.pop("ts_hoan_tac", None))


def _ho_so_cua(ts_id) -> dict | None:
    """Hồ sơ nhập học của một liên hệ (đọc từ bộ nhớ đệm, không gọi SharePoint)."""
    df = ui.df(NHAP_HOC)
    hit = df[df["TuyenSinhID"].astype(str) == str(ts_id)]
    return None if hit.empty else hit.iloc[0].to_dict()


def card(r: dict, selected: bool):
    rid = r["id"]
    step = r["TrangThai"] or "Tư vấn"
    with ui.card_box(rid, selected):
        menu = ui.card_head(r["HoTenHS"] or "(Chưa có tên)", rid, open_record)
        color = STEP_COLOR.get(step, ui.TOKENS["text_3"])
        khoi = escape((r["Khoi"] or "—") + (f'-{r["PhanHe"]}' if r["PhanHe"] else ""))
        st.html(
            f'<p class="tp-card">Khối <b>{khoi}</b> · {escape(r["CheDo"] or "—")} · '
            f'{escape(r["SDT"] or "—")}<br>{ui.pill(step, color)} &nbsp;'
            f'<span class="k">Liên hệ {ui.fmt_date(r["NgayLienHe"])}'
            + (f' · {escape(r.get("SuKien") or "Sự kiện")}' if r["Nguon"] == NGUON_SU_KIEN
               else "") + '</span></p>')
        # bước tiếp theo ngay trên thẻ (không cần mở menu ⋯)
        nxt_nhanh = ui.next_step(step)
        if nxt_nhanh == "Nộp hồ sơ":
            st.button("Chuyển sang Nộp hồ sơ", key=f"nhanh_{rid}", icon=":material/arrow_forward:",
                      help="Chuyển sang Nộp hồ sơ — hoàn tác được", on_click=_chuyen_nhanh,
                      args=(r,))
        elif nxt_nhanh == "Nhập học":
            with st.popover("Chuyển sang Nhập học", icon=":material/school:", key=f"nhanh_nh_{rid}",
                            help="Chuyển sang Nhập học"):
                st.caption(f"**{r['HoTenHS'] or 'Học sinh'}** chính thức nhập học: hồ sơ nhập "
                           "học của em sang danh sách **Chính thức nhập học**.")
                hs = _ho_so_cua(rid)
                if hs is not None:
                    thieu = services.con_thieu(hs)
                    if thieu:
                        st.warning("Chưa hoàn tất thủ tục: " + "; ".join(thieu),
                                   icon=":material/warning:")
                    ui.page_link("views/ho_so_nhap_hoc.py", label="Mở hồ sơ (học phí, giấy tờ)",
                                 icon=":material/assignment_ind:", query_params={"id": hs["id"]})
                st.button("Xác nhận nhập học", type="primary", key=f"nhanh_nh_ok_{rid}",
                          icon=":material/check:", on_click=_nhap_hoc_nhanh, args=(r,),
                          width="stretch")
        with menu:
            nxt = ui.next_step(step)
            if nxt and st.button(f"Chuyển sang {nxt}", key=f"nxt_{rid}", width="stretch",
                                 icon=ui.STATUS[nxt]["icon"]):
                set_step(rid, nxt)
            st.button("Mở hồ sơ", key=f"mo_{rid}", width="stretch", icon=":material/open_in_new:",
                      on_click=open_record, args=(rid,))
            st.divider()
            if step != "Rút hồ sơ" and st.button("Rút hồ sơ…", key=f"rut_{rid}",
                                                  width="stretch", icon=":material/block:"):
                withdraw_dialog(r)
            if ui.duoc_xoa(ui.XOA_TS) and st.button("Xóa liên hệ…", key=f"xoa_{rid}",
                                                    width="stretch", icon=":material/delete:"):
                delete_dialog(r)


# ================================================================== chi tiết (phải)
def _bat_sua(item_id):
    S.ts_sua_id = item_id


def _tat_sua():
    S.ts_sua_id = None
    S.ts_v += 1  # bỏ các thay đổi chưa lưu


def render_right(item_id: str | None):
    # Mặc định chỉ XEM hồ sơ (ô bị khóa); bấm "Sửa hồ sơ" mới sửa được toàn bộ
    sua = bool(item_id) and S.get("ts_sua_id") == item_id
    h2 = ui.detail_head("Thông tin chi tiết học sinh" + (" · đang sửa" if sua else ""), "ts")
    if sua:
        save_top = h2.button("Lưu thay đổi", icon=":material/save:", key="ts_save_top",
                             width="stretch")
    else:
        save_top = False
        h2.button("Sửa hồ sơ", icon=":material/edit:", key="ts_edit_top", width="stretch",
                  disabled=not item_id, on_click=_bat_sua, args=(item_id,))
    if not item_id:
        with st.container(border=True, height=700):
            ui.empty_state("touch_app", "Chọn một học sinh",
                           "Bấm vào tên học sinh ở danh sách bên trái để xem, tư vấn và cập nhật.")
        return
    rec = _find(item_id)
    if rec is None:
        with st.container(border=True):
            ui.empty_state("person_off", "Không tìm thấy học sinh",
                           "Liên hệ có thể đã bị xóa hoặc thuộc năm học khác.")
        return

    step = rec.get("TrangThai") or "Tư vấn"
    with st.container(border=True):
        t1, t2 = st.columns([3, 1.3], vertical_alignment="center")
        sub = " · ".join(x for x in [f"Khối {rec['Khoi']}" if rec.get("Khoi") else "",
                                     rec.get("SDT"), rec.get("CheDo"),
                                     f"Liên hệ {ui.fmt_date(rec.get('NgayLienHe'))}"] if x)
        t1.markdown(f"**{rec['HoTenHS'] or '(Chưa có tên)'}**  \n:gray[{sub}]")
        with t2.popover("Thao tác", icon=":material/more_horiz:", width="stretch"):
            if sua:
                st.button("Hủy sửa", icon=":material/close:", width="stretch", key="ts_huy_menu",
                          on_click=_tat_sua)
            else:
                st.button("Sửa hồ sơ", icon=":material/edit:", width="stretch", key="ts_sua",
                          on_click=_bat_sua, args=(item_id,))
            nh_cua = ui.df(NHAP_HOC)
            nh_cua = nh_cua[nh_cua["TuyenSinhID"] == item_id]
            if nh_cua.empty:
                if st.button("Thêm hồ sơ nhập học", icon=":material/note_add:",
                             width="stretch", key="ts_them_hs",
                             help="Tạo hồ sơ nhập học (điền sẵn từ liên hệ này) rồi mở ra"):
                    moi = ui.mutate(services.sync_nhap_hoc, storage, rec,
                                    success="Đã tạo hồ sơ nhập học")
                    if moi:
                        ui.switch_page("views/ho_so_nhap_hoc.py",
                                       query_params={"id": moi["id"]})
            else:
                ui.page_link("views/ho_so_nhap_hoc.py", label="Mở hồ sơ nhập học",
                             icon=":material/assignment_ind:",
                             query_params={"id": nh_cua.iloc[0]["id"]})
            st.divider()
            for s in [s for s in TRANG_THAI if s not in (step, "Rút hồ sơ")]:
                if st.button(s, icon=ui.STATUS[s]["icon"], width="stretch", key=f"set_{s}"):
                    set_step(item_id, s)
            st.divider()
            # hộp thoại không mở lồng trong cửa sổ hồ sơ: đóng cửa sổ rồi mở ở lần chạy sau
            if step != "Rút hồ sơ" and st.button("Rút hồ sơ…", icon=":material/block:",
                                                  width="stretch"):
                ui.mo_sau(withdraw_dialog, rec)
                back_to_list()
                st.rerun()
            if ui.duoc_xoa(ui.XOA_TS) and st.button("Xóa liên hệ…", icon=":material/delete:",
                                                    width="stretch"):
                ui.mo_sau(delete_dialog, rec)
                back_to_list()
                st.rerun()
        ui.stepper(step)
        nxt = ui.next_step(step)
        if nxt:
            label = "Xác nhận nhập học" if nxt == "Nhập học" else f"Chuyển sang {nxt}"
            hs = _ho_so_cua(item_id) if nxt == "Nhập học" else None
            if hs is not None and services.con_thieu(hs):
                st.caption(":material/warning: Chưa hoàn tất thủ tục: "
                           + "; ".join(services.con_thieu(hs)))
            if st.button(label, type="primary", icon=ui.STATUS[nxt]["icon"], key="ts_buoc_tiep"):
                set_step(item_id, nxt)
        elif step == "Rút hồ sơ":
            st.caption("Học sinh đã rút hồ sơ. Chọn bước ở **Thao tác** nếu cần khôi phục.")

    prefix = f"ts_{item_id}_{S.ts_v}"
    values = {}
    khoa = ui.chi_doc(not sua)
    khoa.__enter__()
    tabs = st.tabs(["Liên hệ & tư vấn", "Học sinh", "Trường cũ & kết quả", "Hồ sơ nhập học"])
    with tabs[0], st.container(border=True):
        values.update(ui.record_form(
            [F(k) for k in ("NgayLienHe", "SDT", "NamHoc", "Nguon", "TenLienHe",
                            "NguoiGioiThieu", "TinhTrang", "NguoiNhanHoSo")], rec, prefix, 3))
        values.update(ui.record_form([F("GhiChu")], rec, prefix, 1))
    with tabs[1], st.container(border=True):
        values.update(ui.record_form(
            [F(k) for k in ("HoTenHS", "NgaySinh", "GioiTinh", "Khoi", "PhanHe", "CheDo")],
            rec, prefix, 3))
    with tabs[2], st.container(border=True):
        values.update(ui.record_form(
            [F(k) for k in ("TruongCu_Tinh", "TruongCu_PhuongXa", "TruongCu")],
            rec, prefix, 3, TRUONG_LABELS))
        if rec.get("TruongCu_DiaChiCu"):
            st.caption(f"Địa chỉ trường cũ trước sáp nhập: {rec['TruongCu_DiaChiCu']}")
        short = {"Toan1": "Toán", "Van1": "Văn", "Anh1": "Anh", "TV1": "Tiếng Việt",
                 "HanhKiem1": "Hạnh kiểm", "Toan2": "Toán", "Van2": "Văn",
                 "Anh2": "Anh", "TV2": "Tiếng Việt", "HanhKiem2": "Hạnh kiểm"}
        for n in ("1", "2"):
            st.markdown(f"**Kết quả {n}**")
            keys = [f"Toan{n}", f"Van{n}", f"Anh{n}", f"TV{n}", f"HanhKiem{n}"]
            values.update(ui.record_form([F(k) for k in keys], rec, prefix, 5, short))
    with tabs[3], st.container(border=True):
        c2 = st.container()
        with c2:
            st.markdown("**Hồ sơ nhập học**")
            nh = ui.df(NHAP_HOC)
            mine = nh[nh["TuyenSinhID"] == item_id]
            if mine.empty:
                st.caption("Được tạo tự động khi chuyển sang **Nộp hồ sơ**.")
            else:
                pct = float(services.completeness(mine).iloc[0])
                st.progress(pct, text=f"Hoàn thiện {pct:.0%}")
                ui.page_link("views/ho_so_nhap_hoc.py", label="Mở hồ sơ nhập học",
                             icon=":material/assignment_ind:",
                             query_params={"id": mine.iloc[0]["id"]})
            ui.kv([("Tạo lúc", ui.fmt_date(rec.get("Created"))),
                   ("Cập nhật", ui.fmt_date(rec.get("Modified")))])

    khoa.__exit__(None, None, None)
    ui_quan_tri.xem_ho_so(TUYEN_SINH.name, item_id)  # chỉ Quản trị thấy
    save_bottom = False
    if sua:
        b1, b2 = st.columns([3, 1])
        save_bottom = b1.button("Lưu thay đổi", type="primary", icon=":material/save:",
                                key="ts_save_bot", width="stretch")
        b2.button("Hủy", key="ts_huy_bot", width="stretch", on_click=_tat_sua)
    if save_top or save_bottom:
        values["TrangThai"] = step
        values["NamHoc"] = values.get("NamHoc") or nam_hoc
        dups = services.find_duplicates(ui.records(TUYEN_SINH), values, item_id)
        if ui.mutate(services.save_tuyen_sinh, storage, values, item_id,
                     success="Đã lưu thay đổi") is not None:
            if dups:
                st.toast(f"Lưu ý: có {len(dups)} liên hệ khác trùng họ tên và SĐT.",
                         icon=":material/content_copy:")
            S.ts_v += 1
            S.ts_sua_id = None  # lưu xong quay về chế độ xem
            st.rerun()


# ================================================================== trang
FILTER_KEYS = ("ts_q", "ts_khoi", "ts_chedo", "ts_nguon", "ts_sukien")


def clear_filters():
    S.ts_cham = False
    S.ts_q = ""
    S.ts_khoi = S.ts_chedo = S.ts_nguon = S.ts_sukien = "Tất cả"


def filters(step: str):
    for k in FILTER_KEYS:
        S.setdefault(k, "" if k == "ts_q" else "Tất cả")
    if qp.get("loc") == "cham":  # mở từ "Việc cần làm" ở Tổng quan
        S["ts_cham"] = True
        del qp["loc"]
    # thanh lọc gọn: tìm kiếm nổi bật · Bộ lọc (thu gọn) · kiểu hiển thị Thẻ / Bảng
    top = st.container(horizontal=True, vertical_alignment="center", gap="small", key="ts_loc")
    q = top.text_input("Tìm kiếm", key="ts_q", icon=":material/search:", width="stretch",
                       label_visibility="collapsed",
                       placeholder="Tìm tên học sinh, SĐT, người liên hệ (không dấu cũng được)")
    n_loc = sum(S[k] != "Tất cả" for k in FILTER_KEYS[1:])
    with top.popover("Bộ lọc" + (f" · {n_loc}" if n_loc else ""), icon=":material/tune:",
                     type="primary" if n_loc else "secondary"):
        khoi = st.selectbox("Khối", ["Tất cả", *KHOI], key="ts_khoi")
        che_do = st.selectbox("Chế độ", ["Tất cả", *CHE_DO], key="ts_chedo")
        nguons = [n for n in NGUON if n in set(ts["Nguon"])] + sorted(
            set(ts["Nguon"]) - set(NGUON) - {""})
        if S["ts_nguon"] not in ("Tất cả", *nguons):
            nguons.append(S["ts_nguon"])
        nguon = st.selectbox("Nguồn", ["Tất cả", *nguons], key="ts_nguon")
        su_kiens = sorted(set(ts["SuKien"]) - {""})
        if S["ts_sukien"] not in ("Tất cả", *su_kiens):
            su_kiens.append(S["ts_sukien"])
        su_kien = st.selectbox("Chi tiết sự kiện", ["Tất cả", *su_kiens],
                               key="ts_sukien") if su_kiens else S["ts_sukien"]
    top.segmented_control("Hiển thị", ["Thẻ", "Bảng"], key="ts_kieu", required=True,
                          default="Thẻ", label_visibility="collapsed",
                          help="Thẻ: xem nhanh từng em · Bảng: sắp xếp theo cột, chọn nhiều dòng")
    view = ts
    if step and step != "Tất cả":
        view = view[view["TrangThai"] == step]
    if khoi != "Tất cả":
        view = view[view["Khoi"] == khoi]
    if che_do != "Tất cả":
        view = view[view["CheDo"] == che_do]
    if nguon != "Tất cả":
        view = view[view["Nguon"] == nguon]
    if su_kien != "Tất cả":
        view = view[view["SuKien"] == su_kien]
    if q.strip():
        phone = services.phone_query(q)
        # có dấu hay không dấu đều tìm được; nhiều chữ không cần đúng thứ tự
        mask = services.khop_tim(view["HoTenHS"], q) | services.khop_tim(view["TenLienHe"], q)
        if phone:
            mask |= view["SDT"].str.contains(phone, regex=False)
        view = view[mask]
    if S.get("ts_cham"):
        view = view[services.tu_van_cham(view)]
        ui.chip_loc(f"Tư vấn quá {services.TU_VAN_CHAM_NGAY} ngày chưa chuyển bước", "ts_cham",
                    lambda: S.update(ts_cham=False), len(view))
    elif bool(q.strip()) or any(S[k] != "Tất cả" for k in FILTER_KEYS[1:]):
        st.button("Xóa bộ lọc", icon=":material/filter_alt_off:", type="tertiary",
                  on_click=clear_filters)
    return (view.sort_values(["NgayLienHe", "id"], ascending=False).reset_index(drop=True),
            (step, q, khoi, che_do, nguon, su_kien, bool(S.get("ts_cham"))))


def _chuyen_nhieu(view: pd.DataFrame, ids: list, buoc: str):
    """Chuyển bước hàng loạt: bỏ qua em đã ở bước đó; lỗi giữa chừng báo rõ đã xong bao nhiêu."""
    hien_tai = dict(zip(view["id"], view["TrangThai"]))
    try:
        with st.spinner(f"Đang chuyển {len(ids)} em sang {buoc}…"):
            xong, bo_qua = services.chuyen_buoc_nhieu(storage, ids, buoc, ui.current_user(),
                                                      hien_tai)
    except services.LoiGiuaChung as e:
        ui.invalidate()  # một phần đã ghi: tải lại để danh sách đúng với SharePoint
        ui.ghi_nhat_ky(f"Chuyển {e.xong}/{e.tong} em sang {buoc} (dừng vì lỗi)")
        S["ts_bang_loi"] = (e.xong, e.tong, buoc, e.loi)
        S.ts_v += 1
        st.rerun()
    ui.invalidate()
    ui.ghi_nhat_ky(f"Chuyển {xong} em sang {buoc}" + (f" (bỏ qua {bo_qua} em đã ở bước này)"
                                                        if bo_qua else ""))
    st.toast(f"Đã chuyển {xong} em sang {buoc}" + (f" · {bo_qua} em đã ở bước này" if bo_qua
                                                     else ""), icon=":material/check_circle:")
    S.ts_v += 1
    st.rerun()


def bang(view: pd.DataFrame):
    """Chế độ bảng: sắp xếp theo cột, chọn nhiều dòng để mở / xuất / chuyển bước hàng loạt."""
    hien = pd.DataFrame({
        "id": view["id"], "Học sinh": view["HoTenHS"], "Khối": view["Khoi"],
        "Bước": ui.tag_col(view["TrangThai"].replace("", "Tư vấn")), "Chế độ": view["CheDo"],
        "SĐT": view["SDT"], "Ngày liên hệ": pd.to_datetime(view["NgayLienHe"], errors="coerce"),
        "Nguồn": view["Nguon"], "Sự kiện": view["SuKien"]})
    chon = ui.bang_chon(hien, "ts_bang", {
        "Học sinh": st.column_config.TextColumn(width="medium", pinned=True),
        "Khối": st.column_config.TextColumn(width="small"), "Bước": ui.status_column(),
        "Ngày liên hệ": st.column_config.DateColumn(**ui.DATE_COL)})
    loi = S.pop("ts_bang_loi", None)
    if loi:  # lần chuyển trước dừng giữa chừng: giữ thông báo sau khi tải lại
        xong, tong, buoc_loi, e = loi
        st.warning(f"Đã chuyển **{xong}/{tong}** em sang **{buoc_loi}** thì bị lỗi kết nối. Bấm chuyển lần "
                   f"nữa (chọn lại nếu cần) — em đã chuyển sẽ được bỏ qua.",
                   icon=":material/sync_problem:")
        ui.error_state(e, compact=True)
    thanh = st.container(horizontal=True, vertical_alignment="center", gap="small")
    if not chon:
        thanh.caption(f"{len(hien)} liên hệ · tick ô đầu dòng để chọn; bấm tiêu đề cột để sắp xếp.")
        return
    thanh.markdown(f"**Đã chọn {len(chon)}**")
    if len(chon) == 1:
        thanh.button("Mở hồ sơ", icon=":material/open_in_full:", type="primary",
                     on_click=open_record, args=(chon[0],), key="ts_bang_mo")
    cols = {f.key: f.label for f in TUYEN_SINH.fields}
    ui.download_excel(f"Xuất Excel ({len(chon)})",
                      view[view["id"].isin(chon)][list(cols)].rename(columns=cols),
                      f"DataTuyenSinh_chon_{nam_hoc}.xlsx", container=thanh, key="ts_bang_xls")
    with thanh.popover("Chuyển bước", icon=":material/swap_horiz:"):
        buoc = st.selectbox("Chuyển sang", ["Tư vấn", "Nộp hồ sơ", "Nhập học"], key="ts_bang_buoc",
                            help="Rút hồ sơ cần lý do — làm từng em trong hồ sơ.")
        da_o = int((view[view["id"].isin(chon)]["TrangThai"].replace("", "Tư vấn") == buoc).sum())
        if da_o:
            st.caption(f"{da_o} em đã ở bước {buoc} — sẽ bỏ qua.")
        if st.button(f"Chuyển {len(chon) - da_o} em sang {buoc}", type="primary", key="ts_bang_go",
                     disabled=da_o == len(chon)):
            _chuyen_nhieu(view, chon, buoc)


@ui.dialog("Lưu trữ rút hồ sơ", width="large")
def luu_tru_rut_dialog():
    ui_rut_ho_so.render(storage, key="ts_rut")


def _loc_su_kien():
    clear_filters()
    S.ts_nguon = NGUON_SU_KIEN
    S.ts_step = "Tất cả"


def render_page():
    actions = ui.page_header("Data tuyển sinh", f"Liên hệ, tư vấn và hồ sơ tuyển sinh · năm học {nam_hoc}",
                             eyebrow="Tuyển sinh")
    export_slot = actions.container(width="content")
    if actions.button("Đã rút", icon=":material/inventory_2:",
                      help="Lưu trữ danh sách rút hồ sơ và lý do"):
        luu_tru_rut_dialog()
    add = actions.button("Thêm liên hệ", icon=":material/person_add:", type="primary",
                         shortcut="Alt+N", help="Phím tắt Alt+N")
    if add:
        new_contact_dialog()

    moi_sk, trung_sk = services.lien_he_su_kien(ui.records(TUYEN_SINH), nam_hoc)
    if moi_sk:
        c1, c2 = st.columns([4, 1], vertical_alignment="center")
        c1.info(f"**{len(moi_sk)} liên hệ mới** phụ huynh đăng ký qua biểu mẫu **Sự kiện tuyển sinh** "
                "chưa được tư vấn" + (f" · {len(trung_sk)} em trùng SĐT với liên hệ đã có "
                                      "(kiểm tra, xóa bớt bản trùng)" if trung_sk else "") + ".",
                icon=":material/event:")
        c2.button("Xem danh sách", icon=":material/filter_alt:", width="stretch",
                  on_click=_loc_su_kien, key="sk_xem")

    _thanh_hoan_tac()
    counts = ts["TrangThai"].value_counts()
    step = st.segmented_control(
        "Bước", ["Tất cả", *TRANG_THAI], default="Tất cả", required=True, key="ts_step",
        format_func=lambda s: f"{s}  {len(ts) if s == 'Tất cả' else int(counts.get(s, 0))}",
        label_visibility="collapsed")

    if ts.empty:
        ui.empty_state("person_search", "Chưa có liên hệ nào",
                       f"Năm học {nam_hoc} chưa có dữ liệu. Bấm **Thêm liên hệ** hoặc chọn "
                       "năm học khác ở thanh trên.")
        view = ts
    else:
        view, fstate = filters(step)
        if S.get("ts_kieu") == "Bảng":
            bang(view)
        else:
            ui.card_list(view, "ts", card, qp.get("id"), filter_state=fstate, cols=3)

    cols = {f.key: f.label for f in TUYEN_SINH.fields}
    ui.download_excel("Xuất Excel", view[list(cols)].rename(columns=cols),
                      f"DataTuyenSinh_{nam_hoc}.xlsx", container=export_slot, key="ts_export")


# ================================================================== cửa sổ hồ sơ
def _dong_ho_so():
    qp.clear()
    S.ts_sua_id = None


@ui.dialog("Hồ sơ tuyển sinh", width="large", on_dismiss=_dong_ho_so)
def ho_so_dialog(item_id: str):
    render_right(item_id)


# ================================================================== điều hướng
if qp.get("new"):
    del qp["new"]
    new_contact_dialog()
render_page()
ui.chay_mo_sau()
if qp.get("id") and not ui.dialog_da_mo():  # bấm tên học sinh -> mở hồ sơ, nền phía sau mờ đi
    ho_so_dialog(qp.get("id"))
