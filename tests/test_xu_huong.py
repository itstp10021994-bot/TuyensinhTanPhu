"""Trang Xu hướng: tính kỳ, ngày chưa công bố, tải lỗi vẫn dùng bản cũ."""
import sys
from pathlib import Path

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tuyensinh import xu_huong as XH  # noqa: E402

DATA = {"days": [f"2026-12-{d:02d}" for d in range(1, 7)], "news_from": "2026-12-01",
        "news_total": [10, 10, 0, 20, 5, 5],
        "topics": [{"id": "a", "name": "A", "news": [1] * 6, "suggestions": {"x": ["x1"]},
                    "wiki": {"p": [1, 1, 1, 1, 1, None], "q": [2, 2, 2, 2, None, None]}}],
        "keywords": [{"term": "k", "topic": "a", "news": [0, 0, 0, 0, 1, 2]}],
        "articles": [{"title": "T", "source": "S", "at": "2026-12-06T08:00+07:00",
                      "url": "javascript:alert(1)", "topics": ["a"]}]}


@pytest.fixture(autouse=True)
def _xoa_dem():
    XH._DEM.clear()
    yield
    XH._DEM.clear()


def test_ky_so_voi_ky_truoc():
    v = XH.ky(DATA, DATA["news_total"], 3, "2026-12-01")
    assert (v["so"], v["doi"]) == (30, 50)
    assert XH.ky(DATA, DATA["news_total"], 3, "2026-12-02")["doi"] is None  # chưa đủ lịch sử


def test_wiki_khong_cong_hut_ngay_thieu():
    w = XH.wiki(DATA["topics"])
    assert w == [3, 3, 3, 3, None, None]
    assert XH.ky(DATA, w, 2)["ngay"] == ["2026-12-03", "2026-12-04"]
    assert XH.wiki([{"wiki": {}}]) == [] and XH.ky(DATA, [], 7)["so"] == 0


def test_bang_va_link_khong_an_toan():
    assert XH.bang_tu_khoa(DATA, "A", 3)["Số bài"].tolist() == [3]
    assert XH.bang_bai_viet(DATA, XH.TAT_CA)["Mở"].tolist() == [None]


def test_video_theo_ky_khong_trung():
    v = {"title": "V", "channel": "C", "url": "https://y/1", "at": "2026-12-06T08:00+07:00", "views": 5}
    cu = {**v, "url": "https://y/2", "at": "2026-12-01T08:00+07:00", "views": 9}
    ds = [{"videos": [v, cu]}, {"videos": [v]}]
    assert XH.video(DATA, ds, 3) == [v]
    assert XH.video(DATA, ds, 6) == [cu, v]
    assert XH.bang_video(DATA, "A", 3).empty and XH.bang_ung_dung(DATA).empty  # số liệu bản cũ


def test_tai_loi_dung_ban_cu(monkeypatch):
    class R:
        def raise_for_status(self): ...
        def json(self): return DATA

    goi = []

    def loi(*a, **k):
        goi.append(1)
        raise requests.ConnectionError

    monkeypatch.setattr(XH.requests, "get", loi)
    assert XH.tai() == (None, "ConnectionError")
    XH.tai()
    assert len(goi) == 1  # vừa lỗi: chưa thử lại ngay
    XH._DEM.clear()
    monkeypatch.setattr(XH.requests, "get", lambda *a, **k: R())
    assert XH.tai() == (DATA, "")
    XH._DEM["at"] -= XH.TTL + 1
    monkeypatch.setattr(XH.requests, "get", loi)
    assert XH.tai() == (DATA, "ConnectionError")


def test_luot_tim_gop_tphcm_va_ca_nuoc():
    t = {"current": [{"term": "a", "traffic": 500}, {"term": "b", "traffic": 200}],
         "hcm": [{"term": "a", "traffic": 100}, {"term": "c", "traffic": 300}],
         "education": [{"term": "học phí", "traffic": 200, "last_seen": "2026-12-23T10:00+07:00"}]}
    df = XH.bang_luot_tim({"trends": t})
    assert df["Từ khóa"].tolist() == ["c", "a", "b"]
    assert df["Cả nước"].isna().tolist() == [True, False, False]
    assert XH.bang_luot_tim({"trends": {"current": []}}).empty  # số liệu bản cũ chưa có TP.HCM
    assert XH.bang_thinh_hanh({"trends": t})["Nơi"].tolist() == ["Cả nước"]
