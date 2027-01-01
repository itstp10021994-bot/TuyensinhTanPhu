"""Biểu đồ dùng chung (Tổng quan, Báo cáo, Nội trú): một bảng màu, một kiểu trục, một kiểu nhãn.

Quy tắc:
- Màu phân loại theo thứ tự cố định (đã kiểm tra mù màu, có bản cho nền tối), không lặp vòng.
- Bước tuyển sinh dùng màu trạng thái riêng (Tư vấn / Nộp hồ sơ / Nhập học / Rút hồ sơ).
- Cột / thanh mảnh, đầu bo 4px, khe 2px màu nền giữa các khối; đường 2px, điểm tròn có viền nền.
- Trục và lưới chìm; chữ dùng màu chữ (không dùng màu của dữ liệu); một trục giá trị.
- Có chú giải khi ≥ 2 nhóm; nhãn giá trị chỉ ở đầu thanh (không ghi số lên mọi điểm).
- Rê chuột: thanh hiện tooltip; đường có vạch dọc + tooltip theo kỳ.
"""
from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

# Bảng màu phân loại theo giao diện (2.30.0): tông sáng "xanh da trời", tông tối "Neon glass"
# (xanh ngọc -> tím). Cùng 8 sắc, thứ tự cố định, phân biệt được cả khi mù màu đỏ-lục (xen kẽ
# lạnh / ấm, khác độ sáng).
CAT_SANG = ["#0284C7", "#7C3AED", "#0D9488", "#D97706", "#DB2777", "#16A34A", "#4F46E5",
            "#DC2626"]
CAT_TOI = ["#22D3EE", "#A78BFA", "#34D399", "#FBBF24", "#F472B6", "#4ADE80", "#818CF8",
           "#F87171"]
# Thang tuần tự cho bản đồ nhiệt: sáng = xanh trời nhạt -> đậm; tối = xanh ngọc -> tím
TUAN_TU = ["#E0F2FE", "#BAE6FD", "#7DD3FC", "#38BDF8", "#0EA5E9", "#0284C7", "#075985"]
TUAN_TU_TOI = ["#0E2A33", "#124457", "#155E75", "#0891B2", "#22D3EE", "#818CF8", "#A78BFA"]
# Trạng thái tuyển sinh (khớp ui.STATUS; tông tối pha sáng hơn cho nổi trên nền đen xanh)
TRANG_THAI_MAU = {"Tư vấn": "#0284C7", "Nộp hồ sơ": "#D97706", "Nhập học": "#16A34A",
                  "Rút hồ sơ": "#7A8699"}  # = ui.STATUS (màu ngữ nghĩa)
TRANG_THAI_TOI = {"Tư vấn": "#22D3EE", "Nộp hồ sơ": "#FBBF24", "Nhập học": "#4ADE80",
                  "Rút hồ sơ": "#94A3B8"}
# Mức đánh giá nội trú
MUC_MAU = {"Tốt": "#16A34A", "Khá": "#0284C7", "Trung bình": "#D97706", "Chưa tốt": "#DC2626"}
MUC_TOI = {"Tốt": "#4ADE80", "Khá": "#22D3EE", "Trung bình": "#FBBF24", "Chưa tốt": "#F87171"}

MUC_TIEN = ("tiền", "thanh toán", "còn lại", "đã thu", "(đ)")


def toi() -> bool:
    try:
        return st.context.theme.type == "dark"
    except (AttributeError, RuntimeError):  # chạy ngoài Streamlit (kiểm thử, xuất file)
        return False


def cat() -> list[str]:
    return CAT_TOI if toi() else CAT_SANG


def tuan_tu() -> list[str]:
    return TUAN_TU_TOI if toi() else TUAN_TU


def mau_ten() -> dict:
    """Màu cố định theo tên nhóm (bước tuyển sinh, mức đánh giá) cho giao diện đang dùng."""
    return {**TRANG_THAI_TOI, **MUC_TOI} if toi() else {**TRANG_THAI_MAU, **MUC_MAU}


def _muc() -> dict:
    """Màu mực / nền của biểu đồ theo giao diện sáng / tối."""
    if toi():
        return {"nen": "#111820", "chu": "#F1F5F9", "phu": "#A8B4C4", "mo": "#8795A8",
                "luoi": "#1F2A36", "truc": "#2C3A48"}
    return {"nen": "#FFFFFF", "chu": "#0B1B2B", "phu": "#3E5568", "mo": "#536B80",
            "luoi": "#E4EFF7", "truc": "#D3E4F0"}


def cau_hinh(c, height: int, gon: bool = False):
    """Kiểu chung: chữ hệ thống, trục chìm, lưới mảnh, chú giải trên cùng dạng chấm tròn."""
    m = _muc()
    fs = 11 if gon else 12
    return (c.properties(height=height, background="transparent", padding={"top": 4, "left": 2,
                                                                           "right": 6, "bottom": 2})
            .configure(font="Inter, system-ui, -apple-system, 'Segoe UI', sans-serif")
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor=m["mo"], labelFontSize=fs, titleColor=m["phu"],
                            gridColor=m["luoi"], gridWidth=1, domainColor=m["truc"],
                            tickColor=m["truc"], tickSize=4, labelPadding=6, titleFontWeight=500)
            .configure_axisBand(grid=False, ticks=False)
            .configure_legend(orient="top", direction="horizontal", title=None,
                              labelColor=m["phu"], labelFontSize=fs, symbolType="circle",
                              symbolSize=50 if gon else 80, columnPadding=8 if gon else 14,
                              labelLimit=80 if gon else 200, columns=4 if gon else 0,
                              rowPadding=2, padding=0, offset=6)
            .configure_title(color=m["chu"], fontSize=13, anchor="start"))


def _tien(v: float) -> str:
    return f"{v / 1e6:,.1f} tr".replace(",", "#").replace(".", ",").replace("#", ".")


def _so(v) -> str:
    try:
        return f"{float(v):,.0f}".replace(",", ".")
    except (TypeError, ValueError):
        return str(v)


def _mau_nhom(doms: list, ten_mau: dict | None) -> list[str]:
    """Màu theo nhóm: trạng thái / mức có màu riêng; còn lại theo thứ tự cố định."""
    if ten_mau and all(d in ten_mau for d in doms):
        return [ten_mau[d] for d in doms]
    return cat()[:len(doms)] if len(doms) <= 8 else None


def _thu_tu(cot: pd.Series) -> list:
    """Thứ tự trục danh mục: giữ thứ tự của bảng, trừ khi toàn số (khối 6, 8, 10, 11 — không
    xếp kiểu chữ 10, 11, 6, 8)."""
    ds = list(dict.fromkeys(cot))
    so = pd.to_numeric(pd.Series(ds, dtype="object").astype(str), errors="coerce")
    if so.notna().all():
        return [d for _, d in sorted(zip(so, ds))]
    return ds


def ve(spec: dict, height: int | None = None, gon: bool = False, key: str | None = None):
    """Vẽ một biểu đồ theo `spec` của reports.Result.chart:
    {kind: bar | hbar | stack | stack_cat | group | line | line_cat | area | heat,
     data, x, y, color?, money?, horizontal?, fmt?, pct?}"""
    if khong_co_so_lieu(spec):  # trống / toàn số 0: báo rõ thay vì khung trống hay đường phẳng
        st.html(f'<div class="bc-trong" style="height:{int(height or 220)}px">'
                '<span class="ms" aria-hidden="true">query_stats</span>&nbsp;Chưa có số liệu '
                'trong khoảng này</div>')
        return
    c = bieu_do(spec, height, gon)
    if c is not None:
        st.altair_chart(c, width="stretch", key=key)


def khong_co_so_lieu(spec: dict) -> bool:
    """Biểu đồ không có gì để xem: không có dòng, hoặc mọi giá trị đều 0 / trống."""
    data = spec.get("data")
    if data is None or len(data) == 0:
        return True
    y = spec.get("y")
    if y in getattr(data, "columns", []):
        so = pd.to_numeric(data[y], errors="coerce").fillna(0)
        return bool((so == 0).all())
    return False


def bieu_do(spec: dict, height: int | None = None, gon: bool = False):
    data: pd.DataFrame = spec["data"].copy()
    kind, x, y = spec["kind"], spec["x"], spec["y"]
    color = spec.get("color")
    m = _muc()
    money = spec.get("money") or any(w in str(y).lower() for w in MUC_TIEN)
    pct = spec.get("pct") or "(%)" in str(y)
    vfmt = ",.1f" if pct else ",.0f"
    ten_mau = mau_ten()

    # ---------------------------------------------------------------- đường theo thời gian
    if kind in ("line", "area", "line_cat"):
        thoi_gian = kind != "line_cat"
        fmt = spec.get("fmt") or "%d/%m"
        doms = list(dict.fromkeys(data[color])) if color else []
        xenc = (alt.X(f"{x}:T", title=None, axis=alt.Axis(format=fmt, labelAngle=0,
                                                          tickCount=8, grid=False))
                if thoi_gian else
                alt.X(f"{x}:N", title=None, sort=list(dict.fromkeys(data[x])),
                      axis=alt.Axis(labelAngle=0 if data[x].nunique() <= 14 else -40,
                                    grid=False)))
        yenc = alt.Y(f"{y}:Q", title=None, axis=alt.Axis(format="d" if not pct else ".0f",
                                                         tickCount=5, domain=False, ticks=False))
        cenc = (alt.Color(f"{color}:N", sort=doms,
                          scale=alt.Scale(domain=doms, range=_mau_nhom(doms, ten_mau)))
                if color else alt.value(cat()[0]))
        base = alt.Chart(data).encode(x=xenc, y=yenc, color=cenc)
        lop = []
        cong = "monotone" if data[x].nunique() >= 10 else "linear"  # ít điểm: nối thẳng
        if kind == "area" or (not color or len(doms) == 1):  # một chuỗi: nền nhạt 10%
            lop.append(base.mark_area(opacity=.10, interpolate=cong))
        lop.append(base.mark_line(strokeWidth=2, interpolate=cong, strokeCap="round",
                                  strokeJoin="round"))
        # rê chuột: vạch dọc + điểm + tooltip theo kỳ
        chon = alt.selection_point(fields=[x], nearest=True, on="pointerover", empty=False,
                                   clear="pointerout")
        tip = ([alt.Tooltip(f"{x}:T", title="Kỳ", format=spec.get("tipfmt", "%d/%m/%Y"))]
               if thoi_gian else [alt.Tooltip(f"{x}:N", title=x)])
        if color:
            tip.append(alt.Tooltip(f"{color}:N", title=color))
        tip.append(alt.Tooltip(f"{y}:Q", title=y, format=vfmt))
        lop.append(base.mark_point(size=70, filled=True, stroke=m["nen"], strokeWidth=2,
                                   opacity=1).encode(
            opacity=alt.condition(chon, alt.value(1), alt.value(0 if len(data) > 24 else 1)),
            tooltip=tip).add_params(chon))
        lop.insert(0, alt.Chart(data).mark_rule(color=m["mo"], strokeWidth=1).encode(
            x=alt.X(f"{x}:T") if thoi_gian else alt.X(f"{x}:N",
                                                      sort=list(dict.fromkeys(data[x])))
        ).transform_filter(chon))
        return cau_hinh(alt.layer(*lop), height or 300, gon)

    # ---------------------------------------------------------------- bản đồ nhiệt
    if kind == "heat":
        xs = list(dict.fromkeys(data[x]))
        ys = list(dict.fromkeys(data[color]))
        vmax = max(float(data[y].max() or 0), 1)
        base = alt.Chart(data).encode(
            x=alt.X(f"{x}:N", title=None, sort=xs, axis=alt.Axis(labelAngle=0, orient="top",
                                                                 domain=False, ticks=False)),
            y=alt.Y(f"{color}:N", title=None, sort=ys, axis=alt.Axis(domain=False, ticks=False)))
        o = base.mark_rect(cornerRadius=4, stroke=m["nen"], strokeWidth=2).encode(
            color=alt.Color(f"{y}:Q", legend=None, scale=alt.Scale(range=tuan_tu(),
                                                                   domain=[0, vmax])),
            tooltip=[alt.Tooltip(f"{color}:N"), alt.Tooltip(f"{x}:N"),
                     alt.Tooltip(f"{y}:Q", format=vfmt)])
        so = base.mark_text(fontSize=11 if gon else 12, fontWeight=500).encode(
            text=alt.condition(f"datum['{y}'] > 0", alt.Text(f"{y}:Q", format=vfmt),
                               alt.value("")),
            color=alt.condition(f"datum['{y}'] > {vmax * .45}", alt.value("#FFFFFF"),
                                alt.value("#1D1D1F")))
        return cau_hinh(o + so, height or max(160, 34 * len(ys) + 30), gon)

    # ---------------------------------------------------------------- thanh / cột
    horiz = spec.get("horizontal") or kind == "hbar"
    n = data[x].nunique()
    cat_axis = (alt.Axis(labelLimit=95 if gon else 240, labelAngle=0, domain=False, ticks=False,
                         labelPadding=6 if gon else 8)
                if horiz else
                alt.Axis(labelAngle=0 if n <= 12 else -40, labelLimit=140, domain=True,
                         ticks=False))
    sort = (alt.EncodingSortField(y, "sum", "descending") if horiz and not spec.get("giu_thu_tu")
            else _thu_tu(data[x]))
    cenc_cat = (alt.Y(f"{x}:N", title=None, sort=sort, axis=cat_axis) if horiz
                else alt.X(f"{x}:N", title=None, sort=sort, axis=cat_axis))
    vax = (alt.Axis(labelExpr="format(datum.value / 1e6, ',.0f') + ' tr'", tickCount=5,
                    domain=False, ticks=False)
           if money else alt.Axis(format="d" if not pct else ".0f", tickCount=5, domain=False,
                                  ticks=False))
    val = (alt.X(f"{y}:Q", title=None, axis=vax) if horiz
           else alt.Y(f"{y}:Q", title=None, axis=vax))
    data["_lbl"] = [_tien(v) if money else (f"{v:,.1f}%" if pct else _so(v)) for v in data[y]]
    tip = [alt.Tooltip(f"{x}:N", title=x)] + (
        [alt.Tooltip(f"{color}:N", title=color)] if color else []) + [
        alt.Tooltip("_lbl:N", title=y)]
    # bề dày ≤ 24px (cột đứng ít nhóm: cố định 24px; nhiều nhóm: 62% khe)
    if horiz:
        kich = {"size": 18} if n <= 14 else {"height": {"band": .62}}
    else:
        kich = {"size": 24} if n <= 14 else {"width": {"band": .62}}
    enc = {"x": val, "y": cenc_cat} if horiz else {"x": cenc_cat, "y": val}

    if kind in ("stack", "stack_cat"):
        doms = list(dict.fromkeys(data[color]))
        if kind == "stack":
            from .schema import TRANG_THAI
            doms = [s for s in TRANG_THAI if s in set(doms)] + [d for d in doms
                                                                 if d not in TRANG_THAI]
        data["_o"] = data[color].map({d: i for i, d in enumerate(doms)})
        enc["color"] = alt.Color(f"{color}:N", sort=doms, scale=alt.Scale(
            domain=doms, range=_mau_nhom(doms, ten_mau)))
        enc["order"] = alt.Order("_o:Q")
        mark = alt.Chart(data).mark_bar(stroke=m["nen"], strokeWidth=2, **kich)
        c = mark.encode(**enc, tooltip=tip)
        h = height or (max(200, min(620, 30 * n + 40)) if horiz else 300)
        return cau_hinh(c, h, gon)

    if kind == "group":
        doms = list(dict.fromkeys(data[color]))
        enc["color"] = alt.Color(f"{color}:N", sort=doms, scale=alt.Scale(
            domain=doms, range=_mau_nhom(doms, ten_mau)))
        mark = alt.Chart(data).mark_bar(cornerRadiusEnd=4, stroke=m["nen"], strokeWidth=1.5,
                                        **({"height": {"band": .85}} if horiz else
                                           {"size": max(8, min(22, 64 // len(doms)))}
                                           if n * len(doms) <= 16 else
                                           {"width": {"band": .85}}))
        enc["yOffset" if horiz else "xOffset"] = (alt.YOffset if horiz else alt.XOffset)(
            f"{color}:N", sort=doms, scale=alt.Scale(paddingOuter=.6 if n <= 2 else .2))
        c = mark.encode(**enc, tooltip=tip)
        h = height or (max(220, min(680, 22 * n * len(doms) + 40)) if horiz else 300)
        return cau_hinh(c, h, gon)

    # một chuỗi: một màu; nhãn giá trị ở đầu thanh
    mau = spec.get("mau") or cat()[0]
    mark = alt.Chart(data).mark_bar(cornerRadiusEnd=4, color=mau, **kich)
    if spec.get("mau_theo_nhom"):  # mỗi thanh một màu riêng (vd bước tuyển sinh), không chú giải
        doms = list(dict.fromkeys(data[x]))
        enc["color"] = alt.Color(f"{x}:N", legend=None, scale=alt.Scale(
            domain=doms, range=_mau_nhom(doms, ten_mau)))
    c = mark.encode(**enc, tooltip=tip)
    if n <= 30:
        so = alt.Chart(data).mark_text(
            align="left" if horiz else "center", baseline="middle" if horiz else "bottom",
            dx=6 if horiz else 0, dy=0 if horiz else -5, fontSize=11, color=m["phu"]).encode(
            **({"x": val, "y": cenc_cat} if horiz else {"x": cenc_cat, "y": val}),
            text="_lbl:N")
        c = c + so
    h = height or (max(200, min(640, 28 * n + 30)) if horiz else 300)
    return cau_hinh(c, h, gon)


def phan_doan(phan: list[tuple[str, float]], mau: dict | None = None, height: int = 14,
              key: str | None = None):
    """Thanh phân đoạn (một tổng chia ≤ 6 phần) kèm chú giải số + %: thay cho biểu đồ tròn."""
    tong = sum(v for _, v in phan) or 1
    m = _muc()
    ds = [(t, v, (mau or {}).get(t) or cat()[i]) for i, (t, v) in enumerate(phan[:8])]
    thanh = "".join(
        f'<span title="{t}: {_so(v)}" style="flex:{v};background:{c};min-width:{4 if v else 0}px">'
        f'</span>' for t, v, c in ds if v)
    chu = "".join(
        f'<span class="tp-seg-i"><i style="background:{c}"></i>{t}'
        f'<b>{_so(v)}</b><em>{v / tong:.0%}</em></span>' for t, v, c in ds)
    st.html(f'''<div class="tp-seg" style="--seg-h:{height}px;--seg-gap:{m["nen"]}">
<div class="tp-seg-bar">{thanh}</div><div class="tp-seg-ds">{chu}</div></div>''')
