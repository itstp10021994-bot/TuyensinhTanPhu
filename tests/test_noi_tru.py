"""Phân hệ nội trú: phòng, quyền nhập, lưu đánh giá theo học sinh-tháng, báo cáo."""
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tuyensinh import noi_tru as NT  # noqa: E402
from tuyensinh.schema import NOI_TRU_DANH_GIA, NOI_TRU_PHONG  # noqa: E402
from tuyensinh.storage.local import LocalStorage  # noqa: E402

NAM = "2026-2027"
GV1 = {"id": "11", "HoTen": "Cô Hoa", "VaiTro": "GV quản nhiệm"}
GV2 = {"id": "12", "HoTen": "Thầy Nam", "VaiTro": "GV quản nhiệm"}
TT = {"id": "13", "HoTen": "Cô Tổ trưởng", "VaiTro": "Tổ trưởng quản nhiệm"}


@pytest.fixture
def st_(tmp_path):
    return LocalStorage(tmp_path / "nt.sqlite3")


def test_phong_va_quyen(st_):
    p1 = NT.luu_phong(st_, [], NAM, "P101", "Nam", GV1, ["1", "2"])
    phongs = st_.list_items(NOI_TRU_PHONG.name)
    with pytest.raises(ValueError, match="đã có"):
        NT.luu_phong(st_, phongs, NAM, "p101", "", GV2, [])
    with pytest.raises(ValueError, match="phòng khác"):
        NT.luu_phong(st_, phongs, NAM, "P102", "", GV2, ["2", "3"])
    p2 = NT.luu_phong(st_, phongs, NAM, "P102", "", GV2, ["3"])
    assert NT.hs_ids(p1) == ["1", "2"]
    # GV chỉ nhập phòng mình; tổ trưởng / quản trị nhập mọi phòng
    assert NT.duoc_nhap(p1, GV1) and not NT.duoc_nhap(p1, GV2)
    assert NT.duoc_nhap(p1, TT) and NT.duoc_nhap(p2, {"id": "", "VaiTro": "Quản trị"})
    assert NT.duoc_nhap(p2, GV2)
    assert NT.la_quan_ly(TT) and not NT.la_quan_ly(GV1) and NT.la_quan_ly(None)


def test_thang_cua_nam_va_doc_thang():
    ds = NT.thang_cua_nam(NAM)
    assert ds[0] == "2026-08" and ds[-1] == "2027-07" and len(ds) == 12
    assert NT.thang_mac_dinh(NAM, date(2026, 11, 3)) == "2026-11"
    assert NT.thang_mac_dinh(NAM, date(2028, 1, 1)) == "2027-07"
    assert NT.thang_mac_dinh(NAM, date(2025, 1, 1)) == "2026-08"
    assert NT.ten_thang("2026-10") == "Tháng 10/2026"
    for v in ("10/2026", "Tháng 10/2026", "2026-10", "15/10/2026", date(2026, 10, 5),
              "2026-10-01 00:00:00"):
        assert NT.chuan_thang(v) == "2026-10", v
    assert NT.chuan_thang("13/2026") == "" and NT.chuan_thang("") == ""


def test_luu_nhan_xet_thang_ghi_de_va_bao_cao(st_):
    p = NT.luu_phong(st_, [], NAM, "P101", "", GV1, ["1", "2", "3"])
    an, binh = {"id": "1", "ten": "An", "lop": "6A1"}, {"id": "2", "ten": "Bình", "lop": "6A1"}
    NT.luu_danh_gia_thang(st_, [], NAM, "2026-10", an, p,
                          {"NeNep_NX": "Gọn gàng", "HocTap_NX": "Chưa thuộc bài",
                           "SucKhoe_NX": "Ổn định", "DiemSang": "Giúp bạn dọn phòng",
                           "TraoDoi": "Đã gọi phụ huynh", "DinhHuong": "Nhắc giờ ngủ"}, "Cô Hoa")
    NT.luu_danh_gia_thang(st_, st_.list_items(NOI_TRU_DANH_GIA.name), NAM, "2026-10", binh, p,
                          {"NeNep_NX": "Ngoan"}, "Cô Hoa")
    dg = st_.list_items(NOI_TRU_DANH_GIA.name)
    assert len(dg) == 2
    r = NT.tim_danh_gia(dg, "1", "2026-10", NAM)
    assert r["HocTap_NX"] == "Chưa thuộc bài" and r["Phong"] == "P101" and NT.so_muc(r) == 6
    assert "NeNep" not in r or not r.get("NeNep")  # không còn chấm mức
    assert r["NgayDanhGia"][:10] == date.today().isoformat()
    # lưu lại cùng em, cùng tháng -> ghi đè, không tạo bản ghi mới
    NT.luu_danh_gia_thang(st_, dg, NAM, "2026-10", an, p, {"HocTap_NX": "Đã tiến bộ"}, "Cô Hoa")
    NT.luu_danh_gia_thang(st_, st_.list_items(NOI_TRU_DANH_GIA.name), NAM, "2026-09", an, p,
                          {"NeNep_NX": "Hay dậy muộn"}, "Cô Hoa")
    dg = st_.list_items(NOI_TRU_DANH_GIA.name)
    assert len(dg) == 3
    long = NT.bang_thang(dg, NAM)
    an10 = long[(long["Tháng"] == "2026-10") & (long["Học sinh"] == "An")].iloc[0]
    assert an10["Học tập"] == "Đã tiến bộ" and an10["Số mục"] == 1
    assert an10["Điểm sáng trong tháng"] == ""  # ghi đè cả bản ghi theo cửa sổ nhận xét
    with pytest.raises(ValueError, match="Chưa có nhận xét"):
        NT.luu_danh_gia_thang(st_, dg, NAM, "2026-10", an, p, {"NeNep_NX": "  "}, "x")
    with pytest.raises(ValueError, match="quá dài"):
        NT.luu_danh_gia_thang(st_, dg, NAM, "2026-10", an, p,
                              {"DiemSang": "x" * (NT.MAX_LOI + 1)}, "x")
    with pytest.raises(ValueError, match="không thuộc năm học"):
        NT.luu_danh_gia_thang(st_, dg, NAM, "2027-09", an, p, {"DiemSang": "a"}, "x")

    x = long[long["Tháng"] == "2026-10"]
    th = NT.tong_hop_phong(x, [p], {"1", "2", "3"}).iloc[0]
    assert th["Số HS"] == 3 and th["Đã nhận xét"] == 2 and th["Chưa nhận xét"] == 1
    assert th["Hoàn thành (%)"] == 66.7 and th["Đủ 6 mục"] == 0
    mc = NT.muc_co_nhan_xet(x).set_index("Mục")["Số HS"]
    assert mc["Nề nếp"] == 1 and mc["Học tập"] == 1 and mc["Định hướng giáo dục"] == 0
    assert len(NT.nhan_xet(x)) == 2
    td = NT.tien_do_thang(long, NT.thang_cua_nam(NAM)[:3], 3)
    assert td["Đã nhận xét"].tolist() == [0, 1, 2]


def test_nhap_phan_phong_tu_excel(st_, tmp_path):
    """File kiểu "DSHS" của Tổ quản nhiệm: ghép theo tên (+lớp/giới tính khi trùng tên),
    đổi sang Nội trú, tạo phòng; chạy lại cập nhật phòng, không tạo trùng."""
    from openpyxl import Workbook

    from tuyensinh.schema import NHAP_HOC

    wb = Workbook()
    ws = wb.active
    ws.title = "DSHS"
    ws.append(["TRƯỜNG …"])
    ws.append(["DANH SÁCH HSNT"])
    ws.append(["STT", "Họ và tên", "Lớp", "Giới tính", "Phòng \nNT", "QN\n quản lý"])
    ws.append([1, "Trần  An", 6.2, "Nam", 508, "Cô Hoa"])
    ws.append([2, "Lê Bình", "10A1ESL", "Nữ", 507, "Thầy Nam"])
    ws.append([3, "Phạm Chi", "6,1ESL", "Nữ", 507, "Thầy Nam"])     # trùng tên: chọn theo lớp
    ws.append([4, "Võ Dũng", 7.1, "Nam", 508, "Cô Hoa"])           # chưa có hồ sơ
    ws.append([5, "Bùi Em", 9.1, "Nam", None, None])               # không có phòng: bỏ qua
    f = tmp_path / "ds.xlsx"
    wb.save(f)
    for d in ({"HoTen": "Trần An", "Khoi": "6", "LopHoc": "6.2", "NoiTruBanTru": "Bán trú"},
              {"HoTen": "Lê Bình", "Khoi": "10", "LopHoc": "10A1E", "NoiTruBanTru": "Nội trú"},
              {"HoTen": "Phạm Chi", "Khoi": "6", "LopHoc": "6.1E", "GioiTinh": "Nữ"},
              {"HoTen": "Phạm Chi", "Khoi": "8", "LopHoc": "8.2", "GioiTinh": "Nữ"}):
        st_.create_item(NHAP_HOC.name, dict(d, NamHoc=NAM, TinhTrangHS="Học tiếp"))
    assert NT.sheet_phong(f) == ["DSHS"]
    ds, sheet = NT.doc_ds_phong(f)
    assert len(ds) == 4 and ds.iloc[0]["Họ tên"] == "Trần An" and ds.iloc[2]["Lớp"] == "6.1"
    nh = st_.list_items(NHAP_HOC.name)
    g = NT.ghep_hs(ds, nh, NAM)
    assert g["Kết quả"].tolist() == [NT.TT_KHOP, NT.TT_KHOP, NT.TT_KHOP, NT.TT_KHONG_THAY]
    chi = next(r for r in nh if r["HoTen"] == "Phạm Chi" and r["Khoi"] == "6")
    assert g.iloc[2]["HocSinhID"] == str(chi["id"])
    kh = NT.ke_hoach_phong(g, [GV1])
    assert [(k["TenPhong"], k["GiaoVien"], len(k["HocSinhIDs"])) for k in kh] == \
        [("507", "Thầy Nam", 2), ("508", "Cô Hoa", 1)]
    assert kh[1]["TaiKhoan"] == GV1 and kh[0]["TaiKhoan"] is None
    kq = NT.ap_dung_phan_phong(st_, [], NAM, g, kh, NHAP_HOC.name)
    assert kq["doi_che_do"] == 2  # Trần An (Bán trú) + Phạm Chi (trống)
    nh = {r["HoTen"] + r["Khoi"]: r for r in st_.list_items(NHAP_HOC.name)}
    assert nh["Trần An6"]["NoiTruBanTru"] == "Nội trú" and nh["Phạm Chi8"].get("NoiTruBanTru") in (None, "")
    phongs = st_.list_items(NOI_TRU_PHONG.name)
    assert sorted(p["TenPhong"] for p in phongs) == ["507", "508"]
    p507 = next(p for p in phongs if p["TenPhong"] == "507")
    # GV chưa có tài khoản: ghi tên, tự khớp khi đăng nhập bằng tài khoản cùng họ tên
    assert p507["GiaoVienID"] == "" and NT.duoc_nhap(p507, {"id": "99", "HoTen": "thầy nam",
                                                             "VaiTro": "GV quản nhiệm"})
    NT.ap_dung_phan_phong(st_, phongs, NAM, g, kh, NHAP_HOC.name)  # chạy lại: không tạo trùng
    assert len(st_.list_items(NOI_TRU_PHONG.name)) == 2


def test_nhap_danh_gia_tu_file_mau(st_):
    """File mẫu nhận xét tháng: ghép học sinh theo tên (trong phòng hoặc mọi phòng)."""
    from tuyensinh import importer
    from tuyensinh.schema import NHAP_HOC
    from tests.test_importer import _dien

    a = st_.create_item(NHAP_HOC.name, {"HoTen": "Trần An", "LopHoc": "6.1", "NamHoc": NAM})
    b = st_.create_item(NHAP_HOC.name, {"HoTen": "Lê Bình", "LopHoc": "6.1", "NamHoc": NAM})
    p = NT.luu_phong(st_, [], NAM, "507", "", GV1, [str(a["id"]), str(b["id"])])
    NT.luu_danh_gia_thang(st_, [], NAM, "2026-10", {"id": str(b["id"]), "ten": "Lê Bình"}, p,
                          {"NeNep_NX": "Ngoan", "DiemSang": "Chăm chỉ"}, "Cô Hoa")
    hdr_hoc = NT.TEN["HocTap_NX"]
    buf, hdr = _dien(NOI_TRU_DANH_GIA, [
        {"Tháng": "10/2026", "Phòng": 507, "Học sinh": "trần an", hdr_hoc: "Chưa thuộc bài"},
        {"Tháng": "10/2026", "Học sinh": "Lê Bình", hdr_hoc: "Tiến bộ"},  # không ghi phòng
        {"Tháng": "10/2026", "Phòng": "999", "Học sinh": "Lê Bình", hdr_hoc: "x"},
        {"Tháng": "10/2026", "Phòng": "507", "Học sinh": "Võ C", hdr_hoc: "x"},
        {"Tháng": "10/2026", "Phòng": "507", "Học sinh": "Trần Bảo", hdr_hoc: "x"},
        {"Tháng": "10/2027", "Phòng": "507", "Học sinh": "Trần An", hdr_hoc: "x"}])
    assert "Người đánh giá" in hdr and "Tháng" in hdr
    df, skipped = importer.read_frame(buf, NOI_TRU_DANH_GIA)
    assert not skipped
    res = NT.nhap_danh_gia(st_, df, st_.list_items(NOI_TRU_PHONG.name),
                           st_.list_items(NOI_TRU_DANH_GIA.name), NAM,
                           st_.list_items(NHAP_HOC.name), "Admin")
    assert res["ok"] == 2 and [e["Dòng"] for e in res["errors"]] == [4, 5, 6, 7]
    long = NT.bang_thang(st_.list_items(NOI_TRU_DANH_GIA.name), NAM).set_index("Học sinh")
    assert len(long) == 2
    assert long.loc["Trần An", "Học tập"] == "Chưa thuộc bài"
    assert long.loc["Trần An", "Người đánh giá"] == "Admin"
    assert long.loc["Trần An", "Phòng"] == "507"
    # em đã có đánh giá: cột có trong file ghi đè, ô trống giữ nội dung cũ
    assert long.loc["Lê Bình", "Học tập"] == "Tiến bộ" and long.loc["Lê Bình", "Nề nếp"] == "Ngoan"
    assert long.loc["Lê Bình", "Điểm sáng trong tháng"] == "Chăm chỉ"
    # file báo cáo (Tháng dạng "Tháng 10/2026") nhập lại được
    xuat = long.reset_index().drop(columns=["PhongID", "HocSinhID", "Ngày đánh giá", "Số mục"])
    xuat["Tháng"] = xuat["Tháng"].map(NT.ten_thang)
    import io
    bio = io.BytesIO()
    xuat.to_excel(bio, index=False, sheet_name=NOI_TRU_DANH_GIA.name)
    bio.seek(0)
    df2, skipped = importer.read_frame(bio, NOI_TRU_DANH_GIA)
    assert not skipped and len(df2) == 2
    res = NT.nhap_danh_gia(st_, df2, st_.list_items(NOI_TRU_PHONG.name),
                           st_.list_items(NOI_TRU_DANH_GIA.name), NAM,
                           st_.list_items(NHAP_HOC.name), "Admin")
    assert res["ok"] == 2 and not res["errors"]
    assert len(st_.list_items(NOI_TRU_DANH_GIA.name)) == 2


def test_mau_phan_phong_doc_duoc():
    from tests.test_importer import _dien
    buf, _ = _dien(NOI_TRU_PHONG, [{"Họ và tên": "Trần  An", "Lớp": "6.2", "Giới tính": "Nam",
                                    "Phòng NT": "508", "QN quản lý": "Cô Hoa"}])
    ds, sheet = NT.doc_ds_phong(buf)
    assert sheet == NOI_TRU_PHONG.name
    assert ds.iloc[0].tolist() == ["Trần An", "6.2", "Nam", "508", "Cô Hoa"]


def test_them_vao_phong(st_):
    p = NT.luu_phong(st_, [], NAM, "P1", "Nam", GV1, ["1"])
    NT.them_vao_phong(st_, st_.list_items(NOI_TRU_PHONG.name), NAM, p, "", ["2", "1"])
    p = st_.list_items(NOI_TRU_PHONG.name)[0]
    assert NT.hs_ids(p) == ["1", "2"] and p["GiaoVienID"] == "11" and p["Khu"] == "Nam"
    with pytest.raises(ValueError, match="phòng khác"):
        NT.them_vao_phong(st_, [p], NAM, None, "P2", ["2"])
    NT.them_vao_phong(st_, [p], NAM, None, "P2", ["3"])
    assert len(st_.list_items(NOI_TRU_PHONG.name)) == 2


def test_bo_khoi_phong(st_):
    NT.luu_phong(st_, [], NAM, "P1", "", GV1, ["1", "2"])
    NT.luu_phong(st_, st_.list_items(NOI_TRU_PHONG.name), NAM, "P2", "", GV1, ["3"])
    assert NT.bo_khoi_phong(st_, st_.list_items(NOI_TRU_PHONG.name), ["2", "9"]) == 1
    assert [NT.hs_ids(p) for p in st_.list_items(NOI_TRU_PHONG.name)] == [["1"], ["3"]]


def test_ghep_trung_ten_cung_lop_chon_em_noi_tru():
    import pandas as pd
    ds = pd.DataFrame([{"Họ tên": "Lê Văn A", "Lớp": "12C2", "Giới tính": "Nam", "Phòng": "404",
                        "Giáo viên": ""}])
    nh = [{"id": 1, "HoTen": "Lê Văn A", "LopHoc": "12C2", "GioiTinh": "Nam",
           "NoiTruBanTru": "Bán trú", "NamHoc": NAM},
          {"id": 2, "HoTen": "Lê Văn A", "LopHoc": "12C2", "GioiTinh": "Nam",
           "NoiTruBanTru": "Nội trú", "NamHoc": NAM}]
    g = NT.ghep_hs(ds, nh, NAM)
    assert g.iloc[0]["Kết quả"] == NT.TT_KHOP and g.iloc[0]["HocSinhID"] == "2"


def test_theo_ho_so_ten_lop_hien_tai_bo_hs_da_xoa(st_):
    from tuyensinh.schema import NHAP_HOC
    a = st_.create_item(NHAP_HOC.name, {"HoTen": "An", "Khoi": "6", "NamHoc": NAM})
    b = st_.create_item(NHAP_HOC.name, {"HoTen": "Bình", "Khoi": "9", "NamHoc": NAM})
    p = NT.luu_phong(st_, [], NAM, "308", "", GV1, [str(a["id"]), str(b["id"])])
    for h in ({"id": str(a["id"]), "ten": "An", "lop": "Khối 6"},
              {"id": str(b["id"]), "ten": "Bình", "lop": "Khối 9"}):
        NT.luu_danh_gia_thang(st_, [], NAM, "2026-10", h, p, {"DiemSang": "a"}, "x")
    st_.update_item(NHAP_HOC.name, a["id"], {"LopHoc": "6.2"})
    st_.delete_item(NHAP_HOC.name, b["id"])
    long = NT.theo_ho_so(NT.bang_thang(st_.list_items(NOI_TRU_DANH_GIA.name), NAM),
                         st_.list_items(NHAP_HOC.name))
    assert long[["Học sinh", "Lớp"]].values.tolist() == [["An", "6.2"]]


def test_chuyen_ban_tru(st_):
    from tuyensinh.schema import NHAP_HOC, TUYEN_SINH
    t = st_.create_item(TUYEN_SINH.name, {"HoTenHS": "An", "CheDo": "Nội trú", "NamHoc": NAM})
    a = st_.create_item(NHAP_HOC.name, {"HoTen": "An", "NoiTruBanTru": "Nội trú", "NamHoc": NAM,
                                        "TuyenSinhID": str(t["id"])})
    b = st_.create_item(NHAP_HOC.name, {"HoTen": "Bình", "NoiTruBanTru": "Nội trú", "NamHoc": NAM})
    c = st_.create_item(NHAP_HOC.name, {"HoTen": "Chi", "NoiTruBanTru": "Nội trú", "NamHoc": NAM})
    n = NT.chuyen_ban_tru(st_, st_.list_items(NHAP_HOC.name), st_.list_items(TUYEN_SINH.name),
                          [str(a["id"]), str(b["id"])])
    assert n == 2
    assert [st_.get_item(NHAP_HOC.name, x["id"])["NoiTruBanTru"] for x in (a, b, c)] == \
        ["Bán trú", "Bán trú", "Nội trú"]
    assert st_.get_item(TUYEN_SINH.name, t["id"])["CheDo"] == "Bán trú"


def test_doi_che_do_hai_chieu_va_bo_khoi_phong(st_):
    from tuyensinh.schema import NHAP_HOC, TUYEN_SINH
    t = st_.create_item(TUYEN_SINH.name, {"HoTenHS": "An", "CheDo": "Bán trú", "NamHoc": NAM})
    a = st_.create_item(NHAP_HOC.name, {"HoTen": "An", "NoiTruBanTru": "Bán trú dân nuôi",
                                        "NamHoc": NAM, "TuyenSinhID": str(t["id"])})
    b = st_.create_item(NHAP_HOC.name, {"HoTen": "Bình", "NoiTruBanTru": "Nội trú", "NamHoc": NAM})
    p = NT.luu_phong(st_, [], NAM, "P1", "", GV1, [str(b["id"])])
    NT.doi_che_do(st_, st_.list_items(NHAP_HOC.name), st_.list_items(TUYEN_SINH.name),
                  [str(a["id"])], "Nội trú", st_.list_items(NOI_TRU_PHONG.name))
    assert st_.get_item(NHAP_HOC.name, a["id"])["NoiTruBanTru"] == "Nội trú"
    assert st_.get_item(TUYEN_SINH.name, t["id"])["CheDo"] == "Nội trú"
    NT.doi_che_do(st_, st_.list_items(NHAP_HOC.name), st_.list_items(TUYEN_SINH.name),
                  [str(b["id"])], "Bán trú", st_.list_items(NOI_TRU_PHONG.name))
    assert st_.get_item(NHAP_HOC.name, b["id"])["NoiTruBanTru"] == "Bán trú"
    assert NT.hs_ids(st_.get_item(NOI_TRU_PHONG.name, p["id"])) == []


def test_sua_ho_so_dong_bo_che_do_va_phong(st_):
    """Đổi Chế độ ở Data tuyển sinh / N.trú, B.trú ở Hồ sơ nhập học: bên kia và phòng tự theo."""
    from tuyensinh import services
    from tuyensinh.schema import NHAP_HOC, TUYEN_SINH
    t = services.save_tuyen_sinh(st_, {"HoTenHS": "An", "SDT": "0901234567", "Khoi": "6",
                                       "NgayLienHe": "2026-10-01",
                                       "CheDo": "Bán trú", "NamHoc": NAM,
                                       "TrangThai": "Nhập học"})
    nh = services.nhap_hoc_of(st_, t["id"])
    assert nh["NoiTruBanTru"] == "Bán trú"
    # Data tuyển sinh: Bán trú -> Nội trú => hồ sơ nhập học thành Nội trú (hiện ở Nội trú)
    services.save_tuyen_sinh(st_, {**t, "CheDo": "Nội trú"}, t["id"])
    assert st_.get_item(NHAP_HOC.name, nh["id"])["NoiTruBanTru"] == "Nội trú"
    p = NT.luu_phong(st_, [], NAM, "P1", "", GV1, [str(nh["id"])])
    # Hồ sơ nhập học: Nội trú -> Bán trú => Data tuyển sinh theo + bỏ khỏi phòng
    services.cap_nhat_nhap_hoc(st_, nh["id"], {"NoiTruBanTru": "Bán trú"})
    assert st_.get_item(TUYEN_SINH.name, t["id"])["CheDo"] == "Bán trú"
    assert NT.hs_ids(st_.get_item(NOI_TRU_PHONG.name, p["id"])) == []
    # lưu cả hồ sơ (save_nhap_hoc) đổi lại Nội trú
    rec = st_.get_item(NHAP_HOC.name, nh["id"])
    try:
        services.save_nhap_hoc(st_, {**rec, "NoiTruBanTru": "Nội trú"}, nh["id"])
    except ValueError:  # hồ sơ thử thiếu trường bắt buộc: dùng cập nhật một phần
        services.cap_nhat_nhap_hoc(st_, nh["id"], {"NoiTruBanTru": "Nội trú"})
    assert st_.get_item(TUYEN_SINH.name, t["id"])["CheDo"] == "Nội trú"
    # Ngoại trú ở Data tuyển sinh -> N.trú, B.trú để trống
    services.save_tuyen_sinh(st_, {**st_.get_item(TUYEN_SINH.name, t["id"]),
                                   "CheDo": "Ngoại trú"}, t["id"])
    assert not st_.get_item(NHAP_HOC.name, nh["id"]).get("NoiTruBanTru")


def test_phong_hai_giao_vien(st_):
    """Phòng có 2 giáo viên quản nhiệm: cả hai cùng nhập được, giữ khi xếp thêm học sinh."""
    GV3 = {"id": "14", "HoTen": "Cô Lan", "VaiTro": "GV quản nhiệm"}
    p = NT.luu_phong(st_, [], NAM, "P201", "", GV1, ["1"], gv2=GV2)
    assert (p["GiaoVien"], p["GiaoVien2"], p["GiaoVien2ID"]) == ("Cô Hoa", "Thầy Nam", "12")
    assert NT.duoc_nhap(p, GV1) and NT.duoc_nhap(p, GV2) and not NT.duoc_nhap(p, GV3)
    assert NT.ten_giao_vien(p) == "Cô Hoa, Thầy Nam"
    with pytest.raises(ValueError, match="hai người khác nhau"):
        NT.luu_phong(st_, [], NAM, "P202", "", GV1, [], gv2=GV1)
    # chỉ chọn ô thứ hai -> đưa lên ô đầu
    q = NT.luu_phong(st_, st_.list_items(NOI_TRU_PHONG.name), NAM, "P203", "", None, [], gv2=GV3)
    assert (q["GiaoVien"], q["GiaoVien2"]) == ("Cô Lan", "")
    # xếp thêm học sinh: giữ cả hai giáo viên
    NT.them_vao_phong(st_, st_.list_items(NOI_TRU_PHONG.name), NAM, p, "", ["2"])
    p = st_.get_item(NOI_TRU_PHONG.name, p["id"])
    assert NT.hs_ids(p) == ["1", "2"] and p["GiaoVien2ID"] == "12"
    # phòng nhập từ Excel, giáo viên 2 chưa có tài khoản: khớp theo họ tên
    excel = {"GiaoVien": "Cô Hoa", "GiaoVienID": "11", "GiaoVien2": "Thầy Nam", "GiaoVien2ID": ""}
    assert NT.duoc_nhap(excel, {"id": "99", "HoTen": "thầy nam", "VaiTro": "GV quản nhiệm"})


def test_ke_hoach_phong_lay_hai_giao_vien():
    import pandas as pd
    g = pd.DataFrame({"Phòng": ["507"] * 5, "Giáo viên": ["Cô Hoa", "Cô Hoa", "Thầy Nam",
                                                          "Thầy Nam", "Cô Hoa"],
                      "HocSinhID": ["1", "2", "3", "4", "5"]})
    kh = NT.ke_hoach_phong(g, [{"id": "12", "HoTen": "Thầy Nam"}])[0]
    assert (kh["GiaoVien"], kh["GiaoVien2"]) == ("Cô Hoa", "Thầy Nam")
    assert kh["TaiKhoan"] is None and kh["TaiKhoan2"]["id"] == "12" and kh["NhieuGV"] == []


def test_list_phong_cu_thieu_cot_giao_vien_2():
    """List phòng tạo trước bản này: app nhận ra thiếu cột giáo viên 2 (để nhắc thêm cột)."""
    from tuyensinh.storage.convert import ColumnMap
    cu = [{"name": f.key, "title": f.sp_title, "type": "Text"} for f in NOI_TRU_PHONG.fields
          if f.key not in ("GiaoVien2ID", "GiaoVien2")]
    assert ColumnMap(NOI_TRU_PHONG.name, cu).missing == ["GiaoVien2ID", "GiaoVien2"]


def test_rut_ho_so_bo_khoi_phong(st_):
    from tuyensinh import services
    from tuyensinh.schema import NHAP_HOC
    a = st_.create_item(NHAP_HOC.name, {"HoTen": "An", "NoiTruBanTru": "Nội trú", "NamHoc": NAM})
    p = NT.luu_phong(st_, [], NAM, "P1", "", GV1, [str(a["id"]), "9"])
    services.rut_ho_so_nhap_hoc(st_, a, "Chuyển trường", "Cô Quỳnh")
    r = st_.get_item(NHAP_HOC.name, a["id"])
    assert r["TinhTrangHS"] == "Rút hồ sơ" and "Chuyển trường" in r["GhiChu"]
    assert NT.hs_ids(st_.get_item(NOI_TRU_PHONG.name, p["id"])) == ["9"]


def test_rut_ho_so_luu_tru_mot_dong(st_):
    from tuyensinh import services
    from tuyensinh.schema import NHAP_HOC, RUT_HO_SO, TUYEN_SINH
    t = st_.create_item(TUYEN_SINH.name, {"HoTenHS": "Bình", "TrangThai": "Nhập học",
                                          "NamHoc": NAM, "SDT": "0901", "Khoi": "6"})
    a = st_.create_item(NHAP_HOC.name, {"HoTen": "Bình", "LopHoc": "6A1", "NamHoc": NAM,
                                        "TuyenSinhID": str(t["id"]), "NoiTruBanTru": "Bán trú"})
    services.rut_ho_so_nhap_hoc(st_, a, "Chuyển trường", "Cô Quỳnh")
    (r,) = st_.list_items(RUT_HO_SO.name)
    assert (r["HoTen"], r["LopHoc"], r["LyDo"], r["NguoiThucHien"], r["Buoc"]) == \
        ("Bình", "6A1", "Chuyển trường", "Cô Quỳnh", "Sau nhập học")
    assert r["SDT"] == "0901" and r["TuyenSinhID"] == str(t["id"]) and r["CheDo"] == "Bán trú"
    # đã rút: không có hồ sơ nào cần bổ sung
    assert services.rut_chua_luu_tru(st_.list_items(TUYEN_SINH.name),
                                     st_.list_items(NHAP_HOC.name),
                                     st_.list_items(RUT_HO_SO.name)) == []


def test_rut_o_data_tuyen_sinh_luu_tru(st_):
    from tuyensinh import services
    from tuyensinh.schema import RUT_HO_SO, TUYEN_SINH
    t = st_.create_item(TUYEN_SINH.name, {"HoTenHS": "Chi", "TrangThai": "Tư vấn", "NamHoc": NAM})
    services.set_trang_thai(st_, t["id"], "Rút hồ sơ", "Học gần nhà", "Thầy Nam")
    services.set_trang_thai(st_, t["id"], "Rút hồ sơ", "lần 2")  # đã rút rồi: không ghi trùng
    (r,) = st_.list_items(RUT_HO_SO.name)
    assert (r["HoTen"], r["LyDo"], r["Buoc"], r["NguoiThucHien"]) == \
        ("Chi", "Học gần nhà", "Tư vấn", "Thầy Nam")


def test_bo_sung_ho_so_rut_cu_tu_ghi_chu():
    from tuyensinh import services
    ts = [{"id": "1", "HoTenHS": "Dũng", "TrangThai": "Rút hồ sơ",
           "GhiChu": "gọi lại\n03/02/2026 rút hồ sơ: rút sau nhập học"},
          {"id": "2", "HoTenHS": "Em", "TrangThai": "Rút hồ sơ",
           "GhiChu": "05/01/2026 rút hồ sơ: Gia đình chuyển vào TP.HCM"},
          {"id": "3", "HoTenHS": "Gấm", "TrangThai": "Rút hồ sơ", "GhiChu": ""},
          {"id": "4", "HoTenHS": "Đã lưu", "TrangThai": "Rút hồ sơ"},
          {"id": "6", "HoTenHS": "Hà", "TrangThai": "Nhập học"}]
    nh = [{"id": "9", "HoTen": "Dũng", "LopHoc": "7A2", "TuyenSinhID": "1",
           "TinhTrangHS": "Rút hồ sơ",
           "GhiChu": "03/02/2026 rút hồ sơ (Cô Quỳnh): Chuyển trường quốc tế"},
          {"id": "10", "HoTen": "Khang", "TinhTrangHS": "Rút hồ sơ", "Modified": "2026-03-01T08:00"}]
    out = {d["HoTen"]: d for d in services.rut_chua_luu_tru(ts, nh, [{"TuyenSinhID": "4"}])}
    assert set(out) == {"Dũng", "Em", "Gấm", "Khang"}
    assert (out["Dũng"]["LyDo"], out["Dũng"]["NguoiThucHien"], out["Dũng"]["NgayRut"],
            out["Dũng"]["LopHoc"]) == ("Chuyển trường quốc tế", "Cô Quỳnh", "2026-02-03", "7A2")
    assert out["Em"]["LyDo"] == "Gia đình chuyển vào TP.HCM" and out["Em"]["NgayRut"] == "2026-01-05"
    assert out["Gấm"]["LyDo"] == "" and out["Khang"]["NgayRut"] == "2026-03-01"


def test_luu_tru_rut_ban_ghi_tu_bang_co_nan_timestamp(st_):
    import pandas as pd
    from tuyensinh import services
    from tuyensinh.schema import NHAP_HOC, RUT_HO_SO
    a = st_.create_item(NHAP_HOC.name, {"HoTen": "Hải", "NamHoc": NAM})
    rec = {**a, "NgaySinh": pd.Timestamp("2014-05-03"), "LopHoc": float("nan"),
           "Khoi": 7.0, "PhanHe": None, "DienThoaiSLL": pd.NA}
    services.rut_ho_so_nhap_hoc(st_, rec, "Lý do", "Cô A")
    (r,) = st_.list_items(RUT_HO_SO.name)
    assert (r["NgaySinh"], r["Khoi"], r.get("LopHoc"), r.get("SDT")) == ("2014-05-03", "7", None, None)


def test_vao_noi_tru_giua_nam_ghi_ngay(st_):
    from tuyensinh import services
    from tuyensinh.schema import NHAP_HOC, TUYEN_SINH
    hom_nay = date.today().isoformat()
    a = st_.create_item(NHAP_HOC.name, {"HoTen": "A", "NoiTruBanTru": "Bán trú", "NamHoc": NAM})
    b = st_.create_item(NHAP_HOC.name, {"HoTen": "B", "NoiTruBanTru": "", "NamHoc": NAM})
    c = st_.create_item(NHAP_HOC.name, {"HoTen": "C", "NoiTruBanTru": "Bán trú", "NamHoc": NAM})
    nh = st_.list_items(NHAP_HOC.name)
    NT.doi_che_do(st_, nh, [], [str(a["id"]), str(b["id"])], "Nội trú")
    assert st_.get_item(NHAP_HOC.name, a["id"])["NgayVaoNoiTru"] == hom_nay
    assert not st_.get_item(NHAP_HOC.name, b["id"]).get("NgayVaoNoiTru")  # chưa ghi chế độ
    # sửa trong hồ sơ: tự ghi ngày; người dùng tự nhập ngày thì giữ ngày đó
    services.cap_nhat_nhap_hoc(st_, c["id"], {"NoiTruBanTru": "Nội trú",
                                              "NgayVaoNoiTru": "2026-10-15"})
    assert st_.get_item(NHAP_HOC.name, c["id"])["NgayVaoNoiTru"] == "2026-10-15"
    # đổi từ Data tuyển sinh
    t = st_.create_item(TUYEN_SINH.name, {"HoTenHS": "D", "CheDo": "Bán trú", "NamHoc": NAM,
                                          "TrangThai": "Nhập học"})
    d = st_.create_item(NHAP_HOC.name, {"HoTen": "D", "NoiTruBanTru": "Bán trú", "NamHoc": NAM,
                                        "TuyenSinhID": str(t["id"])})
    services._che_do_tu_tuyen_sinh(st_, {**t, "CheDo": "Nội trú"})
    assert st_.get_item(NHAP_HOC.name, d["id"])["NgayVaoNoiTru"] == hom_nay


def test_thang_vao_va_tien_do_theo_thang():
    assert NT.thang_vao({"NgayVaoNoiTru": "2026-11-20"}) == "2026-11"
    assert NT.thang_vao({"NgayVaoNoiTru": ""}) == "" and NT.thang_vao({}) == ""
    hs = {"1": "", "2": "2026-11"}
    thangs = ["2026-10", "2026-11"]
    co_ten = {t: sorted(i for i, tu in hs.items() if tu <= t) for t in thangs}
    assert co_ten == {"2026-10": ["1"], "2026-11": ["1", "2"]}
    import pandas as pd
    x = pd.DataFrame({"Tháng": ["2026-10"], "HocSinhID": ["1"]})
    td = NT.tien_do_thang(x, thangs, {"2026-10": 1, "2026-11": 2})
    assert td["Số HS"].tolist() == [1, 2] and td["Đã nhận xét"].tolist() == [1, 0]


def test_rut_o_data_tuyen_sinh_cap_nhat_ho_so_nhap_hoc(st_):
    import pandas as pd
    from tuyensinh import services
    from tuyensinh.schema import NHAP_HOC, TUYEN_SINH
    t = st_.create_item(TUYEN_SINH.name, {"HoTenHS": "E", "TrangThai": "Nhập học", "NamHoc": NAM})
    a = st_.create_item(NHAP_HOC.name, {"HoTen": "E", "NamHoc": NAM, "TinhTrangHS": "Học tiếp",
                                        "TuyenSinhID": str(t["id"]), "NoiTruBanTru": "Nội trú"})
    p = NT.luu_phong(st_, [], NAM, "P1", "", GV1, [str(a["id"])])
    services.set_trang_thai(st_, t["id"], "Rút hồ sơ", "Chuyển trường")
    assert st_.get_item(NHAP_HOC.name, a["id"])["TinhTrangHS"] == "Rút hồ sơ"
    assert NT.hs_ids(st_.get_item(NOI_TRU_PHONG.name, p["id"])) == []


def test_doi_chieu_lech_tinh_trang_va_sua(st_):
    from tuyensinh import services
    from tuyensinh.schema import NHAP_HOC, RUT_HO_SO, TUYEN_SINH
    mk_ts = lambda ten, b: st_.create_item(TUYEN_SINH.name, {  # noqa: E731
        "HoTenHS": ten, "TrangThai": b, "NamHoc": NAM, "GhiChu": "01/10/2026 rút hồ sơ: Ốm"})
    mk_nh = lambda ten, t, tt: st_.create_item(NHAP_HOC.name, {  # noqa: E731
        "HoTen": ten, "NamHoc": NAM, "TinhTrangHS": tt, "TuyenSinhID": str(t["id"])})
    t1, t2, t3 = mk_ts("G", "Rút hồ sơ"), mk_ts("H", "Rút hồ sơ"), mk_ts("I", "Nhập học")
    g, h = mk_nh("G", t1, "Học tiếp"), mk_nh("H", t2, "Đang đóng phí")
    mk_nh("I", t3, "Học tiếp")
    mk_nh("K", mk_ts("K", "Rút hồ sơ"), "Rút hồ sơ")  # khớp nhau: không lệch
    lech = services.lech_tinh_trang(st_.list_items(NHAP_HOC.name),
                                    st_.list_items(TUYEN_SINH.name), NAM)
    assert sorted(c["nh"]["HoTen"] for c in lech) == ["G", "H"]
    # G: Data_NhapHoc là chuẩn -> Data tuyển sinh về Nhập học; H: rút thật -> hồ sơ Rút hồ sơ
    services.sua_lech_ve_nhap_hoc(st_, [c for c in lech if c["nh"]["HoTen"] == "G"])
    services.sua_lech_rut_ho_so(st_, [c for c in lech if c["nh"]["HoTen"] == "H"], "Cô Q")
    assert st_.get_item(TUYEN_SINH.name, t1["id"])["TrangThai"] == "Nhập học"
    assert st_.get_item(NHAP_HOC.name, g["id"])["TinhTrangHS"] == "Học tiếp"
    assert st_.get_item(NHAP_HOC.name, h["id"])["TinhTrangHS"] == "Rút hồ sơ"
    (r,) = st_.list_items(RUT_HO_SO.name)
    assert r["HoTen"] == "H" and r["LyDo"] == "Ốm"
    assert services.lech_tinh_trang(st_.list_items(NHAP_HOC.name),
                                    st_.list_items(TUYEN_SINH.name), NAM) == []
