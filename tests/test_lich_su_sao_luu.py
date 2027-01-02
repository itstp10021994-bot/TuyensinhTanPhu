"""Lịch sử sửa hồ sơ + Sao lưu định kỳ (2.34.0) — dữ liệu giả, kho SQLite tạm."""
import base64
import io
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tuyensinh import lich_su, sao_luu, services, ui  # noqa: E402
from tuyensinh.schema import LICH_SU_HS, NHAP_HOC, TAI_KHOAN, TUYEN_SINH  # noqa: E402
from tuyensinh.storage.local import LocalStorage  # noqa: E402

HS = {"NamHoc": "2026-2027", "NgayLienHe": "2026-08-06", "SDT": "0900000009",
      "HoTenHS": "Phạm Thử Nghiệm", "Khoi": "7", "CheDo": "Bán trú"}


# ------------------------------------------------------------------ so sánh
def test_so_sanh_chi_truong_doi_that():
    cu = {"id": "1", "LopHoc": "10A1", "SoTienConLai": 15000000.0, "NgaySinh": "2011-05-02",
          "HoTen": "An"}
    moi = {"LopHoc": "10A2", "SoTienConLai": "15000000", "NgaySinh": date(2011, 5, 2),
           "NguoiCapNhat": "Cô Lan"}
    doi = lich_su.so_sanh(NHAP_HOC, cu, moi)
    assert doi == [{"k": "LopHoc", "t": "Lớp học", "cu": "10A1", "moi": "10A2"}]
    # ô tích trống -> False khi lưu biểu mẫu: không tính là đổi; tích thật thì có
    assert lich_su.so_sanh(NHAP_HOC, {"id": "1", "CanNgheo": ""}, {"CanNgheo": False}) == []
    assert lich_su.so_sanh(NHAP_HOC, {"id": "1", "DoanVien": ""}, {"DoanVien": True})[0]["moi"] \
        == "Có"
    assert lich_su.dong(NHAP_HOC.name, 1, lich_su.SUA, [], cu) is None  # không đổi gì: không ghi
    tao = lich_su.so_sanh(TUYEN_SINH, None, HS)
    assert {d["k"] for d in tao} >= {"HoTenHS", "SDT"} and all(d["cu"] == "" for d in tao)
    xoa = lich_su.so_sanh(TUYEN_SINH, HS, None)
    assert all(d["moi"] == "" for d in xoa)


def test_trai_phang_va_khoi_phuc():
    d = lich_su.dong(NHAP_HOC.name, 5, lich_su.SUA,
                     [{"k": "LopHoc", "t": "Lớp học", "cu": "6A", "moi": "6B"},
                      {"k": "NamHoc", "t": "Năm học", "cu": "2025-2026", "moi": "2026-2027"}],
                     {"HoTen": "An"}, "Cô Lan", "Giáo vụ", datetime(2027, 1, 2, 8, 0))
    rows = lich_su.trai_phang([{**d, "id": "9"}])
    assert [r["Truong"] for r in rows] == ["Lớp học", "Năm học"]
    assert lich_su.co_the_khoi_phuc(rows[0]) and not lich_su.co_the_khoi_phuc(rows[1])
    assert lich_su.cua_ho_so([{**d, "id": "9"}], NHAP_HOC.name, "5")[0]["Cu"] == "6A"
    assert lich_su.ds_goc("Hồ sơ nhập học") == NHAP_HOC.name


# ------------------------------------------------------------------ ghi tự động khi lưu
class _NgayLap:
    def submit(self, fn):
        fn()


@pytest.fixture
def kho(tmp_path, monkeypatch):
    base = LocalStorage(tmp_path / "ls.sqlite3")
    monkeypatch.setattr(ui, "_base_storage", lambda: base)
    monkeypatch.setattr(ui, "_LS_POOL", _NgayLap())  # ghi ngay (không luồng nền) để kiểm tra
    ui._data_store().pop("lich_su_tat", None)
    return base, ui._UserStorage(base, "Cô Lan")


def _ls(base):
    return lich_su.trai_phang(base.list_items(LICH_SU_HS.name))


def test_luu_sua_xoa_deu_ghi_lich_su(kho):
    base, k = kho
    ts = services.save_tuyen_sinh(k, HS)                       # tạo liên hệ
    services.set_trang_thai(k, ts["id"], "Nộp hồ sơ")            # đổi bước + tạo hồ sơ nhập học
    nh = services.nhap_hoc_of(k, ts["id"])
    services.cap_nhat_nhap_hoc(k, nh["id"], {"LopHoc": "7A1"})  # xếp lớp
    services.xep_lop_nhieu(k, [nh["id"]], "7A2", {nh["id"]: "7A1"})  # hàng loạt cũng ghi
    rows = _ls(base)
    lop = [r for r in rows if r["Truong"] == "Lớp học" and r["HanhDong"] == lich_su.SUA]
    assert {(r["Cu"], r["Moi"]) for r in lop} == {("7A1", "7A2"), ("7", "7A1")}
    assert any(r["Truong"] == "Bước" and r["Moi"] == "Nộp hồ sơ" for r in rows)
    assert {r["HanhDong"] for r in rows} >= {lich_su.TAO, lich_su.SUA}
    assert all(r["NguoiDung"] in ("", "(không đăng nhập)") or r["NguoiDung"] for r in rows)
    k.delete_item(NHAP_HOC.name, nh["id"])
    assert any(r["HanhDong"] == lich_su.XOA and r["_id"] == str(nh["id"]) for r in _ls(base))


def test_list_chua_co_thi_tat_ghi_khong_chan_luu(kho, monkeypatch):
    base, k = kho
    goc = base.create_item

    def hong(name, data):
        if name == LICH_SU_HS.name:
            raise RuntimeError("List 'LichSu_SuaHoSo' does not exist")
        return goc(name, data)

    monkeypatch.setattr(base, "create_item", hong)
    ts = services.save_tuyen_sinh(k, HS)  # vẫn lưu được
    assert base.get_item(TUYEN_SINH.name, ts["id"])["HoTenHS"] == HS["HoTenHS"]
    assert ui._data_store().get("lich_su_tat") is True
    ui._data_store().pop("lich_su_tat", None)


# ------------------------------------------------------------------ sao lưu
def test_tao_file_du_list_khong_co_mat_khau(tmp_path):
    k = LocalStorage(tmp_path / "sl.sqlite3")
    services.save_tuyen_sinh(k, HS)
    services.save_tuyen_sinh(k, {**HS, "SDT": "0900000010", "HoTenHS": "=CMD()"})
    k.create_item(TAI_KHOAN.name, {"HoTen": "Admin", "TenDangNhap": "admin",
                                   "MatKhau": "pbkdf2$bimat", "VaiTro": "Quản trị"})
    data, dem = sao_luu.tao_file(k, luc=datetime(2027, 1, 2, 9, 30))
    assert dem[TUYEN_SINH.name] == 2 and dem[TAI_KHOAN.name] == 1
    wb = load_workbook(io.BytesIO(data))
    assert wb.sheetnames[0] == "Thông tin"
    tk = wb[next(s for s in wb.sheetnames if s.startswith("Tài khoản"))]
    tieu_de = [c.value for c in tk[1]]
    assert "Mật khẩu (đã mã hóa)" not in tieu_de and "pbkdf2$bimat" not in str(list(tk.values))
    ts = wb[TUYEN_SINH.title[:31]] if TUYEN_SINH.title[:31] in wb.sheetnames else \
        wb[wb.sheetnames[1]]
    o = [c for row in ts.iter_rows() for c in row if c.value == "=CMD()"]
    assert o and o[0].data_type == "s"  # không thành công thức khi mở Excel


def test_luu_cuc_bo_giu_12_ban_va_den_han(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCAL_DB", str(tmp_path / "x.sqlite3"))
    k = LocalStorage(tmp_path / "x.sqlite3")
    services.save_tuyen_sinh(k, HS)
    assert sao_luu.den_han(sao_luu.danh_sach(k))                       # chưa có bản nào
    goc = datetime(2027, 1, 1, 8, 0)
    for i in range(14):
        sao_luu.sao_luu(k, goc + timedelta(days=7 * i))
    ds = sao_luu.danh_sach(k)
    assert len(ds) == sao_luu.GIU_LAI and ds[0].ten == sao_luu.ten_file(goc + timedelta(days=91))
    assert not sao_luu.den_han(ds, ds[0].luc + timedelta(days=6))
    assert sao_luu.den_han(ds, ds[0].luc + timedelta(days=7))


class _FakeSP:
    site_url = "https://truong.sharepoint.com/sites/TuyenSinh"

    def __init__(self):
        self.calls = []

    def call(self, method, uri, body=None):
        self.calls.append((method, uri, body))
        return {}


def test_tai_len_sharepoint_dung_duong_dan_va_nhi_phan():
    sp = _FakeSP()
    dd = sao_luu.luu(sp, b"PK\x03\x04abc", "SaoLuu_TuyenSinh_2027-01-02_0900.xlsx")
    m, uri, body = sp.calls[-1]
    assert m == "POST" and "/sites/TuyenSinh/Shared%20Documents/SaoLuu_TuyenSinh" in uri
    assert "Files/add(url='SaoLuu_TuyenSinh_2027-01-02_0900.xlsx',overwrite=true)" in uri
    assert base64.b64decode(body["$content"]) == b"PK\x03\x04abc"
    assert body["$content-type"] == sao_luu.XLSX
    assert dd.endswith("/sites/TuyenSinh/Shared Documents/SaoLuu_TuyenSinh/"
                       "SaoLuu_TuyenSinh_2027-01-02_0900.xlsx")
