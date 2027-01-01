"""Hoàn tất thủ tục -> Chính thức nhập học (2.32.0) — dữ liệu giả."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tuyensinh import services  # noqa: E402
from tuyensinh.schema import NHAP_HOC, TUYEN_SINH  # noqa: E402
from tuyensinh.storage.local import LocalStorage  # noqa: E402

HS = {"NamHoc": "2026-2027", "NgayLienHe": "2026-08-06", "SDT": "0900000001",
      "HoTenHS": "Nguyễn Văn Thử", "Khoi": "6", "CheDo": "Ngoại trú", "GioiTinh": "Nam",
      "NgaySinh": "2015-01-02"}


@pytest.fixture
def storage(tmp_path):
    return LocalStorage(tmp_path / "tt.sqlite3")


def _buoc(storage, ts_id):
    return storage.get_item(TUYEN_SINH.name, ts_id)["TrangThai"]


def test_nop_ho_so_tao_ho_so_o_hoan_tat_thu_tuc(storage):
    ts = services.save_tuyen_sinh(storage, HS)
    services.set_trang_thai(storage, ts["id"], "Nộp hồ sơ")
    nh = services.nhap_hoc_of(storage, ts["id"])
    assert nh is not None and nh["TinhTrangHS"] == "Đang nhập hồ sơ"
    assert services.nhom(nh, "Nộp hồ sơ") == services.NHOM_THU_TUC
    # chuyển lại không tạo trùng
    services.set_trang_thai(storage, ts["id"], "Nộp hồ sơ")
    assert len(storage.list_items(NHAP_HOC.name)) == 1


def test_bam_nhap_hoc_chuyen_sang_chinh_thuc_va_dong_bo_data_tuyen_sinh(storage):
    ts = services.save_tuyen_sinh(storage, HS)
    services.set_trang_thai(storage, ts["id"], "Nộp hồ sơ")
    nh = services.nhap_hoc_of(storage, ts["id"])
    rec = services.xac_nhan_nhap_hoc(storage, nh["id"], "Cô Lan")
    assert rec["TinhTrangHS"] == services.DA_NHAP_HOC
    assert _buoc(storage, ts["id"]) == "Nhập học"
    assert services.la_chinh_thuc(rec, "Nhập học")
    # bấm lại: không lỗi, không đổi gì
    assert services.xac_nhan_nhap_hoc(storage, nh["id"])["TinhTrangHS"] == services.DA_NHAP_HOC


def test_nhap_hoc_tu_data_tuyen_sinh_cung_chinh_thuc(storage):
    ts = services.save_tuyen_sinh(storage, HS)
    services.set_trang_thai(storage, ts["id"], "Nộp hồ sơ")
    services.set_trang_thai(storage, ts["id"], "Nhập học")
    assert services.nhap_hoc_of(storage, ts["id"])["TinhTrangHS"] == services.DA_NHAP_HOC
    # đi thẳng Tư vấn -> Nhập học (không qua Nộp hồ sơ) cũng vậy
    b = services.save_tuyen_sinh(storage, {**HS, "SDT": "0900000002", "HoTenHS": "Trần Thị B"})
    services.set_trang_thai(storage, b["id"], "Nhập học")
    assert services.nhap_hoc_of(storage, b["id"])["TinhTrangHS"] == services.DA_NHAP_HOC


def test_ho_so_cu_da_nhap_hoc_van_la_chinh_thuc():
    # hồ sơ tạo trước 2.32.0: tạo khi bấm Nhập học, tình trạng còn "Đã đóng phí"
    assert services.la_chinh_thuc({"TinhTrangHS": "Đã đóng phí"}, "Nhập học")
    assert not services.la_chinh_thuc({"TinhTrangHS": "Đã đóng phí"}, "Nộp hồ sơ")
    assert services.la_chinh_thuc({"TinhTrangHS": "Học tiếp"}, "")  # HS cũ lên lớp
    assert not services.la_chinh_thuc({"TinhTrangHS": "Đang nhập hồ sơ"}, "")  # thêm tay


def test_hoc_phi_sau_chinh_thuc_khong_dua_ve_thu_tuc():
    assert services.tinh_trang_sau_hoc_phi({"TinhTrangHS": "Đang nhập hồ sơ"}, 500, 1000) \
        == "Đang đóng phí"
    assert services.tinh_trang_sau_hoc_phi({"TinhTrangHS": "Đang đóng phí"}, 0, 1000) \
        == "Đã đóng phí"
    assert services.tinh_trang_sau_hoc_phi({"TinhTrangHS": "Đã nhập học"}, 500, 1000) \
        == "Đã nhập học"


def test_con_thieu_theo_hoc_phi_va_giay_to(monkeypatch):
    monkeypatch.setattr(services, "giay_to_can_nop", lambda *a: ["Giấy khai sinh", "Học bạ"])
    rec = {"TuyenSinhID": "1", "Khoi": "6", "HoSoDaNop": ""}
    thieu = services.con_thieu(rec)
    assert thieu[0] == "Chưa thanh toán học phí" and "Giấy tờ còn thiếu 2" in thieu[1]
    rec.update(SoTienThanhToan=1000, TongDaThu=400, SoTienConLai=600)
    assert services.con_thieu(rec)[0] == "Học phí còn 600 đ"
    rec.update(SoTienConLai=0, HoSoDaNop=services.ghi_ho_so(
        None, {"Giấy khai sinh": "Bản sao", "Học bạ": "Bản gốc"}, [], None, True))
    assert services.con_thieu(rec) == []


def test_nhap_hoc_hang_loat_bo_qua_va_loi_giua_chung(storage, monkeypatch):
    ids = []
    for i in range(3):
        ts = services.save_tuyen_sinh(storage, {**HS, "SDT": f"090000010{i}",
                                                "HoTenHS": f"Học Sinh {i}"})
        services.set_trang_thai(storage, ts["id"], "Nộp hồ sơ")
        ids.append(ts["id"])
    recs = [services.nhap_hoc_of(storage, i) for i in ids]
    services.xac_nhan_nhap_hoc(storage, recs[0]["id"])
    recs[0] = storage.get_item(NHAP_HOC.name, recs[0]["id"])
    goc = services.xac_nhan_nhap_hoc
    dem = {"n": 0}

    def hong(*a, **k):
        dem["n"] += 1
        if dem["n"] == 2:
            raise ConnectionError("mất mạng")
        return goc(*a, **k)

    monkeypatch.setattr("tuyensinh.thu_tuc.xac_nhan_nhap_hoc", hong)
    with pytest.raises(services.LoiGiuaChung) as e:
        services.xac_nhan_nhap_hoc_nhieu(storage, recs)
    assert (e.value.xong, e.value.tong) == (1, 2)
    monkeypatch.setattr("tuyensinh.thu_tuc.xac_nhan_nhap_hoc", goc)
    recs = [storage.get_item(NHAP_HOC.name, r["id"]) for r in recs]
    assert services.xac_nhan_nhap_hoc_nhieu(storage, recs) == (1, 2)  # chỉ làm nốt em còn lại
    assert all(_buoc(storage, i) == "Nhập học" for i in ids)


def test_khong_nhap_hoc_em_da_rut(storage):
    ts = services.save_tuyen_sinh(storage, HS)
    services.set_trang_thai(storage, ts["id"], "Nộp hồ sơ")
    nh = services.nhap_hoc_of(storage, ts["id"])
    storage.update_item(NHAP_HOC.name, nh["id"], {"TinhTrangHS": "Rút hồ sơ"})
    with pytest.raises(ValueError, match="Rút hồ sơ"):
        services.xac_nhan_nhap_hoc(storage, nh["id"])


def test_hoan_tac_nop_ho_so_xoa_ho_so_vua_tao_neu_chua_ghi_gi(storage):
    ts = services.save_tuyen_sinh(storage, HS)
    services.set_trang_thai(storage, ts["id"], "Nộp hồ sơ")
    services.hoan_tac_buoc(storage, ts["id"], "Nộp hồ sơ", "Tư vấn", xoa_ho_so_moi=True)
    assert _buoc(storage, ts["id"]) == "Tư vấn"
    assert services.nhap_hoc_of(storage, ts["id"]) is None
    # đã nhập học phí -> giữ hồ sơ
    services.set_trang_thai(storage, ts["id"], "Nộp hồ sơ")
    nh = services.nhap_hoc_of(storage, ts["id"])
    storage.update_item(NHAP_HOC.name, nh["id"], {"TongDaThu": 500000})
    services.hoan_tac_buoc(storage, ts["id"], "Nộp hồ sơ", "Tư vấn", xoa_ho_so_moi=True)
    assert services.nhap_hoc_of(storage, ts["id"]) is not None
