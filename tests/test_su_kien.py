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
    assert len(ma) < 80  # đường dẫn ngắn -> QR thưa, dễ quét


def test_ma_ban_1_van_doc_duoc():
    import json
    phan = SK._b64(json.dumps({"t": "Open day", "n": NAM, "h": "2026-12-31"}).encode())
    sk, _ = SK.doc_ma(f"{phan}.{SK._ky(phan, BM)}", BM, date(2026, 12, 1))
    assert sk["ten"] == "Open day" and sk["han"] == date(2026, 12, 31)


def _d(**k):
    d = {"HoTenHS": "Phạm Gia Bảo", "Khoi": "10", "TenLienHe": "Phạm Văn A",
         "SDT": "090 123 4567", "DongY": True, "CheDo": "Nội trú", "PhanHe": "Chưa rõ",
         "CauHoi": "Học phí nội trú?", "TruongCu": "THCS Tân Phú", "ThamGia": "Có"}
    return {**d, **k}


def test_kiem_tra_va_ban_ghi():
    assert SK.kiem_tra(_d()) == []
    # biểu mẫu online: họ tên HS, họ tên PH, SĐT, khối 6–12
    ph = {"HoTenHS": "Phạm Gia Bảo", "TenLienHe": "Phạm Văn A", "Khoi": "6",
          "SDT": "0901234567", "DongY": True, "TruongCu": "THCS Tân Phú", "ThamGia": "Có"}
    assert SK.kiem_tra(ph) == []
    assert SK.kiem_tra({**ph, "LinkFB": "https://www.facebook.com/pham.a"}) == []
    assert SK.kiem_tra({**ph, "LinkFB": "fb.com/pham.a"}) == []
    assert len(SK.kiem_tra({**ph, "LinkFB": "https://zalo.me/0901"})) == 1
    assert len(SK.kiem_tra({**ph, "HoTenHS": "", "TenLienHe": "", "Khoi": "5", "SDT": "123",
                            "DongY": False, "TruongCu": "", "ThamGia": None})) == 7
    r2 = SK.ban_ghi({**ph, "TenFB": "Phạm A", "LinkFB": "fb.com/pham.a", "ThamGia": "Không"},
                    {"ten": "X", "nam_hoc": NAM})
    assert r2["TruongCu"] == "THCS Tân Phú" and r2["TenLienHe"] == "Phạm Văn A"
    assert "Tên Facebook: Phạm A" in r2["GhiChu"] and "Link Facebook: fb.com/pham.a" in r2["GhiChu"]
    assert SK.tham_gia(r2["GhiChu"]) == "Không" and SK.tham_gia("") == ""
    r = SK.ban_ghi(ph, {"ten": "X", "nam_hoc": NAM})
    assert (r["HoTenHS"], r["TenLienHe"], r["Khoi"]) == ("Phạm Gia Bảo", "Phạm Văn A", "6")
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


def test_kiem_phieu_giay_va_ban_in():
    import pandas as pd
    from tuyensinh import ban_in
    from tuyensinh.ui_su_kien import kiem_phieu_giay
    sua = pd.DataFrame({"Họ và tên học sinh": ["Lê An", None, "Võ Bình"],
                        "Số điện thoại PHHS": ["0901 234 567", None, "12345"],
                        "Đăng ký vào lớp": ["Lớp 10", None, "Lớp 6"]})
    ok, loi = kiem_phieu_giay(sua)
    assert ok == [{"HoTenHS": "Lê An", "SDT": "0901 234 567", "Khoi": "10"}]
    assert len(loi) == 1 and loi[0].startswith("Dòng 3")
    url = "https://x.streamlit.app/?dk=" + SK.tao_ma("Ngày hội 14/12", NAM, date(2027, 1, 1), BM)
    for pdf in (ban_in.phieu_thong_tin_pdf("Ngày hội 14/12", NAM, url),
                ban_in.poster_pdf("Ngày hội 14/12", NAM, url)):
        assert pdf.startswith(b"%PDF") and len(pdf) > 50_000


# ---------------------------------------------------------------- chọn trường từ danh mục (2.31.0)
def test_chon_truong_tu_danh_muc():
    tinhs = SK.ds_tinh()
    assert len(tinhs) == 34 and tinhs[0] == SK.TINH_UU_TIEN        # địa giới mới, Đồng Nai đầu
    xas = SK.ds_xa(SK.TINH_UU_TIEN)
    assert xas and SK.ds_xa(None) == []
    ca_tinh = SK.ds_truong(SK.TINH_UU_TIEN)
    assert ca_tinh and SK.ds_truong(None) == []
    from tuyensinh import danh_muc
    # chỉ THCS / THPT / liên cấp (học sinh khối 6–12)
    assert all(danh_muc.cap_hoc(t, SK.TINH_UU_TIEN) not in ("Mầm non", "Tiểu học") for t in ca_tinh)
    xa = next(x for x in xas if SK.ds_truong(SK.TINH_UU_TIEN, x))
    ten = SK.ds_truong(SK.TINH_UU_TIEN, xa)[0]
    d = SK.truong_da_chon(SK.TINH_UU_TIEN, xa, ten)
    assert d == {"TruongCu": ten, "TruongCu_Tinh": SK.TINH_UU_TIEN, "TruongCu_PhuongXa": xa}
    # tên không có trong danh mục của xã đã chọn -> không nhận (không cho tự gõ)
    assert "TruongCu" not in SK.truong_da_chon(SK.TINH_UU_TIEN, xa, "Trường tự đặt")
    # Trường khác: ghi tên tự điền
    assert SK.truong_da_chon(SK.TINH_UU_TIEN, None, SK.TRUONG_KHAC, "  THCS  Mới ")["TruongCu"] == \
        "THCS Mới"
    # kiểm tra + ghi hồ sơ mang theo Tỉnh / Phường/Xã
    base = {"HoTenHS": "An", "TenLienHe": "Bình", "Khoi": "9", "SDT": "0901234567",
            "DongY": True, "ThamGia": "Có"}
    assert any("Chọn **trường" in x for x in SK.kiem_tra({**base, "TruongChon": "x"}))
    assert any("Ghi **tên trường" in x for x in SK.kiem_tra({**base, "TruongChon": SK.TRUONG_KHAC}))
    assert SK.kiem_tra({**base, **d}) == []
    rec = SK.ban_ghi({**base, **d}, {"ten": "Ngày hội", "nam_hoc": NAM})
    assert (rec["TruongCu"], rec["TruongCu_Tinh"], rec["TruongCu_PhuongXa"]) == (ten, SK.TINH_UU_TIEN, xa)
