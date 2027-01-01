"""Hệ thống thiết kế + thành phần giao diện dùng chung.

Nguyên tắc:
- Light Glassmorphism: xanh da trời #0369A1 trên nền gradient trời, kính mờ trắng (tối: gương graphite), thẻ trắng; màu chỉ dùng để truyền đạt trạng thái.
- Trạng thái luôn có chữ đi kèm (không dựa vào màu), nhất quán giữa bảng, badge và biểu đồ.
- Mỗi trang: tiêu đề + mô tả ngắn + vùng hành động bên phải; nội dung chia thành các khối.
- Danh sách → chọn dòng → trang chi tiết (drill-in) cho bản ghi dài; biểu mẫu ngắn mở dạng hộp thoại.
"""
from __future__ import annotations

import hashlib
import io
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from html import escape

import pandas as pd
import streamlit as st

from . import config, danh_muc, services
from .excel_an_toan import chan_cong_thuc_ws
from .schema import BOOL, CHOICE, DATE, NOTE, NUMBER, TRANG_THAI, Field, ListDef
from .storage import Storage, create_storage

# Biểu đồ Altair: nền trong suốt để nằm gọn trong thẻ trắng (phong cách macOS)
try:
    import altair as _alt

    @_alt.theme.register("tp_mac", enable=True)
    def _tp_mac():
        return _alt.theme.ThemeConfig({"config": {"background": "transparent",
                                                  "view": {"stroke": None}}})
except Exception:  # altair cũ: bỏ qua
    pass

# ---------------------------------------------------------------- tokens
# Cùng giá trị với static/styles/tokens.css (CSS) — dùng cho biểu đồ, HTML sinh từ Python.
TOKENS = {
    "brand": "#0B3B8C",
    "primary": "#0369A1", "primary_hover": "#075985", "primary_light": "#E0F2FE",
    "bg": "#EEF6FC", "surface": "#FFFFFF", "surface_2": "#F5FAFE",
    "text": "#0B1B2B", "text_2": "#3E5568", "text_3": "#536B80",
    "border": "#D3E4F0", "divider": "#E4EFF7",
    "success": "#15803D", "warning": "#B45309", "danger": "#B91C1C", "info": "#0369A1",
}
# Màu trạng thái: tên màu theme của Streamlit (tự đổi theo sáng/tối) + mã hex ngữ nghĩa.
# Luôn đi kèm biểu tượng + chữ — không truyền đạt trạng thái chỉ bằng màu.
STATUS = {
    "Tư vấn": {"color": "blue", "hex": TOKENS["info"], "icon": ":material/forum:"},
    "Nộp hồ sơ": {"color": "orange", "hex": TOKENS["warning"], "icon": ":material/description:"},
    "Nhập học": {"color": "green", "hex": TOKENS["success"], "icon": ":material/school:"},
    "Rút hồ sơ": {"color": "gray", "hex": "#7A8699", "icon": ":material/block:"},
}
STEPS = ("Tư vấn", "Nộp hồ sơ", "Nhập học")  # luồng chính; "Rút hồ sơ" là nhánh thoát
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _doc_css(ten: str) -> str:
    """Đọc file CSS trong static/styles (đọc lại khi file đổi — tiện sửa giao diện)."""
    from pathlib import Path

    f = Path(__file__).resolve().parent.parent / "static" / "styles" / ten
    return _doc_css_cache(str(f), f.stat().st_mtime)


@st.cache_resource(show_spinner=False)
def _doc_css_cache(path: str, mtime: float) -> str:  # mtime: đọc lại khi file đổi
    from pathlib import Path

    return Path(path).read_text(encoding="utf-8")


def _css() -> str:
    return ("<style>" + _doc_css("tokens.css") + "\n" +
            _doc_css("app.css") + "</style>")


def _css_toi() -> str:
    return "<style>" + _doc_css("tokens_dark.css") + "\n" + _doc_css("dark.css") + "</style>"





# ---------------------------------------------------------------- dữ liệu
@st.cache_resource
def _base_storage() -> Storage:
    return create_storage()


class _UserStorage:
    """Kho dữ liệu của phiên làm việc: mỗi lần ghi Data tuyển sinh / Hồ sơ nhập học tự lưu
    tên người thao tác (tài khoản Microsoft 365 đăng nhập) vào cột Người cập nhật."""

    def __init__(self, base: Storage, user: str):
        self._base, self._user = base, user

    def __getattr__(self, name):
        return getattr(self._base, name)

    def _stamp(self, list_name: str, data: dict) -> dict:
        from .schema import NHAP_HOC, TUYEN_SINH

        if self._user and list_name in (TUYEN_SINH.name, NHAP_HOC.name) and data:
            data = {**data, "NguoiCapNhat": self._user}
        return data

    # Mỗi lần ghi cập nhật luôn dòng đó trong bộ nhớ đệm (không tải lại cả list từ SharePoint)
    def create_item(self, list_name, data):
        rec = self._base.create_item(list_name, self._stamp(list_name, data))
        _ghi_dem(list_name, rec)
        return rec

    def update_item(self, list_name, item_id, data):
        data = self._stamp(list_name, data)
        cu = _ban_ghi_dem(list_name, item_id)
        if cu is not None and hasattr(self._base, "cap_nhat_nhanh"):
            # Power Automate: ghi rồi ghép với bản đang có (bớt 1 lần đọc lại qua flow)
            rec = self._base.cap_nhat_nhanh(list_name, item_id, data, cu)
        else:
            rec = self._base.update_item(list_name, item_id, data)
        _ghi_dem(list_name, rec, item_id)
        return rec

    def delete_item(self, list_name, item_id):
        out = self._base.delete_item(list_name, item_id)
        _ghi_dem(list_name, None, item_id)
        return out


def storage() -> Storage:
    return _UserStorage(_base_storage(), current_user())


TTL = 600  # giây: dữ liệu sửa thẳng trên SharePoint hiện lên app sau tối đa 10 phút
LOI_THU_LAI = 20  # giây: list đọc lỗi kết nối (flow chậm / giới hạn lượt) tự đọc lại sau ngần này
KIEM_TRA = 30  # giây: hỏi SharePoint list nào vừa đổi / xóa dòng để tải lại ngay


@st.cache_resource
def lam_nong() -> bool:
    """Một lần mỗi server: dựng sẵn chỉ mục danh mục (trường học, địa giới) ở luồng nền."""
    threading.Thread(target=danh_muc.lam_nong, daemon=True).start()
    return True


@st.cache_resource
def _data_store() -> dict:
    """Bộ nhớ đệm dùng chung mọi người dùng: bản ghi + DataFrame đã chuyển đổi của từng list."""
    return {"lock": threading.Lock(), "lists": {}}


def _entry(name: str) -> dict:
    store = _data_store()
    with store["lock"]:
        return store["lists"].setdefault(name, {"lock": threading.Lock()})


def _fresh(e: dict, version: int | None = None) -> bool:
    """Bản đệm còn dùng được: đã tải, chưa bị đánh dấu cũ, chưa quá TTL. (Ghi trong app cập nhật
    thẳng bản đệm — xem _ghi_dem — nên không cần tải lại cả list sau mỗi lần lưu.)"""
    return "items" in e and not e.get("cu") and time.monotonic() - e.get("at", -1e9) < TTL


def _ban_ghi_dem(name: str, item_id) -> dict | None:
    e = _data_store()["lists"].get(name) or {}
    sid = str(item_id)
    return next((r for r in e.get("items") or () if str(r.get("id")) == sid), None)


def _ghi_dem(name: str, rec: dict | None, item_id=None) -> None:
    """Cập nhật bản đệm sau khi app ghi: thêm / thay / xóa đúng một dòng; DataFrame và kết quả
    tính sẵn của list được tính lại ở lần đọc sau."""
    e = _data_store()["lists"].get(name)
    if not e or "items" not in e:
        return
    sid = str(item_id if item_id is not None else (rec or {}).get("id", ""))
    with e["lock"]:
        if rec is None and item_id is None:
            e["cu"] = True
            return
        items, thay = [], False
        for r in e["items"]:
            if str(r.get("id")) == sid:
                if rec is not None and not thay:
                    items.append(rec)
                thay = True
            else:
                items.append(r)
        if rec is not None and not thay:
            items.append(rec)
        e.update(items=items, frames={}, memo={}, ghi_moc=datetime.now(timezone.utc))


def _kiem_tra_thay_doi(st_obj: Storage):
    """Tối đa mỗi KIEM_TRA giây (chung mọi người dùng): một lần hỏi SharePoint thời điểm đổi /
    xóa dòng gần nhất của các list đã tải; list đổi sau lúc tải thì bỏ bản đệm để tải lại.
    Chạy nền — trang không phải chờ lần hỏi này."""
    store = _data_store()
    if time.monotonic() - store.get("kt_at", -1e9) < KIEM_TRA:
        return
    if not store.setdefault("kt_lock", threading.Lock()).acquire(blocking=False):
        return  # người khác đang kiểm tra
    store["kt_at"] = time.monotonic()
    threading.Thread(target=_kiem_tra_nen, args=(st_obj, store), daemon=True).start()


def _kiem_tra_nen(st_obj: Storage, store: dict):
    try:
        store["kt_at"] = time.monotonic()
        with store["lock"]:
            da_tai = {n: e for n, e in store["lists"].items() if "luc" in e}
        if not da_tai:
            return
        try:
            moc = st_obj.lan_doi_cuoi(list(da_tai))
        except Exception:  # lỗi mạng: dùng TTL như cũ
            return
        for n, t in (moc or {}).items():
            e = da_tai[n]
            # đổi sau (hoặc sát) lúc bắt đầu tải -> bản đệm có thể thiếu thay đổi đó; thay đổi do
            # chính app ghi (đã cập nhật vào bản đệm, xem _ghi_dem) thì bỏ qua
            ghi = e.get("ghi_moc")
            if t >= e["luc"] - timedelta(seconds=5) and \
                    not (ghi and t <= ghi + timedelta(seconds=5)):
                with store["lock"]:
                    if store["lists"].get(n) is e:
                        store["lists"].pop(n)
    finally:
        store["kt_lock"].release()


def _fetch(st_obj: Storage, name: str, version: int, optional: bool = False) -> dict:
    e = _entry(name)
    with e["lock"]:  # nhiều người mở cùng lúc: chỉ tải 1 lần
        if not _fresh(e, version):
            err = ""
            luc = datetime.now(timezone.utc)
            items = None
            for lan in range(2):  # lỗi kết nối tạm thời: thử lại 1 lần
                try:
                    items, err = st_obj.list_items(name), ""
                    break
                except Exception as ex:  # list tùy chọn (vd danh mục) chưa có: không chặn app
                    if not optional:
                        raise
                    err = str(ex)
                    if la_chua_co_list(err) or lan:
                        break
                    time.sleep(2)
            at = time.monotonic()
            if err and not la_chua_co_list(err):
                at -= TTL - LOI_THU_LAI  # không giữ lỗi kết nối 10 phút: đọc lại sau 20 giây
            e.update(version=version, at=at, items=items or [], frames={}, memo={},
                     error=err, luc=luc, cu=False, ghi_moc=None)
    return e


def la_chua_co_list(err: str) -> bool:
    """Lỗi do list chưa được tạo trên SharePoint (khác lỗi kết nối)."""
    return "does not exist" in str(err) or "404" in str(err)


def preload(*lds: ListDef, optional: tuple = ()):
    """Tải các list trang cần — song song — vào bộ nhớ đệm (nếu chưa có / đã cũ).

    `optional`: list không bắt buộc (lỗi -> coi như rỗng, ghi lại lỗi để trang Cài đặt báo)."""
    _kiem_tra_thay_doi(storage())
    v = data_version()
    opt = {ld.name for ld in optional}
    need = [ld.name for ld in lds if not _fresh(_entry(ld.name), v)]
    if not need:
        return
    s = storage()
    with st.spinner("Đang tải dữ liệu từ SharePoint…"):
        if len(need) == 1:
            _fetch(s, need[0], v, need[0] in opt)
        else:
            with ThreadPoolExecutor(max_workers=len(need)) as pool:
                list(pool.map(lambda n: _fetch(s, n, v, n in opt), need))


def tai_truoc(*lds: ListDef) -> None:
    """Tải trước ở luồng nền các list của những trang tài khoản được vào (chưa có / đã cũ), để
    chuyển trang không phải chờ. Trang cần list đang tải sẽ đợi đúng lần tải đó (không tải đôi)."""
    store = _data_store()
    need = [ld.name for ld in lds if not _fresh(_entry(ld.name))]
    if not need or store.get("tai_truoc"):
        return
    store["tai_truoc"] = True
    s, v = storage(), data_version()

    def chay():
        def mot(n):
            try:
                _fetch(s, n, v)
            except Exception:  # list chưa tạo / lỗi mạng: trang tự tải và báo lỗi như cũ
                pass
        try:
            with ThreadPoolExecutor(max_workers=len(need)) as pool:
                list(pool.map(mot, need))
        finally:
            store["tai_truoc"] = False

    threading.Thread(target=chay, daemon=True).start()


def list_error(ld: ListDef) -> str:
    """Lỗi lần tải gần nhất của list tùy chọn ("" nếu tải được)."""
    return _entry(ld.name).get("error", "")


def apply_giay_to():
    """Danh mục giấy tờ theo khối: lấy từ list DanhMuc_GiayTo, chưa có thì dùng mặc định."""
    from .schema import GIAY_TO

    preload(GIAY_TO, optional=(GIAY_TO,))
    services.dat_giay_to(memo(GIAY_TO, "bang", lambda: services.giay_to_tu_list(
        _entry(GIAY_TO.name)["items"])))


@st.cache_resource
def _shared_state() -> dict:
    """Bộ đếm phiên bản dữ liệu dùng chung cho mọi người dùng của server."""
    return {"version": 0, "loaded_at": datetime.now()}


def data_version() -> int:
    return _shared_state()["version"]


def invalidate():
    """Gọi sau mỗi lần ghi: mọi phiên làm việc đều đọc lại dữ liệu mới."""
    state = _shared_state()
    state["version"] += 1
    state["loaded_at"] = datetime.now()


def refresh():
    store = _data_store()
    with store["lock"]:
        store["lists"].clear()
    store.pop("nhat_ky_tat", None)
    invalidate()
    st.toast("Đã tải lại dữ liệu mới nhất từ SharePoint", icon=":material/refresh:")


def loaded_at() -> datetime:
    return _shared_state()["loaded_at"]


def records(ld: ListDef, optional: bool = False) -> list[dict]:
    """Bản ghi của list (dùng chung bộ nhớ đệm với df())."""
    preload(ld, optional=(ld,) if optional else ())
    return _entry(ld.name)["items"]


def df(ld: ListDef, nam_hoc: str | None = None) -> pd.DataFrame:
    """DataFrame của list (đã chuyển đổi sẵn, lưu đệm theo năm học). Trả về bản sao."""
    preload(ld)
    e = _entry(ld.name)
    with e["lock"]:
        frames = e["frames"]
        if None not in frames:
            frames[None] = services.to_df(ld, e["items"])
        if nam_hoc not in frames:
            base = frames[None]
            frames[nam_hoc] = base[base["NamHoc"] == nam_hoc].reset_index(drop=True)
        return frames[nam_hoc].copy()


def memo(ld: ListDef, key, fn):
    """Lưu đệm kết quả tính toán nặng trên dữ liệu của list (tự xóa khi dữ liệu đổi)."""
    if not _fresh(_entry(ld.name), data_version()):
        preload(ld)
    e = _entry(ld.name)
    key = (key, data_version())
    if key not in e["memo"]:
        e["memo"][key] = fn()
    return e["memo"][key]


def nam_hoc() -> str:
    return st.session_state.get("nam_hoc", config.default_year())


def logged_in() -> bool:
    """Đã đăng nhập (Microsoft 365 hoặc tài khoản của app)."""
    if st.session_state.get("tk"):
        return True
    try:
        return bool(st.user.is_logged_in)
    except Exception:
        return False


def current_user() -> str:
    tk = st.session_state.get("tk")
    if tk:
        return tk.get("HoTen") or tk.get("TenDangNhap") or ""
    try:
        if st.user.is_logged_in:
            return st.user.get("name") or st.user.get("email") or ""
    except Exception:
        pass
    return st.session_state.get("nguoi_dung", "")


def cookie_secret() -> str:
    """Khóa ký mã ghi nhớ đăng nhập (COOKIE_SECRET, hoặc mật khẩu quản trị / key flow)."""
    pa = config.section("powerautomate")
    return str(config.get("COOKIE_SECRET") or config.get("ADMIN_PASSWORD") or pa.get("key")
               or config.get("PA_KEY") or "tuyen-sinh-tan-phu")


_GHI_NHO_JS = """
export default function(component) {
  const { data, setStateValue } = component;
  const K = "ts_tk";
  let ma = "";
  try {
    if (data && typeof data.set === "string") {
      if (data.set) localStorage.setItem(K, data.set); else localStorage.removeItem(K);
    }
    ma = localStorage.getItem(K) || "";
  } catch (e) { ma = ""; }
  setStateValue("ma", ma);
}
"""
_ghi_nho = None


def ghi_nho(key: str, set_value: str | None = None) -> str | None:
    """Mã "ghi nhớ đăng nhập" lưu trong localStorage của trình duyệt (bền qua F5 / đóng mở
    trình duyệt, không phụ thuộc cookie). set_value: ghi mã mới ("" = xóa).
    Trả về mã đang lưu, hoặc None khi trình duyệt chưa báo về (lần chạy đầu)."""
    global _ghi_nho
    if _ghi_nho is None:
        from streamlit.components.v2 import component
        _ghi_nho = component("ts_ghi_nho", js=_GHI_NHO_JS)
    res = _ghi_nho(key=key, data={"set": set_value}, height=0,
                   on_ma_change=lambda: None)
    return getattr(res, "ma", None)


_GIAO_DIEN_JS = """
export default function(component) {
  const { data } = component;
  if (!data || !data.theme) return;
  // Streamlit lưu lựa chọn giao diện theo từng đường dẫn trang (stActiveTheme-<path>-v2)
  // -> ghi cho mọi trang của app rồi tải lại để áp dụng.
  const p = window.location.pathname;
  let base = p.replace(/\\/$/, "");
  for (const s of data.slugs) {
    if (s && base.endsWith("/" + s)) { base = base.slice(0, base.length - s.length - 1); break; }
  }
  const paths = new Set([p, base + "/", base || "/"]);
  for (const s of data.slugs) if (s) paths.add(base + "/" + s);
  try {
    for (const x of paths) localStorage.setItem("stActiveTheme-" + x + "-v2", JSON.stringify(data.theme));
  } catch (e) {}
  window.location.reload();
}
"""
_giao_dien = None


def doi_giao_dien(theme: str, slugs: list[str]) -> None:
    """Chuyển giao diện "Light" / "Dark" cho trình duyệt này (nhớ cả khi F5)."""
    global _giao_dien
    if _giao_dien is None:
        from streamlit.components.v2 import component
        _giao_dien = component("ts_giao_dien", js=_GIAO_DIEN_JS)
    _giao_dien(key="ts_giao_dien", data={"theme": theme, "slugs": slugs}, height=0)


_PHIM_TIM_JS = """
export default function(component) {
  // Ctrl/⌘ + K (mọi lúc) hoặc "/" (khi không đang gõ): nhảy vào ô tìm của trang đang mở
  if (window.__tpPhimTim) return;
  window.__tpPhimTim = true;
  document.addEventListener("keydown", (e) => {
    const t = e.target;
    const dangGo = t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.isContentEditable);
    const ctrlK = (e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && (e.key || "").toLowerCase() === "k";
    const gach = e.key === "/" && !dangGo && !e.ctrlKey && !e.metaKey && !e.altKey;
    if (!ctrlK && !gach) return;
    const o = [...document.querySelectorAll('[data-testid="stTextInputRootElement"] input')].find(
      (i) => i.offsetParent && !i.closest('[data-testid="stDialog"]') &&
        /^tìm/i.test(i.getAttribute("aria-label") || i.placeholder || ""));
    if (!o) return;
    e.preventDefault();
    o.focus();
    o.select();
  }, true);
}
"""
_phim_tim = None


def phim_tat_tim() -> None:
    """Gắn phím tắt Ctrl/⌘+K và "/" để nhảy vào ô tìm (một lần cho cả phiên trình duyệt)."""
    global _phim_tim
    try:
        if _phim_tim is None:
            from streamlit.components.v2 import component
            _phim_tim = component("ts_phim_tim", js=_PHIM_TIM_JS)
        _phim_tim(key="ts_phim_tim", data={}, height=0)
    except Exception:  # noqa: BLE001 — phím tắt là tiện ích, không được làm hỏng trang
        pass


_TOI_MAC_DINH_JS = """
export default function(component) {
  // Giao diện TỐI là mặc định: trình duyệt chưa từng chọn giao diện -> ghi "Dark" cho mọi trang
  // của app rồi tải lại MỘT lần. Ai đã bấm đổi sáng / tối thì giữ nguyên lựa chọn của họ.
  const { data } = component;
  const p = window.location.pathname;
  try {
    // Streamlit tự ghi "System" (theo máy) trước khi đoạn này chạy -> coi như CHƯA chọn
    const chua = (v) => v === null || v === JSON.stringify("System");
    if (!chua(localStorage.getItem("stActiveTheme-" + p + "-v2"))) return;
    if (sessionStorage.getItem("tp_toi_md")) return;   // chống tải lại lặp
    sessionStorage.setItem("tp_toi_md", "1");
    let base = p.replace(/\\/$/, "");
    for (const s of data.slugs) {
      if (s && base.endsWith("/" + s)) { base = base.slice(0, base.length - s.length - 1); break; }
    }
    const paths = new Set([p, base + "/", base || "/"]);
    for (const s of data.slugs) if (s) paths.add(base + "/" + s);
    for (const x of paths) {
      if (chua(localStorage.getItem("stActiveTheme-" + x + "-v2")))
        localStorage.setItem("stActiveTheme-" + x + "-v2", JSON.stringify("Dark"));
    }
  } catch (e) { return; }   // trình duyệt chặn bộ nhớ: theo cài đặt máy như cũ
  if (!data.dang_toi) window.location.reload();
}
"""
_toi_mac_dinh = None


def toi_mac_dinh(slugs: list[str]) -> None:
    """Đặt giao diện tối làm mặc định cho trình duyệt chưa từng chọn (chạy một lần mỗi phiên)."""
    global _toi_mac_dinh
    if st.session_state.get("_toi_md_xong"):
        return
    st.session_state["_toi_md_xong"] = True
    try:
        if _toi_mac_dinh is None:
            from streamlit.components.v2 import component
            _toi_mac_dinh = component("ts_toi_mac_dinh", js=_TOI_MAC_DINH_JS)
        _toi_mac_dinh(key="ts_toi_mac_dinh", height=0,
                      data={"slugs": slugs, "dang_toi": st.context.theme.type == "dark"})
    except Exception:  # noqa: BLE001 — chỉ là mặc định giao diện, không được làm hỏng trang
        pass


XOA_TS = ("Quản trị",)                  # được xóa liên hệ Data tuyển sinh
XOA_NH = ("Quản trị", "Giáo vụ")       # được xóa hồ sơ nhập học


def duoc_xoa(vai_tro: tuple) -> bool:
    """Quyền xóa vĩnh viễn theo vai trò (app chưa dùng tài khoản: không giới hạn). Kiểm tra cả
    lúc hiện nút và ngay trước khi xóa — không chỉ ẩn nút."""
    tk = st.session_state.get("tk")
    return not tk or tk.get("VaiTro") in vai_tro


def is_admin() -> bool:
    tk = st.session_state.get("tk")
    return bool(tk and tk.get("VaiTro") == "Quản trị")


def ghi_nhat_ky(hanh_dong: str, chi_tiet: str = ""):
    """Ghi một dòng nhật ký hoạt động (chạy nền, lỗi không ảnh hưởng thao tác chính). List
    NhatKy_HoatDong chưa tạo thì bỏ qua cho đến khi tải lại dữ liệu."""
    from .schema import NHAT_KY

    store = _data_store()
    if store.get("nhat_ky_tat"):
        return
    tk = st.session_state.get("tk") or {}
    try:
        from urllib.parse import urlparse
        trang = urlparse(st.context.url or "").path.strip("/").rsplit("/", 1)[-1] or "tong-quan"
    except Exception:
        trang = ""
    dong = {"ThoiGian": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "NguoiDung": current_user() or "(không đăng nhập)",
            "VaiTro": tk.get("VaiTro", ""), "HanhDong": str(hanh_dong)[:250],
            "Trang": trang[:100], "ChiTiet": an_bi_mat(chi_tiet)[:1000]}

    def ghi():
        try:
            _ghi_dem(NHAT_KY.name, _base_storage().create_item(NHAT_KY.name, dong))
        except Exception as e:  # list chưa có: tắt ghi nhật ký tới lần tải lại
            if "does not exist" in str(e) or "no such" in str(e).lower():
                store["nhat_ky_tat"] = True

    threading.Thread(target=ghi, daemon=True).start()


def mutate(fn, *args, success: str | None = None, **kwargs):
    """Chạy thao tác ghi, hiển thị lỗi thân thiện. Trả về kết quả hoặc None nếu lỗi."""
    try:
        with st.spinner("Đang lưu…"):
            res = fn(*args, **kwargs)
    except ValueError as e:  # lỗi kiểm tra dữ liệu
        st.error(str(e), icon=":material/error:")
        return None
    except Exception as e:  # lỗi kết nối SharePoint / Power Automate
        error_state(e, compact=True)
        return None
    invalidate()
    ghi_nhat_ky(success or getattr(fn, "__name__", "Ghi dữ liệu"),
                getattr(fn, "__name__", "") + (f" · {args[1]}" if len(args) > 1
                                               and isinstance(args[1], str) else ""))
    if success:
        st.toast(success, icon=":material/check_circle:")
    return res


# ---------------------------------------------------------------- danh sách thẻ + chi tiết
def dialog(title: str, **kw):
    """st.dialog có đánh dấu "đã mở hộp thoại trong lần chạy này" — Streamlit chỉ cho mở một
    hộp thoại mỗi lần chạy, trang dùng dialog_da_mo() để không mở thêm cửa sổ hồ sơ."""
    import functools

    def deco(fn):
        d = st.dialog(title, **kw)(fn)

        @functools.wraps(fn)
        def wrap(*a, **k):
            st.session_state["_dlg_mo"] = True
            return d(*a, **k)
        return wrap
    return deco


def dialog_da_mo() -> bool:
    return bool(st.session_state.get("_dlg_mo"))


def mo_sau(fn, *args):
    """Mở hộp thoại `fn` ở lần chạy sau (không mở hộp thoại lồng trong cửa sổ hồ sơ)."""
    st.session_state["_mo_sau"] = (fn, args)


def chay_mo_sau():
    if "_mo_sau" in st.session_state and not dialog_da_mo():
        fn, args = st.session_state.pop("_mo_sau")
        fn(*args)


def card_list(view: pd.DataFrame, key: str, render_card, selected: str | None,
              filter_state=None, page_size: int = 21, height: int = 760, cols: int = 1):
    """Danh sách thẻ có phân trang (về trang 1 khi bộ lọc đổi)."""
    S = st.session_state
    pages = max(1, -(-len(view) // page_size))
    fkey = hash(repr(filter_state))
    if S.get(f"_{key}_fkey") != fkey:
        S[f"_{key}_fkey"], S[f"{key}_page"] = fkey, 1
    page = min(S.get(f"{key}_page", 1), pages)
    with st.container(height=height, border=True, key=f"cards_{key}"):
        if view.empty:
            empty_state("search_off", "Không có học sinh phù hợp", "Thử từ khóa hoặc bộ lọc khác.")
        trang = view.iloc[(page - 1) * page_size: page * page_size]
        if cols <= 1:
            for _, r in trang.iterrows():
                render_card(r.to_dict(), r["id"] == selected)
        else:  # lưới nhiều cột (điện thoại tự xếp 1 cột)
            dong = [r.to_dict() for _, r in trang.iterrows()]
            for i in range(0, len(dong), cols):
                for c, r in zip(st.columns(cols, gap="small"), dong[i:i + cols]):
                    with c:
                        render_card(r, r["id"] == selected)
    nav = st.container(horizontal=True, vertical_alignment="center")
    nav.button("", icon=":material/chevron_left:", key=f"{key}_prev", disabled=page <= 1,
               on_click=lambda: S.update({f"{key}_page": page - 1}))
    nav.caption(f"Trang **{page}/{pages}** · {len(view)} học sinh")
    nav.button("", icon=":material/chevron_right:", key=f"{key}_next", disabled=page >= pages,
               on_click=lambda: S.update({f"{key}_page": page + 1}))


def card_head(name: str, rid: str, on_open):
    """Dòng đầu thẻ: tên (bấm để mở hồ sơ) + nút ⋯ gom các thao tác. Trả về popover để đặt nút."""
    with st.container(horizontal=True, vertical_alignment="center", gap="small", wrap=False,
                      horizontal_alignment="distribute", key=f"ch_{rid}"):
        st.button(name, key=f"name_{rid}", on_click=on_open, args=(rid,))
        return st.popover("", icon=":material/more_horiz:", type="tertiary", help="Thao tác")


def chip_loc(nhan: str, key: str, on_clear, so: int | None = None):
    """Dòng "Đang lọc: … · Bỏ lọc" khi trang mở từ một việc tồn đọng (Tổng quan) — người dùng luôn
    biết vì sao danh sách ngắn lại và bỏ lọc được bằng một lần bấm."""
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"chip_{key}"):
        st.markdown(f":material/filter_alt: Đang lọc: **{nhan}**"
                    + (f" · {so} học sinh" if so is not None else ""))
        st.button("Bỏ lọc", icon=":material/close:", type="tertiary", key=f"chip_x_{key}",
                  on_click=on_clear)


def pill(text: str, color: str) -> str:
    """Nhãn trạng thái nhỏ có màu (dùng trong thẻ HTML)."""
    # --c: sắc gốc; CSS tự pha đậm (tông sáng) / sáng (tông tối) để chữ luôn đạt tương phản ≥ 4.5:1
    return (f'<span class="tp-pill" style="--c:{color}">'
            f'{escape(text)}</span>')


def card_box(rid: str, selected: bool):
    return st.container(border=True, key=f"card_sel_{rid}" if selected else f"card_{rid}")


def detail_head(title: str, key: str):
    """Thanh tiêu đề màu cam của khung chi tiết; trả về cột bên phải để đặt nút."""
    with st.container(key=f"head_{key}"):
        h1, h2 = st.columns([4, 1.2], vertical_alignment="center")
        h1.markdown(f"### {escape(title)}")
    return h2


# ---------------------------------------------------------------- khung trang
def inject_css():
    st.html(_css())
    if st.context.theme.type == "dark":
        st.html(_css_toi())
    st.session_state["_tp_card_n"] = 0  # đánh số thẻ (khóa CSS) lại từ đầu mỗi lần chạy
    st.session_state["_chi_doc"] = False  # chế độ chỉ xem luôn tắt khi bắt đầu một lần chạy
    st.session_state["_dlg_mo"] = False  # chưa mở hộp thoại nào trong lần chạy này


def ban_quyen() -> str:
    """Dòng thông tin bản quyền (chân thanh bên và màn hình đăng nhập)."""
    from . import __version__

    return ('<div class="tp-ban-quyen"><p>© 2025 Trường TH, THCS &amp; THPT Tân Phú</p>'
            '<p>Thiết kế và phát triển bởi Chuyên viên Quản lý hệ thống LTA</p>'
            f'<p>Phiên bản {escape(__version__)} · Bảo lưu mọi quyền</p></div>')


def chan_trang():
    """Thanh bản quyền cố định ở chân trang (một dòng; điện thoại tự xuống dòng)."""
    from . import __version__

    phim_tat_tim()
    st.html('<footer class="tp-chan" role="contentinfo"><span>© 2025 Trường TH, THCS &amp; THPT '
            'Tân Phú</span><i aria-hidden="true">·</i><span>Thiết kế và phát triển bởi Chuyên '
            f'viên Quản lý hệ thống <b>LTA</b></span><i aria-hidden="true">·</i><span>Phiên bản '
            f'{escape(__version__)} · Bảo lưu mọi quyền</span></footer>')


def chan_thanh_ben():
    """Chân thanh bên: người đang dùng (chữ cái đầu, họ tên, vai trò); bản quyền ở chan_trang()."""
    tk = st.session_state.get("tk") or {}
    ten = current_user() or "Chưa đăng nhập"
    vai = tk.get("VaiTro") or ("Microsoft 365" if ten != "Chưa đăng nhập" else "")
    chu = "".join(w[0] for w in ten.split()[-2:]).upper() or "?"
    with st.sidebar:
        st.html(f'<div class="tp-side-user"><span class="av" aria-hidden="true">{escape(chu)}'
                f'</span><span class="ten"><b>{escape(ten)}</b><em>{escape(vai)}</em></span></div>')
    chan_trang()


def page_header(title: str, subtitle: str | None = None, eyebrow: str | None = None):
    """Tiêu đề trang thống nhất: nhóm chức năng (breadcrumb) · tiêu đề · mô tả ngắn; trả về
    vùng bên phải để đặt nút hành động chính."""
    khung = st.container(key="tp_page_head")
    left, right = khung.columns([3, 2], vertical_alignment="bottom", gap="medium")
    html = ""
    if eyebrow:
        html += (f'<p class="tp-eyebrow"><span>{escape(eyebrow)}</span>'
                 f'<span aria-hidden="true"> › </span>{escape(title)}</p>')
    html += f'<h1 class="tp-title">{escape(title)}</h1>'
    if subtitle:
        html += f'<p class="tp-sub">{escape(subtitle)}</p>'
    left.html(html)
    actions = right.container(horizontal=True, horizontal_alignment="right", gap="small")
    return actions


@contextmanager
def section(title: str | None = None, caption: str | None = None, border: bool = True):
    n = st.session_state.get("_tp_card_n", 0) + 1
    st.session_state["_tp_card_n"] = n
    with st.container(border=False,
                      key=f"tp_card_{n}" if border else None):
        if title:
            st.markdown(f"#### {title}")
        if caption:
            st.caption(caption)
        yield


def empty_state(icon: str, title: str, body: str = ""):
    st.html(f'<div class="tp-empty" role="status"><span class="ico" '
            f'aria-hidden="true">{icon}</span><h4>{escape(title)}</h4>'
            f'<p>{escape(body)}</p></div>')


def _is_connection_error(err: Exception) -> bool:
    import requests

    msg = str(err)
    return isinstance(err, (requests.RequestException, ConnectionError, TimeoutError)) or any(
        k in msg for k in ("Graph ", "Power Automate", "token", "Thiếu cấu hình"))


def _sp_message(msg: str) -> str:
    """Lấy câu báo lỗi gốc của SharePoint trong phản hồi của flow."""
    import re

    m = re.search(r'\\*"value\\*"\s*:\s*\\*"(.+?)\\*"', msg)
    return m.group(1).replace("\\'", "'") if m else ""


def an_bi_mat(text: str) -> str:
    """Che khóa / chữ ký / token trong thông báo lỗi (URL flow Power Automate có `sig=`)."""
    import re

    text = re.sub(r"(?i)([?&](?:sig|sv|sp|code|key|token|access_token|client_secret|api-key)=)"
                  r"[^&\s'\"]+", r"\1***", str(text))
    text = re.sub(r'(?i)("(?:key|token|password|secret|client_secret)"\s*:\s*")[^"]*"',
                  r'\1***"', text)
    text = re.sub(r"(?i)(bearer\s+)[A-Za-z0-9._\-]+", r"\1***", text)
    return re.sub(r"(?i)(/workflows/)[0-9a-f]{20,}", r"\1***", text)


def _xem_chi_tiet_loi() -> bool:
    """Chi tiết kỹ thuật của lỗi: chỉ Quản trị (hoặc khi app chưa có tài khoản — cài đặt ban đầu)."""
    if is_admin():
        return True
    if st.session_state.get("tk"):
        return False
    try:
        return not st.user.is_logged_in
    except Exception:
        return True


def error_state(err: Exception, compact: bool = False):
    msg = an_bi_mat(str(err))
    if not _is_connection_error(err):
        friendly = "Đã xảy ra lỗi không mong muốn. Thử tải lại trang; nếu vẫn lỗi, báo người " \
                   "quản trị."
    elif "Thiếu cấu hình" in msg:
        friendly = msg
    elif "quá thời gian chờ" in msg or "timed out" in msg.lower():
        friendly = ("Power Automate phản hồi quá chậm (quá 2 phút). Thường do flow đang bị giới "
                    "hạn tốc độ sau nhiều thao tác liên tiếp — chờ 1–2 phút rồi bấm **Thử lại**. "
                    "Xem Lịch sử chạy của flow để biết bước nào chậm.")
    elif "does not exist at site" in msg or ("404" in msg and "List '" in msg):
        friendly = ("Chưa có list trên SharePoint (flow đã kết nối được). Vào **Hệ thống → Cài đặt "
                    "& đồng bộ** và bấm **Tạo list / thêm cột**.")
    elif "404" in msg:
        friendly = "Không tìm thấy list hoặc bản ghi trên SharePoint. Có thể đã bị xóa hoặc đổi tên."
    elif "401" in msg or "403" in msg:
        friendly = "Không có quyền truy cập SharePoint. Kiểm tra key / quyền của tài khoản chạy flow."
    else:
        friendly = "Không kết nối được tới SharePoint. Kiểm tra mạng hoặc cấu hình flow rồi thử lại."
    sp = _sp_message(msg)
    if sp and "Cài đặt" not in friendly:
        friendly += f"\n\nSharePoint báo: *{sp}*"
    icon = ":material/cloud_off:" if _is_connection_error(err) else ":material/error:"
    if not compact:
        st.markdown("### Không tải được trang")
    st.error(friendly, icon=icon)
    if _xem_chi_tiet_loi():
        with st.expander("Chi tiết kỹ thuật"):
            st.code(msg if compact else an_bi_mat(traceback.format_exc()), language=None)
    else:
        st.caption("Nếu lỗi lặp lại, báo người quản trị (thời điểm và thao tác vừa làm).")
    if "Cài đặt" in friendly:
        page_link("views/cai_dat.py", label="Mở Cài đặt & đồng bộ", icon=":material/settings:")
    if not compact:
        st.button("Thử lại", icon=":material/refresh:", on_click=refresh, type="primary")


def status_badge(status: str, container=st):
    s = STATUS.get(status)
    if s:
        container.badge(status, color=s["color"], icon=s["icon"])
    elif status:
        container.badge(status, color="gray")


def stepper(current: str):
    withdrawn = current == "Rút hồ sơ"
    idx = STEPS.index(current) if current in STEPS else -1
    items = []
    for i, step in enumerate(STEPS):
        cls = "done" if i < idx else "cur" if i == idx else "todo"
        mark = "✓" if cls == "done" else str(i + 1)
        aria = ' aria-current="step"' if cls == "cur" else ""
        items.append(f'<li class="{cls}"{aria}><span class="n">{mark}</span>{step}</li>')
    st.html(f'<ol class="tp-steps{" off" if withdrawn else ""}" aria-label="Quy trình tuyển sinh">'
            + "".join(items) + "</ol>")


def next_step(current: str) -> str | None:
    if current in STEPS and current != STEPS[-1]:
        return STEPS[STEPS.index(current) + 1]
    return None


def kv(rows: list[tuple[str, str]]):
    body = "".join(f"<dt>{escape(k)}</dt><dd>{escape(str(v) if v not in (None, '') else '—')}</dd>"
                   for k, v in rows)
    st.html(f'<dl class="tp-kv">{body}</dl>')


def kpi_row(n: int, key: str = "kpis"):
    """Hàng thẻ chỉ số; trên mobile hiển thị 2 thẻ mỗi hàng."""
    return st.container(key=key).columns(n)


def kpi(container, label: str, value, note: str | None = None, help: str | None = None):
    """Thẻ chỉ số thống nhất: cùng chiều cao, ghi chú trung tính (không mũi tên)."""
    container.metric(label, value, note or None, delta_color="off", delta_arrow="off",
                     border=True, height="stretch", help=help)


# ---------------------------------------------------------------- định dạng
def money(v) -> str:
    try:
        if v is None or pd.isna(v):
            return "—"
        return f"{float(v):,.0f} đ".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


def fmt_date(v) -> str:
    d = _to_date(v)
    return d.strftime("%d/%m/%Y") if d else "—"


def ago(ts) -> str:
    if not ts:
        return ""
    return ts.strftime("%H:%M")


# ---------------------------------------------------------------- bảng
def tag_col(values: pd.Series) -> pd.Series:
    """Chuyển giá trị thành list 1 phần tử để hiển thị dạng pill màu trong bảng."""
    return values.map(lambda v: [v] if v else [])


def status_column(label: str = "Bước"):
    return st.column_config.MultiselectColumn(
        label, options=list(TRANG_THAI), color=[STATUS[s]["color"] for s in TRANG_THAI],
        width="small")


def table_height(n: int, max_h: int = 560) -> int:
    return min(max_h, 38 + 35 * max(n, 1) + 2)


DATE_COL = {"format": "DD/MM/YYYY"}


# ---------------------------------------------------------------- form
def _to_date(v) -> date | None:
    if v is None or v is pd.NaT or v == "" or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, date):
        return v
    try:
        return pd.to_datetime(v).date()
    except (ValueError, TypeError):
        return None


@contextmanager
def chi_doc(bat: bool = True):
    """Trong khối này mọi ô nhập vẽ bằng field_input / record_form đều bị khóa (chỉ xem)."""
    cu = st.session_state.get("_chi_doc", False)
    st.session_state["_chi_doc"] = bat
    try:
        yield
    finally:
        st.session_state["_chi_doc"] = cu


def field_input(f: Field, record: dict, prefix: str, container=st, label: str | None = None):
    """Vẽ ô nhập cho trường `f`; giá trị lấy từ `record`. Trả về giá trị mới."""
    ro = bool(st.session_state.get("_chi_doc"))
    if ro:  # chế độ xem: khóa ô, key riêng để không đụng trạng thái khi sửa
        prefix = f"{prefix}_xem"
    key = f"{prefix}_{f.key}"
    label = (label or f.label) + (" *" if f.required else "")
    v = record.get(f.key)
    if f.type == DATE:
        return container.date_input(label, value=_to_date(v), key=key, format="DD/MM/YYYY",
                                    min_value=date(1940, 1, 1), max_value=date(2100, 12, 31),
                                    disabled=ro)
    if f.type == NUMBER:
        empty = v is None or v == "" or (isinstance(v, float) and pd.isna(v))
        is_money = f.key.startswith("SoTien")
        return container.number_input(
            label, value=None if empty else float(v), key=key, min_value=0.0,
            max_value=None if is_money or (not empty and float(v) > 10) else 10.0, step=100000.0 if is_money else 0.25,
            format="%.0f" if is_money else "%.2f", placeholder="—", disabled=ro)
    if f.type == BOOL:
        return container.checkbox(label, value=bool(v), key=key, disabled=ro)
    if f.type == NOTE:
        return container.text_area(label, value=str(v or ""), key=key, height=96, disabled=ro)
    if f.type == CHOICE:
        return _choice_input(f, record, prefix, container, label, key, v)
    loai = loai_o_nhap(f.key)
    val = container.text_input(label, value=str(v or ""), key=key, disabled=ro,
                               placeholder=GOI_Y_NHAP.get(loai, ""))
    canh_bao = "" if ro else kiem_tra_o(loai, val)
    if canh_bao:  # báo ngay tại ô (chỉ nhắc — không chặn lưu, quy tắc lưu giữ nguyên)
        container.caption(f":orange[:material/warning: {canh_bao}]")
    return val


GOI_Y_NHAP = {"sdt": "vd 0901 234 567", "email": "ten@email.com", "can_cuoc": "12 chữ số"}


def loai_o_nhap(key: str) -> str:
    """Loại ô nhập theo tên trường: số điện thoại / email / căn cước (gợi ý + kiểm tra tại ô)."""
    k = key.lower()
    if "dienthoai" in k or k.endswith("sdt") or k == "sdt":
        return "sdt"
    if "email" in k:
        return "email"
    if k.startswith("cancuoc"):
        return "can_cuoc"
    return ""


def kiem_tra_o(loai: str, val: str) -> str:
    """Thông báo định dạng chưa đúng ("" = đúng hoặc trống)."""
    import re

    v = str(val or "").strip()
    if not v or not loai:
        return ""
    if loai == "sdt" and not re.fullmatch(r"0\d{9,10}", services.normalize_phone(v)):
        return "SĐT chưa đúng: 10–11 số, bắt đầu bằng 0"
    if loai == "email" and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
        return "Email chưa đúng định dạng"
    if loai == "can_cuoc" and not re.fullmatch(r"\d{9}|\d{12}", re.sub(r"\s", "", v)):
        return "Căn cước: 12 chữ số (CMND cũ: 9 số)"
    return ""


@st.cache_data(show_spinner=False)
def _learned_schools(version: int) -> dict:
    """Tên trường đã nhập trong dữ liệu, theo (tỉnh, xã) và theo tỉnh — dùng làm gợi ý."""
    from .schema import NHAP_HOC, TUYEN_SINH

    idx: dict[tuple[str, str], dict[str, int]] = {}
    for ld in (TUYEN_SINH, NHAP_HOC):
        for r in _fetch(storage(), ld.name, version)["items"]:
            ten = str(r.get("TruongCu") or "").strip()
            if not ten:
                continue
            t = danh_muc.fold(danh_muc.normalize_tinh(str(r.get("TruongCu_Tinh") or "")))
            x = danh_muc.fold(r.get("TruongCu_PhuongXa") or "")
            for k in ((t, x), (t, "")):
                idx.setdefault(k, {})
                idx[k][ten] = idx[k].get(ten, 0) + 1
    # sắp theo số lần xuất hiện
    return {k: [n for n, _ in sorted(v.items(), key=lambda kv: (-kv[1], kv[0]))]
            for k, v in idx.items()}


def school_suggestions(tinh: str, xa: str, khoi: str = "") -> list[str]:
    """Danh mục trường (truong_hoc.csv) trước, rồi các trường đã từng nhập ở phường/xã đó.

    Nếu biết khối đăng ký, trường đúng cấp học (vd THCS với khối 10) và liên cấp lên đầu.
    """
    out = danh_muc.truong_hoc(tinh, xa)
    want = danh_muc.cap_truoc_khoi(khoi)
    if want:
        rank = {c: 0 for c in want} | {"Liên cấp": 1}
        out.sort(key=lambda n: rank.get(danh_muc.cap_hoc(n, tinh, xa), 2))
    try:
        learned = _learned_schools(data_version()).get(
            (danh_muc.fold(danh_muc.normalize_tinh(tinh)), danh_muc.fold(xa)), [])
    except Exception:  # không đọc được dữ liệu -> chỉ dùng danh mục
        learned = []
    seen = {danh_muc.fold(x) for x in out}
    out += [x for x in learned if danh_muc.fold(x) not in seen]
    return out


def _choice_input(f: Field, record: dict, prefix: str, container, label: str, key: str, v):
    """Ô chọn; hỗ trợ chuỗi phụ thuộc Tỉnh → Phường/Xã → Trường.

    Giá trị của ô cha lấy từ lần vẽ hiện tại (lưu trong `_fv`), nên khi đổi Tỉnh thì
    danh sách Phường/Xã và gợi ý trường thay đổi ngay; ô con có key gồm giá trị ô cha để
    tự xóa lựa chọn cũ không còn hợp lệ.
    """
    cur = st.session_state.setdefault("_fv", {}).setdefault(prefix, {})
    parent_keys = danh_muc.parents(f)
    ctx = dict(record)
    changed = False
    for pk in parent_keys:
        ctx[pk] = cur.get(pk, record.get(pk)) or ""
        if danh_muc.fold(danh_muc.normalize_tinh(ctx[pk])) != danh_muc.fold(
                danh_muc.normalize_tinh(record.get(pk) or "")):
            changed = True
    if isinstance(f.options, str) and f.options == "@tinh":
        v = danh_muc.normalize_tinh(v)
    is_school = isinstance(f.options, str) and f.options.startswith("@truong:")
    if is_school:
        khoi = cur.get("Khoi", record.get("Khoi")) or record.get("LopHoc", "")
        opts = school_suggestions(ctx[parent_keys[0]], ctx[parent_keys[1]], khoi)
    else:
        opts = danh_muc.options_for(f, ctx)
    if changed:  # ô cha vừa đổi: bỏ giá trị cũ
        v = None
    elif v and v not in opts:
        opts = [v] + opts  # giữ giá trị cũ (vd tên theo địa giới trước sáp nhập)
    if parent_keys:
        key = f"{key}__{abs(hash(tuple(ctx[pk] for pk in parent_keys))) % 10**8}"
    if f.free:
        ph = ("Chọn trong gợi ý hoặc gõ tên trường…" if opts else "Gõ tên trường…") \
            if is_school else "Chọn hoặc gõ giá trị khác…"
        tinh_ctx = ctx.get(parent_keys[0], "") if is_school else ""
        xa_ctx = ctx.get(parent_keys[1], "") if is_school else ""

        def _fmt(name):
            cap = danh_muc.cap_hoc(name, tinh_ctx, xa_ctx) if is_school else ""
            return f"{name}  ·  {cap}" if cap else name

        val = container.selectbox(label, opts, index=opts.index(v) if v in opts else None,
                                  key=key, placeholder=ph, accept_new_options=True,
                                  format_func=_fmt, disabled=bool(st.session_state.get("_chi_doc")),
                                  help="Gợi ý theo Phường/Xã đã chọn. Có thể gõ tên trường "
                                       "chưa có trong danh sách." if is_school else None)
    else:
        waiting = parent_keys and not opts
        ph = "Chọn Tỉnh/Thành phố trước" if waiting else "Chọn…"
        val = container.selectbox(label, opts, index=opts.index(v) if v in opts else None,
                                  key=key, placeholder=ph,
                                  disabled=bool(waiting) or bool(st.session_state.get("_chi_doc")))
    cur[f.key] = val or ""
    return val


def record_form(fields: list[Field], record: dict, prefix: str, ncols: int = 3,
                labels: dict[str, str] | None = None) -> dict:
    """Lưới ô nhập; ô ghi chú nhiều dòng chiếm trọn chiều ngang."""
    labels = labels or {}
    out = {}
    cols = st.columns(ncols)
    i = 0
    for f in fields:
        if f.type == NOTE:
            out[f.key] = field_input(f, record, prefix, label=labels.get(f.key))
            cols, i = st.columns(ncols), 0
            continue
        out[f.key] = field_input(f, record, prefix, cols[i % ncols], labels.get(f.key))
        i += 1
    return out


def required_hint():
    st.caption("Các trường có dấu * là bắt buộc.")


# ---------------------------------------------------------------- xuất file
def excel_bytes(frames: dict[str, pd.DataFrame]) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as xw:
        for sheet, data in frames.items():
            data.to_excel(xw, index=False, sheet_name=sheet[:31])
            chan_cong_thuc_ws(xw.sheets[sheet[:31]])  # chữ "=..." không thành công thức
    return buf.getvalue()


def download_excel(label: str, frames: dict[str, pd.DataFrame] | pd.DataFrame, file_name: str,
                   container=st, primary: bool = False, key: str | None = None):
    """Nút tải Excel; file chỉ được tạo khi người dùng bấm."""
    if isinstance(frames, pd.DataFrame):
        frames = {"Data": frames}
    container.download_button(label, lambda: excel_bytes(frames), file_name=file_name,
                              mime=XLSX, icon=":material/download:", key=key,
                              type="primary" if primary else "secondary", on_click="ignore")


def bang_chon(df: pd.DataFrame, key: str, column_config: dict | None = None,
              height: int | None = None) -> list:
    """Bảng dữ liệu chọn nhiều dòng (sắp xếp bằng cách bấm tiêu đề cột; tiêu đề dính khi cuộn).
    `df` có cột "id" (ẩn). Trả về danh sách id các dòng đang chọn."""
    ev = st.dataframe(
        df, hide_index=True, width="stretch", on_select="rerun", selection_mode="multi-row",
        key=table_key(key, df["id"]), row_height=34,
        height=height or min(38 + 34 * max(len(df), 1), 640),
        column_config={"id": None, **(column_config or {})})
    return [df.iloc[i]["id"] for i in ev.selection.rows if i < len(df)]


def table_key(prefix: str, ids) -> str:
    """Key cho bảng có chọn dòng: đổi khi tập dòng hiển thị đổi (lọc, tìm kiếm, dữ liệu mới)
    để lựa chọn cũ — lưu theo vị trí dòng — không trỏ nhầm sang học sinh khác."""
    h = hashlib.md5(",".join(map(str, ids)).encode()).hexdigest()[:10]
    return f"{prefix}_{h}"


# ---------------------------------------------------------------- liên kết theo quyền
def co_trang(path: str) -> bool:
    """Tài khoản hiện tại có được vào trang (file views/...) không."""
    ds = st.session_state.get("_trang_duoc_vao")
    return ds is None or path in ds


def page_link(path: str, **kw) -> None:
    """st.page_link nhưng bỏ qua khi trang đích không nằm trong quyền của tài khoản."""
    if co_trang(path):
        st.page_link(path, **kw)


def switch_page(path: str, **kw) -> None:
    if co_trang(path):
        st.switch_page(path, **kw)
    else:
        st.toast("Tài khoản của bạn không được vào trang này.", icon=":material/lock:")
