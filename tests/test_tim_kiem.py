"""Tìm kiếm không dấu + so trùng họ tên khi thêm liên hệ (dữ liệu giả)."""
import unicodedata

import pandas as pd

from tuyensinh import services as sv

DF = pd.DataFrame({"id": ["1", "2", "3", "4"],
                   "HoTen": ["Nguyễn Văn An", "Lê Thiên Ân", "Lê Thiên An", "Đặng Đức Minh"],
                   "MaHS": ["HS01", "HS02", "HS03", "HS04"], "SDT": ["0901", "0902", "0903", "0904"]})


def ids(df):
    return list(df["id"])


def test_bo_dau():
    assert sv.bo_dau("  Đặng   ĐỨC Minh ") == "dang duc minh"
    assert sv.co_dau("Lê") and not sv.co_dau("le thien an")


def test_khop_tim_khong_dau_va_khong_can_thu_tu():
    s = DF["HoTen"]
    assert ids(DF[sv.khop_tim(s, "nguyen van")]) == ["1"]
    assert ids(DF[sv.khop_tim(s, "an nguyen")]) == ["1"]            # đảo thứ tự
    assert ids(DF[sv.khop_tim(s, "dang duc")]) == ["4"]             # đ -> d
    assert ids(DF[sv.khop_tim(s, "Văn An")]) == ["1"]               # có dấu: như cũ
    # gõ CÓ dấu thì không nới ra tên khác dấu
    assert ids(DF[sv.khop_tim(s, "Thiên Ân")]) == ["2"]


def test_tim_ho_so_giu_uu_tien_chinh_xac():
    # có dấu, đủ họ tên -> đúng một em (hành vi cũ giữ nguyên)
    v, ok = sv.tim_ho_so(DF, "Lê Thiên An", ("HoTen",), ("MaHS",), ("SDT",))
    assert ids(v) == ["3"] and ok
    # không dấu, đủ họ tên -> hai em trùng khi bỏ dấu, vẫn "chính xác"
    v, ok = sv.tim_ho_so(DF, "le thien an", ("HoTen",), ("MaHS",), ("SDT",))
    assert sorted(ids(v)) == ["2", "3"] and ok
    # không dấu, một chữ
    v, ok = sv.tim_ho_so(DF, "duc", ("HoTen",))
    assert ids(v) == ["4"] and ok
    # không dấu, một phần tên -> gần đúng
    v, ok = sv.tim_ho_so(DF, "nguyen va", ("HoTen",))
    assert ids(v) == ["1"] and not ok
    # mã học sinh và SĐT như cũ
    assert ids(sv.tim_ho_so(DF, "hs04", ("HoTen",), ("MaHS",))[0]) == ["4"]
    assert ids(sv.tim_ho_so(DF, "0902", ("HoTen",), (), ("SDT",))[0]) == ["2"]


def test_trung_bat_ca_khoang_trang_va_unicode_khac_kieu():
    items = [{"id": "a", "NamHoc": "2026-2027", "SDT": "0901 234 567", "HoTenHS": "Nguyễn Văn An"}]
    nfd = unicodedata.normalize("NFD", "nguyễn  văn   an ")  # dán từ Zalo/Excel: dấu tách rời
    assert len(sv.find_duplicates(items, {"NamHoc": "2026-2027", "SDT": "0901234567",
                                          "HoTenHS": nfd})) == 1
    # khác dấu là HS khác -> không báo trùng
    assert sv.find_duplicates(items, {"NamHoc": "2026-2027", "SDT": "0901234567",
                                      "HoTenHS": "Nguyễn Văn Ân"}) == []
    # khác năm học -> không trùng
    assert sv.find_duplicates(items, {"NamHoc": "2027-2028", "SDT": "0901234567",
                                      "HoTenHS": "Nguyễn Văn An"}) == []


# ---------------------------------------------------------------- chuyển bước hàng loạt
import pytest  # noqa: E402

from tuyensinh.schema import NHAP_HOC  # noqa: E402
from tuyensinh.storage.local import LocalStorage  # noqa: E402

HS = {"NamHoc": "2026-2027", "NgayLienHe": "2026-08-06", "Khoi": "10", "CheDo": "Nội trú"}


@pytest.fixture
def kho(tmp_path):
    k = LocalStorage(tmp_path / "t.sqlite3")
    ids = [sv.save_tuyen_sinh(k, {**HS, "HoTenHS": f"Học Sinh {i}", "SDT": f"090123456{i}"})["id"]
           for i in range(4)]
    return k, ids


def test_chuyen_nhieu_bo_qua_em_da_o_buoc_do(kho):
    k, ids = kho
    sv.set_trang_thai(k, ids[0], "Nhập học")
    hien = {i: k.get_item("Data_TuyenSinh", i)["TrangThai"] for i in ids}
    assert sv.chuyen_buoc_nhieu(k, ids, "Nhập học", "thu", hien) == (3, 1)
    assert all(k.get_item("Data_TuyenSinh", i)["TrangThai"] == "Nhập học" for i in ids)
    assert len(k.list_items(NHAP_HOC.name)) == 4  # mỗi em đúng một hồ sơ nhập học


def test_chuyen_nhieu_loi_giua_chung_bao_so_da_xong(kho, monkeypatch):
    k, ids = kho
    goc, dem = sv.set_trang_thai, {"n": 0}

    def hong_o_em_thu_3(storage, i, buoc, **kw):
        dem["n"] += 1
        if dem["n"] == 3:
            raise ConnectionError("mất mạng")
        return goc(storage, i, buoc, **kw)

    monkeypatch.setattr(sv, "set_trang_thai", hong_o_em_thu_3)
    with pytest.raises(sv.LoiGiuaChung) as e:
        sv.chuyen_buoc_nhieu(k, ids, "Nộp hồ sơ")
    assert (e.value.xong, e.value.tong) == (2, 4)
    monkeypatch.setattr(sv, "set_trang_thai", goc)
    # bấm lại: chỉ chuyển nốt 2 em còn lại
    hien = {i: k.get_item("Data_TuyenSinh", i)["TrangThai"] for i in ids}
    assert sv.chuyen_buoc_nhieu(k, ids, "Nộp hồ sơ", "", hien) == (2, 2)


def test_chuyen_nhieu_khong_cho_rut_ho_so(kho):
    k, ids = kho
    with pytest.raises(ValueError, match="lý do"):
        sv.chuyen_buoc_nhieu(k, ids, "Rút hồ sơ")


# ---------------------------------------------------------------- ô tìm chung (khắp app)
def test_khop_chuoi():
    assert sv.khop_chuoi("Đặng Đức Minh · 10A1", "dang 10a1")
    assert sv.khop_chuoi("Đặng Đức Minh · 10A1", "minh dang")      # không cần thứ tự
    assert sv.khop_chuoi("Đặng Đức Minh", "Đức Minh")               # có dấu: đúng cụm
    assert not sv.khop_chuoi("Lê Thiên An", "Thiên Ân")             # có dấu khác -> không
    assert sv.khop_chuoi("bất kỳ", "  ")                            # ô trống: không lọc


def test_loc_bang():
    df = pd.DataFrame({"Họ tên": ["Nguyễn Văn An", "Trần Thị Bình"], "Lớp": ["10A1", "11B2"],
                       "Email": ["an@gmail.com", "binh@yahoo.com"]})
    assert list(sv.loc_bang(df, "tran binh")["Lớp"]) == ["11B2"]
    assert list(sv.loc_bang(df, "gmail")["Lớp"]) == ["10A1"]
    assert list(sv.loc_bang(df, "an", ["Họ tên"])["Lớp"]) == ["10A1"]   # "an" không ra "Trần"
    assert list(sv.loc_bang(df, "nguy va")["Lớp"]) == ["10A1"]           # gõ dở đầu chữ
    assert list(sv.loc_bang(df, "1b")["Lớp"]) == []                       # không khớp giữa chữ
    assert list(sv.loc_bang(pd.DataFrame({"SĐT": ["0901234567"]}), "2345")["SĐT"]) == ["0901234567"]
    assert len(sv.loc_bang(df, "")) == 2


# ---------------------------------------------------------------- chuyển bước nhanh trên thẻ + hoàn tác
def test_hoan_tac_tra_lai_buoc_va_nguoi_nhan(kho):
    k, ids = kho
    i = ids[0]
    k.update_item("Data_TuyenSinh", i, {"NguoiNhanHoSo": ""})
    sv.set_trang_thai(k, i, "Nộp hồ sơ", nguoi="Cô Lan")
    assert k.get_item("Data_TuyenSinh", i)["NguoiNhanHoSo"] == "Cô Lan"
    sv.hoan_tac_buoc(k, i, "Nộp hồ sơ", "Tư vấn", "")
    sau = k.get_item("Data_TuyenSinh", i)
    assert sau["TrangThai"] == "Tư vấn" and (sau.get("NguoiNhanHoSo") or "") == ""


def test_hoan_tac_tu_choi_khi_da_doi_buoc_khac(kho):
    k, ids = kho
    sv.set_trang_thai(k, ids[1], "Nộp hồ sơ")
    sv.set_trang_thai(k, ids[1], "Nhập học")  # người khác đã chuyển tiếp
    with pytest.raises(ValueError, match="bước khác"):
        sv.hoan_tac_buoc(k, ids[1], "Nộp hồ sơ", "Tư vấn")
    with pytest.raises(ValueError, match="Nộp hồ sơ"):
        sv.hoan_tac_buoc(k, ids[1], "Nhập học", "Nộp hồ sơ")  # nhập học không hoàn tác
    assert k.get_item("Data_TuyenSinh", ids[1])["TrangThai"] == "Nhập học"


# ---------------------------------------------------------------- xếp lớp hàng loạt (Hồ sơ nhập học)
def test_xep_lop_nhieu(kho, monkeypatch):
    k, ids = kho
    for i in ids:
        sv.set_trang_thai(k, i, "Nhập học")
    nh = [r["id"] for r in k.list_items(NHAP_HOC.name)]
    sv.cap_nhat_nhap_hoc(k, nh[0], {"LopHoc": "10A1"})
    hien = {r["id"]: r.get("LopHoc") for r in k.list_items(NHAP_HOC.name)}
    assert sv.xep_lop_nhieu(k, nh, " 10A1 ", hien) == (3, 1)          # gộp khoảng trắng, bỏ qua em đã ở lớp
    assert {r.get("LopHoc") for r in k.list_items(NHAP_HOC.name)} == {"10A1"}
    with pytest.raises(ValueError, match="Chưa chọn lớp"):
        sv.xep_lop_nhieu(k, nh, "  ")
    goc, dem = sv.cap_nhat_nhap_hoc, {"n": 0}

    def hong(storage, i, data):
        dem["n"] += 1
        if dem["n"] == 2:
            raise ConnectionError("mất mạng")
        return goc(storage, i, data)

    monkeypatch.setattr(sv, "cap_nhat_nhap_hoc", hong)
    with pytest.raises(sv.LoiGiuaChung) as e:
        sv.xep_lop_nhieu(k, nh, "10A2")
    assert (e.value.xong, e.value.tong) == (1, 4)
