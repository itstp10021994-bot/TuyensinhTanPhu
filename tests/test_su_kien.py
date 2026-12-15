import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tuyensinh import su_kien as SK  # noqa: E402
from tuyensinh.schema import TUYEN_SINH  # noqa: E402
from tuyensinh.storage.local import LocalStorage  # noqa: E402

BM = "bi-mat-thu"
NAM = "2027-2028"


def test_ma_ky_dung_sai_va_het_han():
    ma = SK.tao_ma("  Ngày hội   tư vấn 14/12  ", NAM, date(2026, 12, 31), BM)
    sk, loi = SK.doc_ma(ma, BM, date(2026, 12, 15))
    assert loi == "" and sk == {"ten": "Ngày hội tư vấn 14/12", "nam_hoc": NAM,
                                "han": date(2026, 12, 31)}
    assert SK.doc_ma(ma, "khoa-khac", date(2026, 12, 15))[0] is None      # sai khóa ký
    phan, ky = ma.split(".")
    sua = SK._b64(SK._unb64(phan).replace("14/12".encode(), "15/12".encode()))
    assert SK.doc_ma(f"{sua}.{ky}", BM, date(2026, 12, 15))[0] is None     # sửa nội dung
    assert "hết hạn" in SK.doc_ma(ma, BM, date(2027, 1, 1))[1]
    assert SK.doc_ma("rac", BM)[0] is None


def _d(**k):
    d = {"HoTenHS": "Phạm Gia Bảo", "Khoi": "10", "TenLienHe": "Phạm Văn A",
         "SDT": "090 123 4567", "DongY": True, "CheDo": "Nội trú", "PhanHe": "Chưa rõ",
         "CauHoi": "Học phí nội trú?"}
    return {**d, **k}


def test_kiem_tra_va_ban_ghi():
    assert SK.kiem_tra(_d()) == []
    assert len(SK.kiem_tra(_d(HoTenHS=" ", Khoi="13", SDT="123", DongY=False))) == 4
    sk = {"ten": "Ngày hội 14/12", "nam_hoc": NAM, "han": date(2026, 12, 31)}
    r = SK.ban_ghi(_d(), sk, date(2026, 12, 14))
    assert r["Nguon"] == "Sự kiện tuyển sinh" and r["SuKien"] == "Ngày hội 14/12"
    assert (r["NamHoc"], r["NgayLienHe"], r["SDT"], r["TrangThai"]) == \
        (NAM, "2026-12-14", "0901234567", "Tư vấn")
    assert "PhanHe" not in r and r["GhiChu"].endswith("Học phí nội trú?")


def test_ghi_dang_ky_moi_va_trung(tmp_path):
    st = LocalStorage(tmp_path / "t.db")
    sk = {"ten": "Ngày hội 14/12", "nam_hoc": NAM, "han": date(2026, 12, 31)}
    assert SK.ghi_dang_ky(st, st.list_items(TUYEN_SINH.name), SK.ban_ghi(_d(), sk)) == "moi"
    # cùng họ tên + SĐT, năm học: không tạo bản trùng, ghi thêm vào nội dung trao đổi
    sk2 = {**sk, "ten": "Open day 20/12"}
    assert SK.ghi_dang_ky(st, st.list_items(TUYEN_SINH.name), SK.ban_ghi(_d(), sk2)) == "trung"
    (r,) = st.list_items(TUYEN_SINH.name)
    assert "đăng ký lại tại sự kiện Open day 20/12" in r["GhiChu"]


def test_gioi_han_goi_don():
    g = SK.GioiHan(n=2, giay=60)
    assert g.cho_phep("a", 0) and g.cho_phep("a", 1) and not g.cho_phep("a", 2)
    assert g.cho_phep("b", 2) and g.cho_phep("a", 61)
