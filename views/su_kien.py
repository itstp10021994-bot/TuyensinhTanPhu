"""Sự kiện tuyển sinh: tạo biểu mẫu đăng ký (đường dẫn + mã QR) cho phụ huynh tại từng sự kiện;
đăng ký ghi thẳng vào Data_TuyenSinh (Nguồn = Sự kiện tuyển sinh, Chi tiết sự kiện = tên)."""
import streamlit as st

from tuyensinh import ui, ui_su_kien
from tuyensinh.schema import NGUON_SU_KIEN, TUYEN_SINH

S = st.session_state
nam_hoc = ui.nam_hoc()
ui.page_header("Sự kiện tuyển sinh", "Tạo biểu mẫu đăng ký cho phụ huynh tại ngày hội, buổi tư "
               "vấn — đường dẫn và mã QR", eyebrow="Tuyển sinh")

ts = ui.df(TUYEN_SINH)
bang = ui_su_kien.bang_su_kien(ts)
nam = bang[bang["Năm học"] == nam_hoc]
k = ui.kpi_row(4, key="sk_kpis")
ui.kpi(k[0], f"Sự kiện năm {nam_hoc}", len(nam))
ui.kpi(k[1], "Phụ huynh đăng ký", int(nam["Số đăng ký"].sum()),
       f"{int(nam['Xác nhận tham gia'].sum())} xác nhận tham gia")
ui.kpi(k[2], "Chưa tư vấn", int(nam["Chưa tư vấn"].sum()))
ui.kpi(k[3], "Đã nhập học", int(nam["Nhập học"].sum()))

with ui.section("Tạo biểu mẫu", "Nhập tên sự kiện → app tạo đường dẫn và mã QR. Phụ huynh quét "
                "mã, điền trên điện thoại; đăng ký vào thẳng Data tuyển sinh."):
    ui_su_kien.tao_bieu_mau()


def _xem(ten: str, nam: str):
    """Mở Data tuyển sinh đúng năm học, lọc đúng sự kiện."""
    S.ts_q, S.ts_khoi, S.ts_chedo = "", "Tất cả", "Tất cả"
    S.ts_nguon, S.ts_sukien, S.ts_step = NGUON_SU_KIEN, ten, "Tất cả"
    S["nam_hoc"] = nam
    S["_sk_mo"] = True


with ui.section("Các sự kiện", "Số phụ huynh đăng ký và kết quả tuyển sinh theo từng sự kiện "
                "(mọi năm học)."):
    if bang.empty:
        ui.empty_state("event", "Chưa có đăng ký nào",
                       "Tạo biểu mẫu ở trên và gửi cho phụ huynh tại sự kiện.")
    else:
        st.dataframe(bang, hide_index=True, width="stretch",
                     height=min(38 + 35 * len(bang), 420),
                     column_config={"Chi tiết sự kiện": st.column_config.TextColumn(
                         width="large")})
        c1, c2 = st.columns([3, 1.2], vertical_alignment="bottom")
        chon = c1.selectbox("Xem danh sách phụ huynh của sự kiện", range(len(bang)),
                            format_func=lambda i: f"{bang.iloc[i]['Chi tiết sự kiện']} · "
                                                  f"{bang.iloc[i]['Năm học']}", key="sk_chon")
        r = bang.iloc[chon]
        ten = r["Chi tiết sự kiện"]
        # đổi năm học / bộ lọc trong callback (chạy trước khi vẽ ô chọn năm học)
        c2.button("Mở trong Data tuyển sinh", icon=":material/person_search:", width="stretch",
                  key="sk_mo", on_click=_xem,
                  args=(ten if ten != "(không ghi tên)" else "Tất cả", r["Năm học"]))
        if S.pop("_sk_mo", False):
            st.switch_page("views/data_tuyen_sinh.py")
