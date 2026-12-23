"""Xu hướng giáo dục: đọc số liệu công khai do repo `trend` thu thập mỗi 3 giờ (Google News,
YouTube, App Store, Google Trends, Wikipedia…). Chỉ tải về — không gửi dữ liệu nào của app ra ngoài.

Nguồn: XU_HUONG_URL trong Secrets, mặc định file dashboard.json của repo trend trên GitHub.
"""
from __future__ import annotations

import threading
import time
from datetime import datetime

import pandas as pd
import requests

from . import config

URL = "https://raw.githubusercontent.com/itstp10021994-bot/trend/HEAD/site/data/dashboard.json"
TTL = 15 * 60  # giây dùng lại bản đã tải
CHO_LAI = 60  # tải lỗi: chờ chừng này giây mới thử lại (không bắt mỗi lần bấm phải chờ)
TAT_CA = "Tất cả chủ đề"

_KHOA = threading.Lock()
_DEM: dict = {}  # {"data", "at", "loi", "loi_at"} — dùng chung mọi phiên


def tai() -> tuple[dict | None, str]:
    """(số liệu, lỗi). Tải lỗi mà đã có bản cũ thì trả bản cũ kèm lỗi."""
    with _KHOA:
        now = time.monotonic()
        if "data" in _DEM and now - _DEM["at"] < TTL:
            return _DEM["data"], ""
        if _DEM.get("loi") and now - _DEM["loi_at"] < CHO_LAI:
            return _DEM.get("data"), _DEM["loi"]
        try:
            r = requests.get(str(config.get("XU_HUONG_URL") or URL), timeout=10)
            r.raise_for_status()
            data = r.json()
            if not data["days"] or not data["topics"]:
                raise ValueError("số liệu trống")
            _DEM.clear()
            _DEM.update(data=data, at=now)
            return data, ""
        except (requests.RequestException, ValueError, KeyError, TypeError) as e:
            _DEM.update(loi=type(e).__name__, loi_at=now)
            return _DEM.get("data"), _DEM["loi"]


def ky(data: dict, chuoi: list, n: int, tu: str | None = None) -> dict:
    """Tổng n ngày gần nhất và n ngày liền trước. Các ngày cuối None = nguồn chưa công bố, bỏ qua.
    `tu`: ngày bắt đầu có số liệu; kỳ trước nằm ngoài khoảng này thì không so sánh."""
    cuoi = len(chuoi)
    while cuoi and chuoi[cuoi - 1] is None:
        cuoi -= 1
    dau = max(0, cuoi - n)
    truoc = dau - n
    so = sum(v or 0 for v in chuoi[dau:cuoi])
    cu = (sum(v or 0 for v in chuoi[truoc:dau])
          if truoc >= 0 and (not tu or data["days"][truoc] >= tu) else None)
    return {"so": so, "doi": (so - cu) / cu * 100 if cu is not None and cu >= 10 else None,
            "dau": dau, "cuoi": cuoi, "ngay": data["days"][dau:cuoi],
            "gia_tri": [v or 0 for v in chuoi[dau:cuoi]]}


def wiki(topics: list[dict]) -> list:
    """Cộng lượt xem các bài Wikipedia; ngày còn thiếu một bài thì để None (không cộng hụt)."""
    ds = [a for t in topics for a in t["wiki"].values()]
    return [None if None in v else sum(v) for v in zip(*ds)]


def chu_doi(doi: float | None) -> str:
    if doi is None:
        return "chưa đủ số liệu kỳ trước"
    return f"{doi:+.0f}% so với kỳ trước".replace("-", "−")


def chon(data: dict, chu_de: str) -> list[dict]:
    return [t for t in data["topics"] if chu_de in (TAT_CA, t["name"])]


def chuoi_bao(data: dict, chu_de: str) -> list[int]:
    # Tổng chung không phải tổng các chủ đề: một bài có thể thuộc nhiều chủ đề
    return data["news_total"] if chu_de == TAT_CA else chon(data, chu_de)[0]["news"]


def video(data: dict, topics: list[dict], n: int) -> list[dict]:
    """Video đăng trong n ngày gần nhất (tính cả hôm nay), nhiều lượt xem trước; mỗi video một lần."""
    dau = data["days"][-n]
    ds = {v["url"]: v for t in topics for v in t.get("videos", []) if v["at"][:10] >= dau}
    return sorted(ds.values(), key=lambda v: -v["views"])


def bang_video(data: dict, chu_de: str, n: int) -> pd.DataFrame:
    dong = [{"Video": v["title"], "Lượt xem": v["views"], "Kênh": v["channel"],
             "Đăng lúc": datetime.fromisoformat(v["at"]).replace(tzinfo=None),
             "Mở": _link(v["url"])} for v in video(data, chon(data, chu_de), n)]
    return pd.DataFrame(dong, columns=["Video", "Lượt xem", "Kênh", "Đăng lúc", "Mở"])


def bang_ung_dung(data: dict) -> pd.DataFrame:
    """App Store Việt Nam, mục Giáo dục. Thay đổi: số bậc tăng (+) / giảm (−) so với 7 ngày trước."""
    dong = [{"Hạng": a["rank"], "Ứng dụng": a["name"], "Nhà phát triển": a["developer"],
             "Thay đổi": a["rank_7d"] - a["rank"] if a.get("rank_7d") else None,
             "Mở": _link(a["url"])} for a in data.get("apps", [])]
    return pd.DataFrame(dong, columns=["Hạng", "Ứng dụng", "Nhà phát triển", "Thay đổi", "Mở"])


def bang_chu_de(data: dict, n: int) -> pd.DataFrame:
    dong = []
    for t in data["topics"]:
        b = ky(data, t["news"], n, data["news_from"])
        dong.append({"Chủ đề": t["name"], "Số bài": b["so"], "Thay đổi": b["doi"],
                     "Lượt xem YouTube": sum(v["views"] for v in video(data, [t], n))})
    return pd.DataFrame(dong).sort_values("Số bài", ascending=False, ignore_index=True)


def bang_tu_khoa(data: dict, chu_de: str, n: int) -> pd.DataFrame:
    ten = {t["id"]: t["name"] for t in chon(data, chu_de)}
    dong = []
    for k in data["keywords"]:
        if k["topic"] in ten:
            v = ky(data, k["news"], n, data["news_from"])
            if v["so"]:
                dong.append({"Từ khóa": k["term"], "Diễn biến": v["gia_tri"], "Số bài": v["so"],
                             "Thay đổi": v["doi"], "Chủ đề": ten[k["topic"]]})
    df = pd.DataFrame(dong, columns=["Từ khóa", "Diễn biến", "Số bài", "Thay đổi", "Chủ đề"])
    return df.sort_values("Số bài", ascending=False, ignore_index=True)


def _link(u) -> str | None:
    return u if str(u or "").startswith(("https://", "http://")) else None


def bang_bai_viet(data: dict, chu_de: str) -> pd.DataFrame:
    ten = {t["id"] for t in chon(data, chu_de)}
    dong = [{"Tiêu đề": a["title"], "Báo": a["source"],
             "Đăng lúc": datetime.fromisoformat(a["at"]).replace(tzinfo=None),
             "Mở": _link(a.get("url"))} for a in data["articles"] if ten & set(a["topics"])]
    return pd.DataFrame(dong, columns=["Tiêu đề", "Báo", "Đăng lúc", "Mở"])


def bang_goi_y(data: dict, chu_de: str) -> pd.DataFrame:
    dong = [{"Từ gốc": goc, "Mọi người thường tìm": ds} for t in chon(data, chu_de)
            for goc, ds in t["suggestions"].items() if ds]
    return pd.DataFrame(dong, columns=["Từ gốc", "Mọi người thường tìm"])


def bang_thinh_hanh(data: dict) -> pd.DataFrame:
    """Google Trends: từ khóa giáo dục từng lọt top trong 30 ngày."""
    dong = [{"Từ khóa": t["term"], "Lượt tìm (ước tính)": t["traffic"],
             "Nơi": ", ".join(t.get("places") or ["Cả nước"]),
             "Lần cuối thấy": datetime.fromisoformat(t["last_seen"]).replace(tzinfo=None)}
            for t in data["trends"]["education"]]
    return pd.DataFrame(dong, columns=["Từ khóa", "Lượt tìm (ước tính)", "Nơi", "Lần cuối thấy"])


def bang_luot_tim(data: dict) -> pd.DataFrame:
    """Google Trends hiện tại, mọi lĩnh vực: lượt tìm ở TP.HCM và cả nước (trống = không lọt top)."""
    dong: dict[str, dict] = {}
    for cot, khoa in (("TP.HCM", "hcm"), ("Cả nước", "current")):
        for t in data["trends"].get(khoa) or []:
            dong.setdefault(t["term"], {"Từ khóa": t["term"]})[cot] = t["traffic"]
    df = pd.DataFrame(dong.values(), columns=["Từ khóa", "TP.HCM", "Cả nước"])
    return df.sort_values(["TP.HCM", "Cả nước"], ascending=False, ignore_index=True)
