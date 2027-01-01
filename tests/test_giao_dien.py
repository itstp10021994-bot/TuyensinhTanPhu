"""Kiểm thử giao diện + nghiệp vụ mới (2.27.0) — dữ liệu giả, kho SQLite tạm.

- Unit: nhắc hạn bổ sung, cảnh báo trùng hồ sơ nhập học, bộ nhớ tạm cho thao tác hàng loạt.
- AppTest: chạy thật từng trang của app (không lỗi), Tổng quan nhắc quá hạn, tìm không dấu,
  chuyển bước nhanh + Hoàn tác, biểu mẫu công khai với mã hỏng, trang lỗi mạng (Xu hướng).
"""
from datetime import date, timedelta
from pathlib import Path

import pytest

from tuyensinh import services as sv
from tuyensinh.schema import NHAP_HOC, TUYEN_SINH
from tuyensinh.storage.local import LocalStorage

APP = str(Path(__file__).resolve().parent.parent / "app.py")
NAM = "2026-2027"
HS = {"NamHoc": NAM, "NgayLienHe": "2026-08-06", "Khoi": "10", "CheDo": "Nội trú"}


# ================================================================== unit
def _nh(hsdn: str, khoi="10") -> dict:
    return {"Khoi": khoi, "PhanHe": "", "HoSoDaNop": hsdn, "LaHSCu": ""}


def test_tinh_trang_bo_sung():
    hom_nay = date(2027, 1, 10)
    bs = lambda han: sv.ghi_ho_so(date(2026, 12, 1), {}, ["Giấy khai sinh"], han)  # noqa: E731
    assert sv.tinh_trang_bo_sung(_nh(bs(date(2027, 1, 9))), hom_nay) == sv.BS_QUA_HAN
    assert sv.tinh_trang_bo_sung(_nh(bs(date(2027, 1, 12))), hom_nay) == sv.BS_SAP_HAN
    assert sv.tinh_trang_bo_sung(_nh(bs(date(2027, 2, 1))), hom_nay) == sv.BS_THIEU
    # đã nhận đúng giấy tờ cần bổ sung -> không còn thiếu (dù hạn đã qua)
    xong = sv.ghi_ho_so(None, {"Giấy khai sinh": "Bản sao"}, ["Giấy khai sinh"], date(2027, 1, 1))
    assert sv.tinh_trang_bo_sung(_nh(xong), hom_nay) == ""
    # nhân viên xác nhận "Đã thu đủ" -> tôn trọng
    assert sv.tinh_trang_bo_sung(_nh(sv.ghi_ho_so(None, {}, du=True)), hom_nay) == ""


def test_trung_nhap_hoc():
    items = [{"id": "1", "NamHoc": NAM, "HoTen": "Nguyễn Văn An", "NgaySinh": "2011-05-02",
              "MaHocSinh": "HS001"}]
    d = {"NamHoc": NAM, "HoTen": " nguyễn  văn an ", "NgaySinh": date(2011, 5, 2)}
    assert len(sv.trung_nhap_hoc(items, d)) == 1                                  # tên + ngày sinh
    assert sv.trung_nhap_hoc(items, {**d, "NgaySinh": "2011-05-03"}) == []        # khác ngày sinh
    assert sv.trung_nhap_hoc(items, {**d, "HoTen": "Nguyễn Văn Ân"}) == []         # khác dấu
    assert len(sv.trung_nhap_hoc(items, {"NamHoc": NAM, "HoTen": "X", "MaHocSinh": "hs001"})) == 1
    assert sv.trung_nhap_hoc(items, {**d, "NamHoc": "2027-2028"}) == []            # khác năm học
    assert sv.trung_nhap_hoc(items, d, exclude_id="1") == []                       # chính nó


class _DemGoi:
    """Bọc Storage để đếm số lần đọc cả list (mỗi lần = một lượt gọi Power Automate)."""

    def __init__(self, base):
        self.b, self.doc = base, {}

    def __getattr__(self, n):
        return getattr(self.b, n)

    def list_items(self, name):
        self.doc[name] = self.doc.get(name, 0) + 1
        return self.b.list_items(name)


def test_chuyen_nhieu_chi_doc_list_nhap_hoc_mot_lan(tmp_path):
    k = LocalStorage(tmp_path / "t.sqlite3")
    ids = [sv.save_tuyen_sinh(k, {**HS, "HoTenHS": f"Học Sinh {i}", "SDT": f"090123456{i}"})["id"]
           for i in range(5)]
    dem = _DemGoi(k)
    assert sv.chuyen_buoc_nhieu(dem, ids, "Nhập học") == (5, 0)
    assert dem.doc.get(NHAP_HOC.name, 0) == 1          # trước đây: 5 lần (mỗi em một lần)
    assert len(k.list_items(NHAP_HOC.name)) == 5       # mỗi em đúng một hồ sơ nhập học
    # chạy lại: em đã ở Nhập học được bỏ qua, không tạo trùng
    hien = {i: k.get_item(TUYEN_SINH.name, i)["TrangThai"] for i in ids}
    assert sv.chuyen_buoc_nhieu(dem, ids, "Nhập học", "", hien) == (0, 5)
    assert len(k.list_items(NHAP_HOC.name)) == 5


def test_nho_danh_sach_thay_ban_ghi_vua_tao(tmp_path):
    k = sv.NhoDanhSach(LocalStorage(tmp_path / "t.sqlite3"))
    assert k.list_items(TUYEN_SINH.name) == []
    r = k.create_item(TUYEN_SINH.name, {"HoTenHS": "A", "NamHoc": NAM})
    k.update_item(TUYEN_SINH.name, r["id"], {"Khoi": "6"})
    assert [(x["HoTenHS"], x["Khoi"]) for x in k.list_items(TUYEN_SINH.name)] == [("A", "6")]
    k.delete_item(TUYEN_SINH.name, r["id"])
    assert k.list_items(TUYEN_SINH.name) == []


# ================================================================== AppTest (chạy thật app)
@pytest.fixture(scope="module")
def app_env(tmp_path_factory):
    import streamlit as st

    db = tmp_path_factory.mktemp("app") / "app.sqlite3"
    k = LocalStorage(db)
    an = sv.save_tuyen_sinh(k, {**HS, "HoTenHS": "Nguyễn Văn An", "SDT": "0901111111"})
    binh = sv.save_tuyen_sinh(k, {**HS, "HoTenHS": "Trần Thị Bình", "SDT": "0902222222"})
    sv.set_trang_thai(k, binh["id"], "Nhập học")
    nh = sv.nhap_hoc_of(k, binh["id"])
    qua_han = date.today() - timedelta(days=2)
    k.update_item(NHAP_HOC.name, nh["id"], {"HoSoDaNop": sv.ghi_ho_so(
        date.today() - timedelta(days=20), {}, ["Giấy khai sinh"], qua_han)})
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("BACKEND", "local")
        mp.setenv("LOCAL_DB", str(db))
        mp.setenv("COOKIE_SECRET", "kiem-thu")
        mp.setenv("NAM_HOC_MAC_DINH", NAM)
        from tuyensinh import xu_huong
        # không gọi mạng khi kiểm thử: địa chỉ số liệu trỏ vào cổng đóng -> lỗi kết nối ngay
        mp.setenv("XU_HUONG_URL", "http://127.0.0.1:9/xu-huong.json")
        xu_huong._DEM.clear()
        st.cache_resource.clear()
        st.cache_data.clear()
        yield {"an": an, "binh": binh}
        st.cache_resource.clear()
        st.cache_data.clear()


def _app():
    from streamlit.testing.v1 import AppTest

    return AppTest.from_file(APP, default_timeout=60)


def _loi(at) -> list[str]:
    return [e.message for e in at.exception]


TRANG = ["views/data_tuyen_sinh.py", "views/su_kien.py", "views/email_phhs.py",
         "views/ho_so_nhap_hoc.py", "views/giay_to.py", "views/xu_huong.py", "views/noi_tru.py",
         "views/bao_cao.py", "views/cai_dat.py"]


def test_moi_trang_chay_khong_loi(app_env):
    at = _app().run()
    assert not _loi(at), _loi(at)
    for p in TRANG:
        at.switch_page(p).run()
        assert not _loi(at), (p, _loi(at))


def test_tong_quan_nhac_qua_han_bo_sung(app_env):
    at = _app().run()
    html = " ".join(h.proto.body for h in at.get("html"))
    assert "Quá hạn bổ sung giấy tờ" in html
    from urllib.parse import parse_qs

    lk = [parse_qs(p.proto.query_string or "") for p in at.get("page_link")
          if "ho-so-nhap-hoc" in p.proto.page]
    assert {"gt": [sv.BS_QUA_HAN]} in lk, lk      # bấm là mở Hồ sơ nhập học đã lọc sẵn


def test_loc_qua_han_tu_duong_dan(app_env):
    at = _app().run()
    at.query_params["gt"] = sv.BS_QUA_HAN
    at.switch_page("views/ho_so_nhap_hoc.py").run()
    assert not _loi(at), _loi(at)
    assert at.session_state["nh_gt"] == sv.BS_QUA_HAN
    ten = [b.label for b in at.button]
    assert "Trần Thị Bình" in ten and "Nguyễn Văn An" not in ten


def test_tim_khong_dau_va_chuyen_nhanh_hoan_tac(app_env):
    at = _app().run()
    at.switch_page("views/data_tuyen_sinh.py").run()
    at.text_input(key="ts_q").input("nguyen an").run()
    ten = [b.label for b in at.button]
    assert "Nguyễn Văn An" in ten and "Trần Thị Bình" not in ten
    rid = app_env["an"]["id"]
    at.button(key=f"nhanh_{rid}").click().run()                       # Tư vấn -> Nộp hồ sơ
    assert not _loi(at), _loi(at)
    assert at.session_state["ts_hoan_tac"]["id"] == rid
    assert LocalStorage_get(rid)["TrangThai"] == "Nộp hồ sơ"
    at.button(key="ts_undo").click().run()                            # Hoàn tác
    assert not _loi(at), _loi(at)
    assert LocalStorage_get(rid)["TrangThai"] == "Tư vấn"
    assert "ts_hoan_tac" not in at.session_state
    # 2.32.0: hồ sơ nhập học vừa tạo khi Nộp hồ sơ (chưa ghi gì) bị xóa theo khi hoàn tác
    import os

    assert sv.nhap_hoc_of(LocalStorage(Path(os.environ["LOCAL_DB"])), rid) is None


def LocalStorage_get(rid):
    import os

    return LocalStorage(Path(os.environ["LOCAL_DB"])).get_item(TUYEN_SINH.name, rid)


def test_xu_huong_loi_mang_bao_than_thien(app_env):
    at = _app().run()
    at.switch_page("views/xu_huong.py").run()
    assert not _loi(at), _loi(at)
    html = " ".join(h.proto.body for h in at.get("html"))
    assert "Chưa tải được số liệu xu hướng" in html          # trạng thái lỗi thân thiện
    assert any(b.label == "Thử lại" for b in at.button)


@pytest.mark.parametrize("q", ["em", "dk"])
def test_bieu_mau_cong_khai_ma_hong(app_env, q):
    at = _app()
    at.query_params[q] = "ma-hong.khong-hop-le"
    at.run()
    assert not _loi(at), _loi(at)
    html = " ".join(h.proto.body for h in at.get("html"))
    assert "Không mở được biểu mẫu" in html      # báo rõ cho phụ huynh / GVCN, không vỡ trang


# ================================================================== 2.29.0 — bố cục mới
def test_tu_van_cham_va_thieu_tin():
    import pandas as pd

    ts = pd.DataFrame({"TrangThai": ["Tư vấn", "", "Nộp hồ sơ", "Tư vấn"],
                       "NgayLienHe": ["2026-12-01", "2026-12-10", "2026-11-01", "2026-12-30"]})
    m = sv.tu_van_cham(ts, date(2027, 1, 1))
    assert list(m) == [True, True, False, False]   # bước trống = Tư vấn; 30/12 chưa quá 14 ngày
    assert sv.tu_van_cham(ts.iloc[0:0]).empty
    assert sv.ho_so_thieu_tin(pd.DataFrame()).empty


def test_tong_quan_viec_can_lam_mo_dung_bo_loc(app_env):
    from urllib.parse import parse_qs

    at = _app().run()
    assert not _loi(at), _loi(at)
    loc = [(p.proto.page, parse_qs(p.proto.query_string or "")) for p in at.get("page_link")]
    assert ("ho-so-nhap-hoc", {"gt": [sv.BS_QUA_HAN]}) in loc
    assert not any(q.get("loc") == ["cham"] for _, q in loc)           # 2.32.2: đã bỏ ô này
    assert ("ho-so-nhap-hoc", {"loc": ["thieu_tin"]}) in loc


def test_data_ts_loc_tu_van_cham_va_bo_loc(app_env):
    at = _app().run()
    at.query_params["loc"] = "cham"
    at.switch_page("views/data_tuyen_sinh.py").run()
    assert not _loi(at), _loi(at)
    ten = [b.label for b in at.button]
    assert "Nguyễn Văn An" in ten and "Trần Thị Bình" not in ten      # chỉ em Tư vấn quá 14 ngày
    assert any("Đang lọc" in m.value for m in at.markdown)
    at.button(key="chip_x_ts_cham").click().run()                      # Bỏ lọc
    ten = [b.label for b in at.button]
    assert "Nguyễn Văn An" in ten and "Trần Thị Bình" in ten


def test_menu_theo_hanh_trinh(app_env):
    import re

    src = Path(APP).read_text(encoding="utf-8")
    nhom = re.search(r"_NHOM = \[(.*?)\]\n", src, re.S).group(1)
    assert [n for n in re.findall(r'\("([^"]*)"', nhom)] == ["", "Tuyển sinh", "Học sinh",
                                                              "Phân tích", "Hệ thống"]


# ================================================================== 2.30.0 — biểu mẫu GVCN
def _ma_gvcn(lop=None):
    import os

    from tuyensinh import cap_nhat_email as CE
    return CE.tao_ma(NAM, date.today() + timedelta(days=10), os.environ["COOKIE_SECRET"], lop)


def _them_lop(app_env, lop="10A1"):
    import os

    k = LocalStorage(Path(os.environ["LOCAL_DB"]))
    nh = sv.nhap_hoc_of(k, app_env["binh"]["id"])
    k.update_item(NHAP_HOC.name, nh["id"], {"LopHoc": lop})


def test_gvcn_duong_dan_rieng_vao_thang_lop(app_env):
    import streamlit as st

    _them_lop(app_env)
    st.cache_data.clear()
    st.cache_resource.clear()  # bản đệm danh sách của app (ui.records) nằm ở cache_resource
    at = _app()
    at.query_params["em"] = _ma_gvcn("10A1")
    at.run()
    assert not _loi(at), _loi(at)
    html = " ".join(h.proto.body for h in at.get("html"))
    assert "lớp <b>10A1</b>" in html and not at.selectbox          # không có ô chọn lớp
    assert not [t for t in at.text_input if "PIN" in t.label]       # không hỏi PIN


def test_gvcn_duong_dan_chung_phai_nhap_pin(app_env):
    import os

    import streamlit as st

    from tuyensinh import cap_nhat_email as CE
    _them_lop(app_env)
    st.cache_data.clear()
    st.cache_resource.clear()  # bản đệm danh sách của app (ui.records) nằm ở cache_resource
    ma = _ma_gvcn()
    at = _app()
    at.query_params["em"] = ma
    at.run()
    assert not _loi(at), _loi(at)
    assert not at.selectbox                                          # chưa nhập PIN: chưa thấy lớp
    pin = [t for t in at.text_input if "PIN" in t.label][0]
    pin.input("000000" if CE.ma_pin(ma, os.environ["COOKIE_SECRET"]) != "000000" else "111111")
    at.button[0].click().run()
    assert at.error and not at.selectbox                             # sai PIN
    pin = [t for t in at.text_input if "PIN" in t.label][0]
    pin.input(CE.ma_pin(ma, os.environ["COOKIE_SECRET"]))
    at.button[0].click().run()
    assert not _loi(at), _loi(at)
    assert at.selectbox and "10A1" in at.selectbox[0].options        # đúng PIN: chọn lớp


def test_hoan_tat_thu_tuc_roi_nhap_hoc(app_env):
    """Nộp hồ sơ -> em ở Hoàn tất thủ tục -> bấm Nhập học trên thẻ -> sang Chính thức nhập học."""
    import os

    k = LocalStorage(Path(os.environ["LOCAL_DB"]))
    cuong = sv.save_tuyen_sinh(k, {**HS, "HoTenHS": "Lê Văn Cường", "SDT": "0903333333"})
    sv.set_trang_thai(k, cuong["id"], "Nộp hồ sơ")
    nh = sv.nhap_hoc_of(k, cuong["id"])
    import streamlit as st

    st.cache_resource.clear()  # ghi thẳng vào kho: bỏ bản nhớ đệm danh sách của app
    at = _app().run()
    at.switch_page("views/ho_so_nhap_hoc.py").run()
    assert not _loi(at), _loi(at)
    assert at.session_state["nh_nhom"] == sv.NHOM_THU_TUC
    ten = [b.label for b in at.button]
    assert "Lê Văn Cường" in ten and "Trần Thị Bình" not in ten   # Bình đã Nhập học trước đó
    at.button(key=f"nhanh_nhap_{nh['id']}").click().run()         # Nhập học trên thẻ -> hỏi lại
    assert not _loi(at), _loi(at)
    at.button(key=f"nh_ok_{nh['id']}").click().run()              # Vẫn nhập học (chưa đóng phí)
    assert not _loi(at), _loi(at)
    assert k.get_item(NHAP_HOC.name, nh["id"])["TinhTrangHS"] == sv.DA_NHAP_HOC
    assert k.get_item(TUYEN_SINH.name, cuong["id"])["TrangThai"] == "Nhập học"
    at.segmented_control(key="nh_nhom").set_value(sv.NHOM_CHINH_THUC).run()
    ten = [b.label for b in at.button]
    assert "Lê Văn Cường" in ten and "Trần Thị Bình" in ten
