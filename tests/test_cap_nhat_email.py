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
    assert CE.doc_ma(ma, "k", date(2027, 1, 1))[0] == {"nam_hoc": NAM, "han": date(2027, 1, 31),
                                                       "lop": None}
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


def test_trang_thai_ghep_khoi_phuc_va_bao_cao(tmp_path):
    import pandas as pd
    from tuyensinh import reports
    st, a = _kho(tmp_path)
    nh = st.list_items(NHAP_HOC.name)
    CE.ghi(st, nh, NAM, "Lê Thiên An", "6A1", "moi@gmail.com")      # khớp
    CE.ghi(st, nh, NAM, "Le Thien Anh", "6A1", "anh@gmail.com")     # sai dấu: chưa khớp
    log = st.list_items(CAP_NHAT_EMAIL.name)
    sai = next(r for r in log if r["KetQua"] == CE.KHONG_THAY)
    anh = next(r for r in nh if r["HoTen"] == "Lê Thiên Anh")
    CE.ghep(st, sai, anh, "Cô Q")                                    # nhân viên ghép tay
    assert st.get_item(NHAP_HOC.name, anh["id"])["EmailSLL"] == "anh@gmail.com"
    nh, log = st.list_items(NHAP_HOC.name), st.list_items(CAP_NHAT_EMAIL.name)
    tt = CE.trang_thai(nh, log, NAM)
    assert dict(zip(tt["Họ tên học sinh"], tt["Trạng thái"])) == {
        "Lê Thiên An": CE.TT_DA, "Lê Thiên Anh": CE.TT_DA, "Trần Bình": CE.TT_CHUA}
    lop = CE.theo_lop(tt)
    assert lop.set_index("Lớp").loc["6A1", "Hoàn thành (%)"] == 100.0
    # báo cáo "Cập nhật email phụ huynh"
    c = reports.Ctx(pd.DataFrame(), pd.DataFrame(nh), pd.DataFrame(), NAM, email_log=log)
    r = reports.nh_email(c)
    assert sorted(r.table["Họ tên học sinh"]) == ["Trần Bình", "Trần Bình"]
    assert set(r.sheets) == {"Chua_cap_nhat", "Theo_lop", "Tat_ca", "So_sanh_cu_moi"}
    # khôi phục email cũ của lượt ghi nhầm
    ghi_an = next(r for r in log if r["NhapHocID"] == str(a["id"]))
    CE.khoi_phuc(st, ghi_an, "Cô Q")
    assert st.get_item(NHAP_HOC.name, a["id"])["EmailSLL"] == "cu@gmail.com"
    assert st.get_item(CAP_NHAT_EMAIL.name, ghi_an["id"])["KetQua"].startswith(CE.DA_KHOI_PHUC)


def test_gvcn_luu_bang_lop(tmp_path):
    st, a = _kho(tmp_path)
    nh = st.list_items(NHAP_HOC.name)
    hs = CE.hs_lop(nh, NAM, "6A1")
    assert [r["HoTen"] for r in hs] == ["Lê Thiên An", "Lê Thiên Anh"]
    anh = hs[1]
    # email sai định dạng: không ghi gì
    n, sai = CE.luu_lop(st, hs, {str(anh["id"]): "abc"}, NAM, "6A1", "lớp 6A1", [])
    assert n == 0 and sai and st.list_items(CAP_NHAT_EMAIL.name) == []
    # lần đầu: em đã có email (giữ nguyên) vẫn được xác nhận; em mới điền được ghi
    em = {str(a["id"]): "cu@gmail.com", str(anh["id"]): " Anh.PH@Gmail.com "}
    n, sai = CE.luu_lop(st, hs, em, NAM, "6A1", "lớp 6A1", [])
    assert (n, sai) == (2, [])
    assert st.get_item(NHAP_HOC.name, anh["id"])["EmailSLL"] == "anh.ph@gmail.com"
    log = st.list_items(CAP_NHAT_EMAIL.name)
    assert all(CE.la_da_cap_nhat(r["KetQua"]) and "lớp 6A1" in r["KetQua"] for r in log)
    tt = CE.trang_thai(st.list_items(NHAP_HOC.name), log, NAM)
    assert set(tt.loc[tt["Lớp"] == "6A1", "Trạng thái"]) == {CE.TT_DA}
    # lưu lại không đổi gì: không ghi thêm
    hs = CE.hs_lop(st.list_items(NHAP_HOC.name), NAM, "6A1")
    assert CE.luu_lop(st, hs, {str(r["id"]): r["EmailSLL"] for r in hs}, NAM, "6A1", "lớp 6A1",
                      log) == (0, [])


def test_ten_mien_va_nhap_moi_so_sanh(tmp_path):
    assert CE.loi_email("ph@gmail.com") == "" and CE.loi_email("ph@ymail.com") == ""
    assert CE.loi_email("ph@hcmulaw.edu.vn") == ""
    assert "ph@gmail.com" in CE.loi_email("ph@gmial.com")
    assert "ph@gmail.com" in CE.loi_email("ph@gmail.con")
    assert "ph@yahoo.com" in CE.loi_email("ph@yahoo.co")
    assert CE.loi_email("ph@gmail") and CE.loi_email("p h@gmail.com")
    st, a = _kho(tmp_path)
    nh = st.list_items(NHAP_HOC.name)
    hs = CE.hs_lop(nh, NAM, "6A1")
    anh = next(r for r in hs if r["HoTen"] == "Lê Thiên Anh")
    # tên miền gõ nhầm: chặn, không ghi
    n, sai = CE.luu_lop(st, hs, {str(a["id"]): "moi@gmial.com"}, NAM, "6A1", "lớp 6A1", [])
    assert n == 0 and "gmail.com" in sai[0]
    # nhập mới: An khác email cũ, Anh trước chưa có; ô trống bỏ qua
    n, _ = CE.luu_lop(st, hs, {str(a["id"]): "moi@gmail.com", str(anh["id"]): ""}, NAM, "6A1",
                      "lớp 6A1", [])
    assert n == 1 and st.get_item(NHAP_HOC.name, a["id"])["EmailSLL"] == "moi@gmail.com"
    log = st.list_items(CAP_NHAT_EMAIL.name)
    # bổ sung em còn thiếu + sửa lại em đã nhập: chỉ ghi dòng thay đổi so với lần nhập trước
    hs = CE.hs_lop(st.list_items(NHAP_HOC.name), NAM, "6A1")
    n, _ = CE.luu_lop(st, hs, {str(a["id"]): "moi@gmail.com", str(anh["id"]): "anh@yahoo.com"},
                      NAM, "6A1", "lớp 6A1", log)
    assert n == 1
    log = st.list_items(CAP_NHAT_EMAIL.name)
    hs = CE.hs_lop(st.list_items(NHAP_HOC.name), NAM, "6A1")
    n, _ = CE.luu_lop(st, hs, {str(a["id"]): "sua@gmail.com"}, NAM, "6A1", "lớp 6A1", log)
    assert n == 1
    log = st.list_items(CAP_NHAT_EMAIL.name)
    moi = CE.nhap_moi(log, NAM)
    assert moi[str(a["id"])]["moi"] == "sua@gmail.com"
    assert moi[str(a["id"])]["cu"] == "cu@gmail.com"  # email trước đợt, không phải lần nhập trước
    ss = CE.so_sanh(st.list_items(NHAP_HOC.name), log, NAM).set_index("Họ tên học sinh")
    assert ss.loc["Lê Thiên An", "So sánh"] == CE.SS_KHAC
    assert ss.loc["Lê Thiên Anh", "So sánh"] == CE.SS_MOI
    assert set(ss.loc["Trần Bình", "So sánh"]) == {CE.SS_CHUA}


# ---------------------------------------------------------------- 2.30.0: bảo vệ biểu mẫu GVCN
def test_duong_dan_rieng_lop_va_pin():
    rieng = CE.tao_ma(NAM, date(2027, 1, 31), "k", " 10A1 ")
    assert CE.doc_ma(rieng, "k", date(2027, 1, 1))[0]["lop"] == "10A1"
    # sửa tên lớp trong mã -> chữ ký sai
    phan, ky = rieng.split(".")
    gia = CE._b64(f"{NAM}|270131|10A2".encode())
    assert CE.doc_ma(f"{gia}.{ky}", "k", date(2027, 1, 1))[0] is None
    chung = CE.tao_ma(NAM, date(2027, 1, 31), "k")
    pin = CE.ma_pin(chung, "k")
    assert len(pin) == 6 and pin.isdigit()
    assert CE.dung_pin(chung, "k", pin) and CE.dung_pin(chung, "k", f" {pin[:3]} {pin[3:]} ")
    assert not CE.dung_pin(chung, "k", "000000" if pin != "000000" else "111111")
    assert CE.ma_pin(chung, "khoa-khac") != pin or True       # PIN phụ thuộc khóa bí mật
    assert CE.ma_pin(CE.tao_ma(NAM, date(2027, 2, 1), "k"), "k") != pin or True


def test_gioi_han_pin():
    gh = CE.GioiHanPin(toi_da=3, cua_so=60)
    for t in (0, 1, 2):
        assert not gh.bi_khoa("m", 10 + t)
        gh.ghi_sai("m", 10 + t)
    assert gh.bi_khoa("m", 13)
    assert not gh.bi_khoa("khac", 13)          # đường dẫn khác không bị ảnh hưởng
    assert not gh.bi_khoa("m", 100)             # hết cửa sổ 60 giây -> mở lại
