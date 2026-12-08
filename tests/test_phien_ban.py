import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import tuyensinh  # noqa: E402
from tuyensinh import phien_ban as PB  # noqa: E402


def test_phien_ban_tang_dan_va_ngay_khong_lui():
    bans = [PB.so(b) for b, *_ in PB.LICH_SU]
    assert len(set(bans)) == len(bans), "trùng số phiên bản"
    assert bans == sorted(bans, reverse=True), "phiên bản mới phải lớn hơn và nằm trên đầu"
    ngay = [datetime.strptime(n, "%d/%m/%Y") for _, n, *_ in PB.LICH_SU]
    assert ngay == sorted(ngay, reverse=True)
    for b, _, tieu_de, thay_doi in PB.LICH_SU:
        assert tieu_de and thay_doi, f"bản {b} thiếu nội dung"


def test_phien_ban_hien_tai_la_ban_moi_nhat():
    assert tuyensinh.__version__ == PB.PHIEN_BAN == PB.LICH_SU[0][0]
    assert PB.so("2.10.0") > PB.so("2.9.9")
