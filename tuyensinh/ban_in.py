"""Bản in cho Sự kiện tuyển sinh (PDF, 300 dpi, dựng bằng Pillow — không thêm thư viện):

- Phiếu thông tin: A4 ngang, 4 phiếu / trang (cắt theo đường chấm). QR đầu phiếu là biểu mẫu
  đăng ký online của sự kiện, dưới tiêu đề ghi tên sự kiện; phụ huynh viết tay họ tên HS, SĐT,
  lớp đăng ký (hoặc quét QR để tự điền).
- Poster để bàn A4 dọc: "Đăng ký tư vấn tại đây" + QR lớn của sự kiện.
"""
from __future__ import annotations

import io
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import config

DPI = 300
GOC = Path(__file__).resolve().parents[1] / "static"
XANH = (11, 59, 140)          # #0B3B8C xanh đậm
XANH_2 = (18, 86, 196)        # #1256C4
XANH_NHAT = (232, 240, 252)
CHU = (36, 50, 74)
XAM = (122, 134, 154)


def mm(v: float) -> int:
    return round(v * DPI / 25.4)


def hotline() -> str:
    return str(config.get("TRUONG_DIEN_THOAI", "0911 97 71 71"))


@lru_cache(maxsize=32)
def _font(kieu: str, pt: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(GOC / "fonts" / f"BeVietnamPro-{kieu}.ttf"),
                              round(pt * DPI / 72))


@lru_cache(maxsize=8)
def _anh(ten: str) -> Image.Image:
    return Image.open(GOC / ten).convert("RGBA")


def _theo_cao(im: Image.Image, cao: int) -> Image.Image:
    return im.resize((round(im.width * cao / im.height), cao), Image.LANCZOS)


def _qr(url: str, canh: int, error: str = "m") -> Image.Image:
    import segno

    qr = segno.make(url, error=error)
    n = qr.symbol_size(border=0)[0]
    b = io.BytesIO()  # mỗi ô đúng số nguyên điểm ảnh (ô đều nhau, máy quét đọc chuẩn)
    qr.save(b, kind="png", scale=max(1, canh // n), border=0, dark="#0B3B8C")
    ma = Image.open(b).convert("RGB")
    nen = Image.new("RGB", (canh, canh), "white")
    nen.paste(ma, ((canh - ma.width) // 2, (canh - ma.height) // 2))
    return nen


def _vua(d: ImageDraw.ImageDraw, text: str, kieu: str, pt: float, rong: int,
         pt_min: float = 6) -> tuple[str, ImageFont.FreeTypeFont]:
    """Thu nhỏ chữ cho vừa bề ngang; nhỏ nhất vẫn dài thì cắt và thêm '…'."""
    while pt > pt_min and d.textlength(text, font=_font(kieu, pt)) > rong:
        pt -= 0.5
    f = _font(kieu, pt)
    if d.textlength(text, font=f) > rong:
        while text and d.textlength(text + "…", font=f) > rong:
            text = text[:-1]
        text = text.rstrip() + "…"
    return text, f


def _giua(d, cx: int, y: int, text: str, font, fill):
    d.text((cx, y), text, font=font, fill=fill, anchor="mt")


def _gach(d, x0: int, x1: int, y: int, fill=(150, 160, 185), dai=mm(2.2), ho=mm(1.4), day=4):
    x = x0
    while x < x1:
        d.line([(x, y), (min(x + dai, x1), y)], fill=fill, width=day)
        x += dai + ho


def _pdf(trang: list[Image.Image]) -> bytes:
    b = io.BytesIO()
    rgb = [t.convert("RGB") for t in trang]
    rgb[0].save(b, format="PDF", resolution=DPI, save_all=True, append_images=rgb[1:])
    return b.getvalue()


# ------------------------------------------------------------------ phiếu thông tin
def _phieu(ten: str, nam_hoc: str, url: str, qr: Image.Image) -> Image.Image:
    W, H = mm(148.5), mm(105)
    im = Image.new("RGBA", (W, H), "white")
    d = ImageDraw.Draw(im)
    # họa tiết + linh vật phía dưới
    sao = _theo_cao(_anh("in_an/sao.png"), mm(32))
    im.alpha_composite(sao, (W - sao.width - mm(3), H - sao.height - mm(2)))
    lv = _theo_cao(_anh("in_an/linh_vat.png"), mm(28))
    im.alpha_composite(lv, (mm(16), H - lv.height - mm(2)))
    # đầu phiếu: logo · hotline · QR
    logo = _theo_cao(_anh("logo_truong.png"), mm(11))
    im.alpha_composite(logo, (mm(8), mm(7)))
    q = qr.width  # 19 mm: gọn bằng khối hotline
    qx, qy = W - mm(8) - q, mm(5)
    im.paste(qr, (qx, qy))
    _giua(d, qx + q // 2, qy + q + mm(0.7), "Quét để đăng ký", _font("SemiBold", 6), XANH)
    hx = qx - mm(3)
    d.text((hx, mm(7.5)), "Hotline tư vấn", font=_font("Bold", 8), fill=XANH, anchor="ra")
    f = _font("Bold", 9.5)
    tw = d.textlength(hotline(), font=f)
    d.rounded_rectangle([hx - tw - mm(5), mm(12), hx, mm(18)], radius=mm(3), outline=XANH,
                        width=5)
    d.text((hx - mm(2.5), mm(15)), hotline(), font=f, fill=XANH, anchor="rm")
    # tiêu đề + tên sự kiện
    _giua(d, W // 2, mm(33), "PHIẾU THÔNG TIN", _font("Black", 22), XANH)
    nhan, f = _vua(d, f"{ten} · năm học {nam_hoc}", "SemiBold", 9.5, mm(118))
    tw = d.textlength(nhan, font=f)
    d.rounded_rectangle([W // 2 - tw / 2 - mm(4), mm(43.5), W // 2 + tw / 2 + mm(4), mm(50)],
                        radius=mm(3.2), fill=XANH_NHAT)
    _giua(d, W // 2, mm(44.6), nhan, f, XANH)
    # ô viết tay
    f = _font("Regular", 11)
    for i, (y, nhan) in enumerate(((58, "1. Họ và tên học sinh"), (66, "2. Số điện thoại PHHS"),
                                    (74, "3. Đăng ký vào lớp"))):
        d.text((mm(8), mm(y)), nhan, font=f, fill=CHU, anchor="ls")
        _gach(d, mm(8) + round(d.textlength(nhan, font=f)) + mm(3), W - mm(8), mm(y) + 2)
    return im


def phieu_thong_tin_pdf(ten: str, nam_hoc: str, url: str) -> bytes:
    """A4 ngang, 4 phiếu giống nhau, đường cắt chấm ở giữa."""
    W, H = mm(297), mm(210)
    trang = Image.new("RGBA", (W, H), "white")
    p = _phieu(ten, nam_hoc, url, _qr(url, mm(19), error="l"))  # mã thưa: QR nhỏ vẫn dễ quét
    for x in (0, W - p.width):
        for y in (0, H - p.height):
            trang.alpha_composite(p, (x, y))
    d = ImageDraw.Draw(trang)
    _gach(d, 0, W, H // 2, fill=(190, 196, 210), day=3)
    for y in range(0, H, mm(3.6)):
        d.line([(W // 2, y), (W // 2, min(y + mm(2.2), H))], fill=(190, 196, 210), width=3)
    return _pdf([trang])


# ------------------------------------------------------------------ poster để bàn
def poster_pdf(ten: str, nam_hoc: str, url: str) -> bytes:
    """A4 dọc để bàn / kệ mica: tiêu đề, tên sự kiện, QR lớn, 3 bước, hotline."""
    W, H = mm(210), mm(297)
    im = Image.new("RGBA", (W, H), "white")
    d = ImageDraw.Draw(im)
    # nền: dải sáng phía trên, họa tiết sao góc phải
    for y in range(mm(120)):
        t = y / mm(120)
        c = tuple(round(XANH_NHAT[i] * (1 - t) + 255 * t) for i in range(3))
        d.line([(0, y), (W, y)], fill=c)
    sao = _theo_cao(_anh("in_an/sao.png"), mm(62))
    sao.putalpha(sao.getchannel("A").point(lambda a: a * 0.55))
    im.alpha_composite(sao, (W - sao.width + mm(14), mm(4)))
    logo = _theo_cao(_anh("logo_truong.png"), mm(19))
    im.alpha_composite(logo, ((W - logo.width) // 2, mm(14)))
    _giua(d, W // 2, mm(42), "ĐĂNG KÝ TƯ VẤN", _font("Black", 40), XANH)
    _giua(d, W // 2, mm(60), "TẠI ĐÂY", _font("Black", 40), XANH_2)
    nhan, f = _vua(d, ten, "Bold", 15, mm(160))
    tw = d.textlength(nhan, font=f)
    d.rounded_rectangle([W // 2 - tw / 2 - mm(7), mm(80), W // 2 + tw / 2 + mm(7), mm(92)],
                        radius=mm(6), fill=XANH)
    _giua(d, W // 2, mm(82.3), nhan, f, "white")
    _giua(d, W // 2, mm(95.5), f"Năm học {nam_hoc}", _font("SemiBold", 11), XAM)
    # khung QR bo góc, viền xanh đậm, bóng đổ nhẹ
    k, x0, y0 = mm(118), (W - mm(118)) // 2, mm(104)
    bong = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(bong).rounded_rectangle([x0 + mm(1.5), y0 + mm(2.5), x0 + k + mm(1.5),
                                            y0 + k + mm(2.5)], radius=mm(10),
                                           fill=(11, 59, 140, 60))
    im.alpha_composite(bong)
    d.rounded_rectangle([x0, y0, x0 + k, y0 + k], radius=mm(10), fill="white", outline=XANH,
                        width=mm(2.2))
    q = k - mm(16)
    im.paste(_qr(url, q), (x0 + mm(8), y0 + mm(8)))
    _giua(d, W // 2, y0 + k + mm(5), "Mở camera điện thoại và quét mã để điền thông tin",
          _font("SemiBold", 12.5), CHU)
    # 3 bước
    lv = _theo_cao(_anh("in_an/linh_vat.png"), mm(44))
    im.alpha_composite(lv, (mm(4), H - mm(20) - lv.height + mm(4)))
    buoc = (("1", "Quét mã QR"), ("2", "Điền thông tin"), ("3", "Nhà trường gọi tư vấn"))
    xs = [mm(88), mm(132), mm(176)]
    for x, (so, chu) in zip(xs, buoc):
        r = mm(6.5)
        cy = mm(245)
        d.ellipse([x - r, cy - r, x + r, cy + r], fill=XANH)
        d.text((x, cy), so, font=_font("Black", 16), fill="white", anchor="mm")
        _giua(d, x, cy + r + mm(2.5), chu, _font("Bold", 10.5), XANH)
    for a, b in zip(xs, xs[1:]):
        _gach(d, a + mm(9), b - mm(9), mm(245), fill=(170, 190, 225), day=5)
    # dải chân trang nổi 3D
    y0 = H - mm(20)
    for y in range(y0, H):
        t = (y - y0) / mm(20)
        c = tuple(round(a * (1 - t) + b * t) for a, b in zip((42, 110, 224), (7, 42, 102)))
        d.line([(0, y), (W, y)], fill=c)
    d.line([(0, y0), (W, y0)], fill=(140, 180, 245), width=4)
    _giua(d, W // 2, y0 + mm(4.5), "TRƯỜNG TH, THCS & THPT TÂN PHÚ", _font("Black", 14), "white")
    _giua(d, W // 2, y0 + mm(11.5), f"Hotline tư vấn: {hotline()}", _font("SemiBold", 11),
          (225, 236, 255))
    return _pdf([im])
