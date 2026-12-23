"""Xu hướng: mọi người và báo chí đang quan tâm gì về giáo dục (số liệu công khai, repo trend)."""
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from tuyensinh import bieu_do as BD
from tuyensinh import ui
from tuyensinh import xu_huong as XH

ui.page_header("Xu hướng", "Mọi người và báo chí đang quan tâm gì về giáo dục — số liệu công khai, "
               "tự cập nhật mỗi 3 giờ", eyebrow="Tuyển sinh")

data, loi = XH.tai()
if data is None:
    ui.empty_state("cloud_off", "Chưa tải được số liệu xu hướng",
                   "Kiểm tra kết nối mạng rồi thử lại sau 1 phút. Các trang khác vẫn dùng bình thường.")
    st.button("Thử lại", icon=":material/refresh:")
    st.stop()

luc = datetime.fromisoformat(data["generated_at"])
gio = (datetime.now(timezone.utc) - luc).total_seconds() / 3600
if loi or gio > 12:
    st.warning(f"Đang hiện số liệu cũ, cập nhật lúc {luc:%H:%M %d/%m/%Y}.", icon=":material/history:")

with st.container(horizontal=True, vertical_alignment="bottom", key="xh_loc"):
    n = st.segmented_control("Khoảng thời gian", [7, 14, 30], default=30, key="xh_ngay",
                             format_func=lambda d: f"{d} ngày", required=True)
    chu_de = st.selectbox("Chủ đề", [XH.TAT_CA, *(t["name"] for t in data["topics"])],
                          key="xh_chu_de", width=300)

bao = XH.ky(data, XH.chuoi_bao(data, chu_de), n, data["news_from"])
wk = XH.ky(data, XH.wiki(XH.chon(data, chu_de)), n)
vd = XH.bang_video(data, chu_de, n)
tu_khoa = XH.bang_tu_khoa(data, chu_de, n)
so = lambda v: f"{v:,.0f}".replace(",", ".")  # noqa: E731

k = ui.kpi_row(4, key="xh_kpis")
ui.kpi(k[0], "Bài báo", so(bao["so"]), XH.chu_doi(bao["doi"]))
ui.kpi(k[1], "Lượt xem YouTube", so(int(vd["Lượt xem"].sum())), f"{len(vd)} video")
ui.kpi(k[2], "Từ khóa nổi bật", tu_khoa["Từ khóa"][0] if len(tu_khoa) else "—",
       f"{so(tu_khoa['Số bài'][0])} bài" if len(tu_khoa) else None)
ui.kpi(k[3], "Cập nhật lúc", f"{luc:%H:%M}", f"{luc:%d/%m/%Y}")


def duong(kq: dict, ten: str, key: str):
    if not kq["ngay"]:
        ui.empty_state("show_chart", "Chủ đề này không theo dõi Wikipedia", "")
        return
    if not kq["so"]:
        ui.empty_state("show_chart", "Chưa có số liệu", "Chọn chủ đề hoặc khoảng thời gian khác.")
        return
    BD.ve({"kind": "area", "data": pd.DataFrame({"Ngày": pd.to_datetime(kq["ngay"]),
                                                 ten: kq["gia_tri"]}), "x": "Ngày", "y": ten},
          height=240, key=key)


PCT = st.column_config.NumberColumn(format="%+.0f%%", help="So với kỳ liền trước cùng độ dài. Để "
                                    "trống khi kỳ trước chưa đủ số liệu.")


def bang(df: pd.DataFrame, cfg: dict, cao: int = 460):
    st.dataframe(df, hide_index=True, width="stretch", column_config=cfg,
                 row_height=34, placeholder="—",
                 height=min(cao, 37 + 34 * len(df)))


c1, c2 = st.columns(2, gap="medium")
with c1, ui.section("Báo chí đưa tin mỗi ngày", f"{chu_de} · số bài có từ khóa trong tiêu đề"):
    duong(bao, "Số bài", "xh_bao")
with c2, ui.section("Video YouTube được xem nhiều", f"{chu_de} · đăng trong {n} ngày qua, các kênh báo "
                    "chí và giáo dục"):
    if vd.empty:
        ui.empty_state("smart_display", "Chưa có video nào", "Chọn chủ đề hoặc khoảng thời gian khác.")
    else:
        bang(vd, {"Video": st.column_config.TextColumn(width="medium"),
                  "Lượt xem": st.column_config.NumberColumn(format="localized"),
                  "Đăng lúc": st.column_config.DatetimeColumn(format="DD/MM", width="small"),
                  "Mở": st.column_config.LinkColumn(display_text="Xem", width="small")}, 245)

with ui.section("So sánh các chủ đề", "Luôn hiện đủ mọi chủ đề"):
    cd = XH.bang_chu_de(data, n)
    bang(cd, {"Số bài": st.column_config.ProgressColumn(format="localized", min_value=0,
                                                        max_value=max(int(cd["Số bài"].max()), 1)),
              "Lượt xem YouTube": st.column_config.NumberColumn(format="localized"),
              "Thay đổi": PCT})

c1, c2 = st.columns([1.2, 1], gap="medium")
with c1, ui.section("Từ khóa trên báo chí", "Số bài có từ khóa trong tiêu đề"):
    if tu_khoa.empty:
        ui.empty_state("search_off", "Chưa có từ khóa nào", "Chọn khoảng thời gian dài hơn.")
    else:
        bang(tu_khoa, {"Diễn biến": st.column_config.LineChartColumn(width="small", y_min=0),
                       "Thay đổi": PCT}, 829)
with c2:
    with ui.section("Mọi người thường tìm gì", "Gợi ý tìm kiếm của Google tại Việt Nam — tham khảo "
                    "khi viết bài truyền thông"):
        goi_y = XH.bang_goi_y(data, chu_de)
        if goi_y.empty:
            ui.empty_state("search_off", "Chưa có gợi ý", "")
        else:
            bang(goi_y, {"Từ gốc": st.column_config.TextColumn(width=150),
                         "Mọi người thường tìm": st.column_config.ListColumn(width="large")}, 250)
    with ui.section("Giáo dục trên Google Trends", "Từ khóa từng lọt top tìm kiếm ở cả nước hoặc 15 tỉnh, "
                    "thành, 30 ngày"):
        th = XH.bang_thinh_hanh(data)
        if th.empty:
            st.caption("Chưa có từ khóa giáo dục nào lọt top kể từ khi bắt đầu theo dõi.")
        else:
            bang(th, {"Lượt tìm (ước tính)": st.column_config.NumberColumn(format="localized"),
                      "Lần cuối thấy": st.column_config.DatetimeColumn(format="DD/MM HH:mm")}, 200)
    with ui.section("Đang được tìm nhiều trên Google", "Lượt tìm ước tính tối thiểu, mọi lĩnh vực, "
                    "hiện tại · dấu — là không lọt top · không theo bộ lọc"):
        lt = XH.bang_luot_tim(data)
        if lt.empty:
            ui.empty_state("search_off", "Chưa có số liệu Google Trends", "")
        else:
            bang(lt, {c: st.column_config.NumberColumn(format="localized", width="small")
                      for c in ("TP.HCM", "Cả nước")}, 250)

c1, c2 = st.columns([1.2, 1], gap="medium")
with c1, ui.section("Ứng dụng học tập được tải nhiều", "App Store Việt Nam, mục Giáo dục, ứng dụng "
                    "miễn phí · không theo bộ lọc"):
    ud = XH.bang_ung_dung(data)
    if ud.empty:
        ui.empty_state("apps", "Chưa có bảng xếp hạng", "")
    else:
        bang(ud, {"Hạng": st.column_config.NumberColumn(width="small"),
                  "Thay đổi": st.column_config.NumberColumn(format="%+d", width="small",
                                                            help="Số bậc so với 7 ngày trước"),
                  "Mở": st.column_config.LinkColumn(display_text="Xem", width="small")}, 278)
with c2, ui.section("Lượt tra cứu Wikipedia mỗi ngày", f"{chu_de} · nguồn tham khảo thêm"):
    duong(wk, "Lượt xem", "xh_wiki")

with ui.section("Bài viết mới nhất"):
    bv = XH.bang_bai_viet(data, chu_de)
    if bv.empty:
        ui.empty_state("newspaper", "Chưa có bài viết gần đây", "Chọn chủ đề khác.")
    else:
        bang(bv, {"Tiêu đề": st.column_config.TextColumn(width="large"),
                  "Đăng lúc": st.column_config.DatetimeColumn(format="DD/MM HH:mm", width="small"),
                  "Mở": st.column_config.LinkColumn(display_text="Đọc bài", width="small")})

st.caption(":material/info: Biểu đồ dừng ở hôm qua vì hôm nay chưa trọn ngày; Wikipedia chậm 1–2 "
           "ngày. Số bài là mẫu để so sánh, không phải tổng tuyệt đối. Những ngày trước 23/12/2026 "
           "được tải bù một lần nên mức tăng trong 1–2 tháng đầu có thể cao hơn thực tế.")
