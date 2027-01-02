"""Sao lưu định kỳ (2.34.0) — toàn bộ dữ liệu app ra một file Excel.

- Mỗi list một trang tính (tiêu đề cột là nhãn tiếng Việt, thêm cột ID), trang đầu "Thông tin"
  ghi thời gian + số dòng từng list. Không chép mật khẩu (kể cả dạng đã mã hóa).
- Lưu vào thư viện tài liệu SharePoint (thư mục SAO_LUU_THU_MUC, mặc định
  "Shared Documents/SaoLuu_TuyenSinh") qua chính flow Power Automate của app; giữ GIU_LAI bản mới
  nhất, bản cũ hơn tự xóa. Chạy thử cục bộ (BACKEND=local): lưu vào thư mục sao_luu/ cạnh file DB.
- Định kỳ: (1) GitHub Actions chạy `python -m tuyensinh.sao_luu` mỗi tuần (workflow sao-luu.yml,
  cần secret PA_FLOW_URL / PA_KEY / SP_SITE_URL); (2) dự phòng trong app: Quản trị mở app khi bản
  mới nhất đã quá CHU_KY_NGAY ngày -> app tự sao lưu ở nền.
File sao lưu có dữ liệu học sinh: KHÔNG commit vào git, không gửi ra ngoài SharePoint của trường.
"""
from __future__ import annotations

import base64
import io
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import pandas as pd

from . import config
from .excel_an_toan import chan_cong_thuc_ws
from .schema import ALL_LISTS, TAI_KHOAN, ListDef

log = logging.getLogger(__name__)

CHU_KY_NGAY = int(config.get("SAO_LUU_NGAY", 7) or 7)  # sao lưu lại sau ngần này ngày
GIU_LAI = int(config.get("SAO_LUU_GIU", 12) or 12)    # số bản giữ lại (12 tuần ≈ 3 tháng)
TIEN_TO = "SaoLuu_TuyenSinh_"
BO_COT = {(TAI_KHOAN.name, "MatKhau")}  # không bao giờ chép vào file sao lưu
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@dataclass
class BanSaoLuu:
    ten: str
    luc: datetime
    kich_thuoc: int
    duong_dan: str = ""  # SharePoint: đường dẫn mở trên web; cục bộ: đường dẫn file


def ten_file(luc: datetime | None = None) -> str:
    return f"{TIEN_TO}{(luc or datetime.now()):%Y-%m-%d_%H%M}.xlsx"


def _sheet(ten: str, dung: set[str]) -> str:
    bad = '[]:*?/\\'
    s = "".join("-" if c in bad else c for c in ten)[:31] or "List"
    i, goc = 2, s
    while s in dung:
        s = f"{goc[:28]}~{i}"
        i += 1
    dung.add(s)
    return s


def _bang(ld: ListDef, items: list[dict]) -> pd.DataFrame:
    cot = [f for f in ld.fields if (ld.name, f.key) not in BO_COT]
    rows = [{"ID": it.get("id", ""), **{f.label: it.get(f.key, "") for f in cot},
             "Tạo lúc": it.get("Created", ""), "Sửa lúc": it.get("Modified", "")} for it in items]
    return pd.DataFrame(rows, columns=["ID", *[f.label for f in cot], "Tạo lúc", "Sửa lúc"])


def tao_file(storage, lists=ALL_LISTS, luc: datetime | None = None) -> tuple[bytes, dict]:
    """(nội dung file Excel, {tên list: số dòng}). List chưa tạo trên SharePoint thì bỏ qua."""
    luc = luc or datetime.now()
    dem, bang = {}, {}
    for ld in lists:
        try:
            items = storage.list_items(ld.name)
        except Exception as e:  # list chưa có -> bỏ qua; lỗi khác -> báo lên
            if "does not exist" in str(e) or "no such" in str(e).lower():
                continue
            raise
        bang[ld] = _bang(ld, items)
        dem[ld.name] = len(items)
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        dung: set[str] = set()
        info = pd.DataFrame([{"Danh sách": ld.title, "Tên list": ld.name, "Số dòng": dem[ld.name]}
                             for ld in bang])
        ten = _sheet("Thông tin", dung)
        pd.DataFrame({"Sao lưu lúc": [f"{luc:%d/%m/%Y %H:%M}"],
                      "Ghi chú": ["Bản sao lưu app Tuyển sinh Tân Phú — có dữ liệu học sinh, "
                                  "chỉ lưu trong SharePoint của trường. Không chứa mật khẩu."]}
                     ).to_excel(w, sheet_name=ten, index=False)
        info.to_excel(w, sheet_name=ten, index=False, startrow=3)
        for ld, df in bang.items():
            s = _sheet(ld.title, dung)
            df.astype(str).replace({"None": "", "nan": "", "NaT": ""}).to_excel(
                w, sheet_name=s, index=False)
            chan_cong_thuc_ws(w.sheets[s])  # ô bắt đầu bằng = + - @ không thành công thức
    return buf.getvalue(), dem


# ------------------------------------------------------------------ nơi lưu
def _thu_muc_sp(storage) -> str:
    """Đường dẫn server-relative của thư mục sao lưu, vd /sites/TS/Shared Documents/SaoLuu."""
    from urllib.parse import urlparse

    rel = str(config.get("SAO_LUU_THU_MUC", "Shared Documents/SaoLuu_TuyenSinh")).strip("/")
    site = urlparse(getattr(storage, "site_url", "") or "").path.rstrip("/")
    return f"{site}/{rel}"


def _thu_muc_cuc_bo() -> Path:
    db = Path(config.get("LOCAL_DB", "data_local.sqlite3"))
    return db.parent / "sao_luu"


def _la_sp(storage) -> bool:
    return hasattr(storage, "call") and hasattr(storage, "site_url")


def _q(s: str) -> str:
    return quote(s.replace("'", "''"), safe="/")


def luu(storage, data: bytes, ten: str) -> str:
    """Lưu file, trả về đường dẫn. SharePoint: tạo thư mục (nếu chưa có) rồi tải file lên."""
    if not _la_sp(storage):
        d = _thu_muc_cuc_bo()
        d.mkdir(parents=True, exist_ok=True)
        (d / ten).write_bytes(data)
        return str(d / ten)
    tm = _thu_muc_sp(storage)
    try:
        storage.call("POST", f"_api/web/folders/add('{_q(tm)}')")
    except RuntimeError:
        log.debug("Thư mục sao lưu có thể đã có", exc_info=True)
    # body dạng {"$content-type", "$content"} = nội dung nhị phân (base64) trong Power Automate
    storage.call("POST", f"_api/web/GetFolderByServerRelativeUrl('{_q(tm)}')/Files/add("
                         f"url='{_q(ten)}',overwrite=true)",
                 {"$content-type": XLSX, "$content": base64.b64encode(data).decode()})
    return f"{storage.site_url.split('/sites/')[0]}{tm}/{ten}" if "/sites/" in storage.site_url \
        else f"{tm}/{ten}"


def danh_sach(storage) -> list[BanSaoLuu]:
    """Các bản sao lưu đang có, mới nhất trước."""
    out: list[BanSaoLuu] = []
    if not _la_sp(storage):
        d = _thu_muc_cuc_bo()
        for f in d.glob(f"{TIEN_TO}*.xlsx") if d.exists() else []:
            try:  # giờ sao lưu lấy theo tên file (không đổi khi chép / sửa file)
                luc = datetime.strptime(f.stem.removeprefix(TIEN_TO), "%Y-%m-%d_%H%M")
            except ValueError:
                luc = datetime.fromtimestamp(f.stat().st_mtime)
            out.append(BanSaoLuu(f.name, luc, f.stat().st_size, str(f)))
    else:
        tm = _thu_muc_sp(storage)
        try:
            data = storage.call("GET", f"_api/web/GetFolderByServerRelativeUrl('{_q(tm)}')/Files"
                                       "?$select=Name,Length,TimeCreated,ServerRelativeUrl")
        except RuntimeError as e:
            if "does not exist" in str(e) or "404" in str(e) or "FileNotFound" in str(e):
                return []
            raise
        goc = storage.site_url.split("/sites/")[0] if "/sites/" in storage.site_url else ""
        for f in data.get("value", []):
            if str(f.get("Name", "")).startswith(TIEN_TO):
                try:
                    luc = datetime.fromisoformat(str(f.get("TimeCreated")).replace("Z", "+00:00"))
                    luc = luc.astimezone().replace(tzinfo=None)
                except ValueError:
                    luc = datetime.min
                out.append(BanSaoLuu(f["Name"], luc, int(f.get("Length") or 0),
                                     goc + str(f.get("ServerRelativeUrl") or "")))
    return sorted(out, key=lambda b: b.luc, reverse=True)


def don_dep(storage, giu: int = GIU_LAI) -> int:
    """Xóa các bản cũ hơn `giu` bản mới nhất. Trả về số bản đã xóa."""
    cu = danh_sach(storage)[giu:]
    for b in cu:
        if not _la_sp(storage):
            Path(b.duong_dan).unlink(missing_ok=True)
        else:
            storage.call("DELETE", f"_api/web/GetFileByServerRelativeUrl("
                                   f"'{_q(_thu_muc_sp(storage) + '/' + b.ten)}')")
    return len(cu)


def sao_luu(storage, luc: datetime | None = None) -> tuple[BanSaoLuu, dict, int]:
    """Tạo + lưu + dọn bản cũ. Trả về (bản vừa lưu, số dòng từng list, số bản cũ đã xóa)."""
    luc = luc or datetime.now()
    data, dem = tao_file(storage, luc=luc)
    ten = ten_file(luc)
    dd = luu(storage, data, ten)
    try:
        xoa = don_dep(storage)
    except Exception:  # dọn bản cũ lỗi không làm hỏng bản vừa lưu
        log.warning("Không dọn được bản sao lưu cũ", exc_info=True)
        xoa = 0
    return BanSaoLuu(ten, luc, len(data), dd), dem, xoa


def den_han(ds: list[BanSaoLuu], bay_gio: datetime | None = None,
            chu_ky: int = CHU_KY_NGAY) -> bool:
    """Đến hạn sao lưu: chưa có bản nào, hoặc bản mới nhất đã quá `chu_ky` ngày."""
    if not ds:
        return True
    return ((bay_gio or datetime.now()) - ds[0].luc).total_seconds() >= chu_ky * 86400


def main() -> int:
    """GitHub Actions / dòng lệnh: sao lưu một lần. Thiếu cấu hình Power Automate -> bỏ qua."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if config.backend() != "powerautomate" or not (
            config.get("PA_FLOW_URL") or config.section("powerautomate").get("flow_url")):
        print("Chưa cấu hình BACKEND=powerautomate + PA_FLOW_URL — bỏ qua sao lưu.")
        return 0
    from .storage import create_storage

    st = create_storage()
    b, dem, xoa = sao_luu(st)
    print(f"Đã sao lưu {b.ten} ({b.kich_thuoc // 1024} KB, {sum(dem.values())} dòng, "
          f"{len(dem)} list); xóa {xoa} bản cũ.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
