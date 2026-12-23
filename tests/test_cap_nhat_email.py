import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tuyensinh import cap_nhat_email as CE  # noqa: E402
from tuyensinh.schema import CAP_NHAT_EMAIL, NHAP_HOC  # noqa: E402
from tuyensinh.storage.local import LocalStorage  # noqa: E402

NAM = "2026-2027"


def test_ma_ky_va_het_han():
    ma = CE.tao_ma(NAM, date(2027, 1, 31), "k")
    assert CE.doc_ma(ma, "k", date(2027, 1, 1))[0] == {"nam_hoc": NAM, "han": date(2027, 1, 31)}
    assert CE.doc_ma(ma, "khac", date(2027, 1, 1))[0] is None
    assert "kết thúc" in CE.doc_ma(ma, "k", date(2027, 2, 1))[1]
    assert CE.doc_ma("rac", "k")[0] is None


def _kho(tmp_path):
    st = LocalStorage(tmp_path / "t.db")
    mk = lambda **d: st.create_item(NHAP_HOC.name, {"NamHoc": NAM, **d})  # noqa: E731
    a = mk(HoTen="Lê Thiên An", LopHoc="6A1", EmailSLL="cu@gmail.com", DienThoaiSLL="0901")
    mk(HoTen="Lê Thiên Anh", LopHoc="6A1")
    mk(HoTen="Trần Bình", LopHoc="7A2")
    mk(HoTen="Trần Bình", LopHoc="7A2")                       # trùng tên cùng lớp
    mk(HoTen="Võ Rút", LopHoc="8A1", TinhTrangHS="Rút hồ sơ")  # không còn học
    mk(HoTen="Năm cũ", LopHoc="9A1", NamHoc="2025-2026")
    return st, a


def test_lop_kiem_tra_va_ghi(tmp_path):
    st, a = _kho(tmp_path)
    nh = st.list_items(NHAP_HOC.name)
    lops = CE.ds_lop(nh, NAM)
    assert lops == ["6A1", "7A2"]
    assert CE.kiem_tra("Lê Thiên An", "6A1", "ph@gmail.com", lops) == []
    assert len(CE.kiem_tra(" ", "8A1", "sai-email", lops)) == 3
    # khớp đúng 1 em (không phân biệt hoa thường / khoảng trắng): ghi Email SLL, nhật ký giữ email cũ
    assert CE.ghi(st, nh, NAM, "  lê thiên  AN ", "6A1", "PH.Moi@Gmail.com") == CE.DA_CAP_NHAT
    assert st.get_item(NHAP_HOC.name, a["id"])["EmailSLL"] == "ph.moi@gmail.com"
    assert CE.ghi(st, nh, NAM, "Trần Bình", "7A2", "x@y.vn") == CE.TRUNG_TEN
    assert CE.ghi(st, nh, NAM, "Lê Thiên", "6A1", "x@y.vn") == CE.KHONG_THAY
    log = st.list_items(CAP_NHAT_EMAIL.name)
    assert [r["KetQua"] for r in log] == [CE.DA_CAP_NHAT, CE.TRUNG_TEN, CE.KHONG_THAY]
    assert log[0]["EmailCu"] == "cu@gmail.com" and log[0]["NhapHocID"] == str(a["id"])


def test_danh_sach_chua_cap_nhat(tmp_path):
    st, a = _kho(tmp_path)
    nh = st.list_items(NHAP_HOC.name)
    chua_co = CE.chua_cap_nhat(nh, [], NAM)
    assert sorted(chua_co["Họ tên học sinh"]) == ["Lê Thiên Anh", "Trần Bình", "Trần Bình"]
    assert len(CE.chua_cap_nhat(nh, [], NAM, "chua_gui")) == 4  # kể cả em đã có email cũ
    CE.ghi(st, nh, NAM, "Lê Thiên An", "6A1", "ph@gmail.com")
    con = CE.chua_cap_nhat(st.list_items(NHAP_HOC.name), st.list_items(CAP_NHAT_EMAIL.name),
                           NAM, "chua_gui")
    assert "Lê Thiên An" not in set(con["Họ tên học sinh"]) and len(con) == 3
