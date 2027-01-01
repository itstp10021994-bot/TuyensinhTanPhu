"""Thành phần JavaScript nhỏ chạy trong trang (tách từ ui.py, 2.30.0): nhớ đăng nhập trên máy,
đổi giao diện sáng / tối, giao diện tối mặc định, phím tắt Ctrl/⌘+K · "/" vào ô tìm.

Chỉ thao tác giao diện / bộ nhớ trình duyệt, không đọc hay gửi dữ liệu. ui.py xuất lại các hàm.
"""
from __future__ import annotations

import streamlit as st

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
