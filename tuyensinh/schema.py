"""Định nghĩa các danh sách (SharePoint List) và trường dữ liệu của ứng dụng.

Mỗi trường có `key` là tên nội bộ (internal name) dùng trên SharePoint, không dấu,
và `label` là tên hiển thị tiếng Việt.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Kiểu dữ liệu: text, note (nhiều dòng), date, number, choice, bool
TEXT, NOTE, DATE, NUMBER, CHOICE, BOOL = "text", "note", "date", "number", "choice", "bool"


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    type: str = TEXT
    # Danh sách lựa chọn cố định, hoặc tên danh mục trong danh_muc.json (vd "@tinh")
    options: tuple[str, ...] | str = ()
    required: bool = False
    group: str = ""
    # Tên hiển thị của cột trên list SharePoint có sẵn (mặc định = label)
    sp: str = ""
    # Lựa chọn có gợi ý nhưng vẫn cho gõ giá trị mới (vd tên trường cũ)
    free: bool = False

    @property
    def sp_title(self) -> str:
        return self.sp or self.label


@dataclass(frozen=True)
class ListDef:
    name: str  # tên list trên SharePoint
    title: str
    fields: tuple[Field, ...] = field(default_factory=tuple)

    def get(self, key: str) -> Field:
        for f in self.fields:
            if f.key == key:
                return f
        raise KeyError(key)

    @property
    def keys(self) -> list[str]:
        return [f.key for f in self.fields]


# ---------------------------------------------------------------- Giá trị chung
# Cột "Bước" trên list: 4 nút trạng thái của app
TRANG_THAI = ("Tư vấn", "Nộp hồ sơ", "Nhập học", "Rút hồ sơ")
# Cột "Tình trạng": mức độ tư vấn (theo dữ liệu thực tế của list cũ)
TINH_TRANG = ("Cần tư vấn thêm", "Cần tham quan tư vấn tại trường", "Đang cân nhắc",
              "Chờ HĐTS duyệt", "Đã cấp giấy tiếp nhận", "Nhập học", "Hủy")
PHAN_HE = ("IEP", "ESL")
KHOI = tuple(str(i) for i in range(1, 13))
CHE_DO = ("Nội trú", "Bán trú", "Ngoại trú")
GIOI_TINH = ("Nam", "Nữ")
# Tình trạng của hồ sơ nhập học (theo list cũ)
# "Đã nhập học" (2.32.0): đã bấm Nhập học sau khi hoàn tất thủ tục — Chính thức nhập học
TINH_TRANG_HS = ("Đang nhập hồ sơ", "Đang đóng phí", "Đã đóng phí", "Đã nhập học", "Học tiếp",
                 "Không học tiếp", "Rút hồ sơ")
NGUON = ("Ban TS đến trường tư vấn", "Bạn bè - Người thân", "Quảng cáo tự động", "Mạng xã hội",
         "Hotline", "Trực tiếp", "Gần nhà", "Tự tìm hiểu", "PHHS trường giới thiệu",
         "CBNV Trường-IGC", "Giáo viên trường cũ", "Đi trường TS", "Sự kiện tuyển sinh")
# Nguồn của liên hệ do phụ huynh tự điền form đăng ký tại sự kiện (flow tự ghi vào list)
NGUON_SU_KIEN = "Sự kiện tuyển sinh"
HANH_KIEM = ("Tốt", "Khá", "Đạt", "Chưa đạt")
HOC_LUC = ("Xuất sắc", "Giỏi", "Khá", "Đạt", "Chưa đạt", "Hoàn thành xuất sắc", "Hoàn thành tốt",
           "Hoàn thành", "Chưa hoàn thành", "Tốt", "Trung bình")
# Tổ hợp môn lựa chọn (THPT)
TO_HOP_MON = ("Lý-Địa-GDKTPL-Tin học", "Lý-Hóa-Địa-Tin học", "Lý-Hóa-GDKTPL-Tin học",
              "Lý-Hóa-Sinh-Tin học", "Hóa-Địa-GDKTPL-Tin học", "Sinh-Địa-GDKTPL-Tin học",
              "Lý-Sinh-Địa-Tin học", "Hóa-Sinh-GDKTPL-Tin học", "Hóa-Sinh-Địa-Tin học")
# Giấy tờ thu khi nhập học (nút "Thu hồ sơ")
GIAY_TO_NHAP_HOC = (
    "Phiếu đăng ký nhập học", "Thỏa thuận của Cha mẹ/Người giám hộ học sinh với nhà trường",
    "Giấy khai sinh", "Học bạ Tiểu học", "Học bạ THCS", "Học bạ THPT",
    "Hoàn thành chương trình tiểu học", "Đơn xét tuyển 10",
    "Giấy chứng nhận trúng tuyển vào lớp 10", "Giấy chứng nhận tốt nghiệp THCS tạm thời",
    "Bằng tốt nghiệp THCS", "Bảng điểm", "Đơn xin chuyển trường",
    "Giấy giới thiệu chuyển trường của trường nơi chuyển đi",
    "Giấy giới thiệu chuyển trường của UBND/Sở GD&ĐT")
# Môn học ở "Quá trình học tập" (điểm 1, điểm 2 như app cũ)
MON_HOC = (("Toan", "Toán"), ("Van", "Ngữ văn"), ("TV", "Tiếng Việt"), ("Anh", "Tiếng Anh"),
           ("GDCD", "GDCD"), ("LSDL", "LS và ĐL"), ("KHTN", "KHTN"), ("Tin", "Tin học"),
           ("CongNghe", "Công nghệ"), ("Ly", "Vật lý"), ("Hoa", "Hóa học"), ("Sinh", "Sinh học"),
           ("Su", "Lịch sử"), ("Dia", "Địa lý"), ("GDKTPL", "GDKT&PL"))

# ---------------------------------------------------------------- Data tuyển sinh
# Khớp với list "Data tuyển sinh" hiện có trên site tuyensinh2 (sp = tên hiển thị cột).
G_LIENHE, G_HOCSINH, G_TRUONGCU, G_KETOAN = (
    "Liên hệ & tư vấn", "Học sinh", "Trường cũ & kết quả học tập", "Hệ thống")

TUYEN_SINH = ListDef(
    name="Data_TuyenSinh",
    title="Data tuyển sinh",
    fields=(
        # --- Liên hệ & tư vấn
        Field("NamHoc", "Năm học", CHOICE, "@nam_hoc", required=True, sp="Nam hoc",
              group=G_LIENHE),
        Field("NgayLienHe", "Ngày liên hệ", DATE, required=True, group=G_LIENHE),
        Field("SDT", "SĐT", required=True, group=G_LIENHE),
        Field("Nguon", "Nguồn", CHOICE, NGUON, group=G_LIENHE),
        # Nguồn = Sự kiện tuyển sinh: tên sự kiện (vd "Ngày hội tư vấn 14/12/2026")
        Field("SuKien", "Chi tiết sự kiện", group=G_LIENHE),
        Field("TenLienHe", "Tên liên hệ (Tài khoản FB)", sp="Tài khoản FB", group=G_LIENHE),
        Field("NguoiGioiThieu", "Người giới thiệu", group=G_LIENHE),
        Field("TrangThai", "Bước", CHOICE, TRANG_THAI, required=True, group=G_LIENHE),
        Field("TinhTrang", "Tình trạng tư vấn", CHOICE, TINH_TRANG, sp="Tình trạng",
              group=G_LIENHE),
        Field("NguoiNhanHoSo", "Người nhận hồ sơ", group=G_LIENHE),
        Field("GhiChu", "Nội dung đã trao đổi", NOTE, group=G_LIENHE),
        # --- Học sinh
        Field("HoTenHS", "Họ tên HS", required=True, group=G_HOCSINH),
        Field("NgaySinh", "Ngày sinh", DATE, group=G_HOCSINH),
        Field("Khoi", "Khối", CHOICE, KHOI, required=True, group=G_HOCSINH),
        Field("PhanHe", "Phân hệ", CHOICE, PHAN_HE, free=True, group=G_HOCSINH),
        Field("GioiTinh", "Giới tính", CHOICE, GIOI_TINH, group=G_HOCSINH),
        Field("CheDo", "Chế độ", CHOICE, CHE_DO, group=G_HOCSINH),
        # --- Trường cũ & kết quả học tập
        # Chọn Tỉnh → Phường/Xã (địa giới mới) → gợi ý trường thuộc phường/xã đó.
        # Cột "Trường cũ_Quận huyện" có sẵn trên list nay lưu Phường/Xã.
        Field("TruongCu_Tinh", "Trường cũ - Tỉnh/Thành phố", CHOICE, "@tinh",
              sp="Trường cũ_tỉnh", group=G_TRUONGCU),
        Field("TruongCu_PhuongXa", "Trường cũ - Phường/Xã", CHOICE, "@xa:TruongCu_Tinh",
              sp="Trường cũ_Quận huyện", group=G_TRUONGCU),
        Field("TruongCu", "Trường cũ", CHOICE, "@truong:TruongCu_Tinh,TruongCu_PhuongXa",
              free=True, group=G_TRUONGCU),
        # Quận/huyện, tỉnh trước sáp nhập (giữ lại từ dữ liệu cũ để tra cứu)
        Field("TruongCu_DiaChiCu", "Trường cũ - Địa chỉ cũ (trước sáp nhập)", group=G_TRUONGCU),
        Field("Toan1", "Toán 1", NUMBER, group=G_TRUONGCU),
        Field("Van1", "Văn 1", NUMBER, group=G_TRUONGCU),
        Field("Anh1", "Anh 1", NUMBER, group=G_TRUONGCU),
        Field("TV1", "TV 1", NUMBER, group=G_TRUONGCU),
        Field("Toan2", "Toán 2", NUMBER, group=G_TRUONGCU),
        Field("Van2", "Văn 2", NUMBER, group=G_TRUONGCU),
        Field("Anh2", "Tiếng Anh 2", NUMBER, group=G_TRUONGCU),
        Field("TV2", "TV 2", NUMBER, group=G_TRUONGCU),
        Field("HanhKiem1", "Hạnh kiểm 1", CHOICE, HANH_KIEM, group=G_TRUONGCU),
        Field("HanhKiem2", "Hạnh kiểm 2", CHOICE, HANH_KIEM, group=G_TRUONGCU),
        # Không còn giữ chỗ: các cột Giữ chỗ / Số tiền xác nhận / Người xác nhận / tài khoản hoàn
        # phí vẫn nằm trên SharePoint (dữ liệu cũ giữ nguyên) nhưng app không đọc / ghi nữa.
        # Tài khoản Microsoft 365 lưu gần nhất (app tự ghi)
        Field("NguoiCapNhat", "Người cập nhật", group=G_KETOAN),
    ),
)

# ---------------------------------------------------------------- Data nhập học
# Trùng với biểu mẫu "Danh sách học sinh" (import VEMIS / CSDL ngành).
G_CHUNG, G_DIACHI, G_GIAYTO, G_GIADINH, G_LIENLAC = (
    "Thông tin chung", "Địa chỉ", "Giấy tờ & chính sách", "Gia đình", "Liên lạc & khác")
G_HOCTAP, G_KHANCAP, G_NGANHANG, G_MON, G_HOCPHI = (
    "Quá trình học tập", "Liên hệ khẩn cấp", "Tài khoản ngân hàng", "Lựa chọn môn",
    "Hồ sơ & học phí")


def _diem_fields() -> tuple:
    out = []
    for dot in ("1", "2"):
        out.append(Field(f"HocLuc{dot}", f"Học lực {dot}", CHOICE, HOC_LUC, free=True,
                         group=G_HOCTAP))
        out.append(Field(f"HanhKiem{dot}", f"Hạnh kiểm {dot}", CHOICE, HANH_KIEM, free=True,
                         group=G_HOCTAP))
        out += [Field(f"{k}{dot}", f"{ten} {dot}", NUMBER, group=G_HOCTAP) for k, ten in MON_HOC]
    return tuple(out)

NHAP_HOC = ListDef(
    name="Data_NhapHoc",
    title="Hồ sơ nhập học",
    fields=(
        Field("TuyenSinhID", "ID tuyển sinh", group="_"),
        # --- Thông tin chung
        Field("NamHoc", "Năm học", CHOICE, "@nam_hoc", required=True, sp="Nam hoc",
              group=G_CHUNG),
        # Không bắt buộc: HS mới nhập học thường "chưa xếp lớp" (vẫn tính vào mức hoàn thiện)
        Field("LopHoc", "Lớp học", group=G_CHUNG),
        Field("MaHocSinh", "Mã học sinh", group=G_CHUNG),
        Field("MaVEMIS", "Mã VEMIS", group=G_CHUNG),
        Field("MaMOET", "Mã MOET", group=G_CHUNG),
        Field("SoDangBo", "Sổ đăng bộ", group=G_CHUNG),
        Field("HoTen", "Họ và tên", required=True, group=G_CHUNG),
        Field("NgaySinh", "Ngày sinh", DATE, required=True, group=G_CHUNG),
        Field("NgayVaoTruong", "Ngày vào trường", DATE, group=G_CHUNG),
        Field("GioiTinh", "Giới tính", CHOICE, GIOI_TINH, group=G_CHUNG),
        Field("QuocTich", "Quốc tịch", CHOICE, "@quoc_tich", group=G_CHUNG),
        Field("DanToc", "Dân tộc", CHOICE, "@dan_toc", group=G_CHUNG),
        Field("TonGiao", "Tôn giáo", CHOICE, "@ton_giao", group=G_CHUNG),
        # Ngoài biểu mẫu VEMIS (không xuất ra file VEMIS)
        Field("Khoi", "Khối", CHOICE, KHOI, group=G_CHUNG),
        Field("PhanHe", "Phân hệ", CHOICE, PHAN_HE, free=True, group=G_CHUNG),
        Field("TinhTrangHS", "Tình trạng hồ sơ", CHOICE, TINH_TRANG_HS, free=True, group=G_CHUNG),
        Field("LopCu", "Lớp cũ", group=G_CHUNG),
        # Trường cũ: lấy từ Data tuyển sinh (không có trong biểu mẫu VEMIS)
        Field("TruongCu_Tinh", "Trường cũ - Tỉnh/Thành phố", CHOICE, "@tinh", group=G_CHUNG),
        Field("TruongCu_PhuongXa", "Trường cũ - Phường/Xã", CHOICE, "@xa:TruongCu_Tinh",
              group=G_CHUNG),
        Field("TruongCu", "Trường cũ", CHOICE, "@truong:TruongCu_Tinh,TruongCu_PhuongXa",
              free=True, group=G_CHUNG),
        # --- Địa chỉ
        Field("ChoO_SoNha", "Chỗ ở hiện nay - SN/Xóm", group=G_DIACHI),
        Field("ChoO_KhuDanCu", "Chỗ ở hiện nay - Khu dân cư", group=G_DIACHI),
        Field("ChoO_Tinh", "Chỗ ở hiện nay - Tỉnh/Tp", CHOICE, "@tinh", group=G_DIACHI),
        Field("ChoO_Xa", "Chỗ ở hiện nay - Xã/Phường", CHOICE, "@xa:ChoO_Tinh", group=G_DIACHI),
        Field("HK_SoNha", "Hộ khẩu thường trú - SN/Xóm", group=G_DIACHI),
        Field("HK_KhuDanCu", "Hộ khẩu thường trú - Khu dân cư", group=G_DIACHI),
        Field("HK_Tinh", "Hộ khẩu thường trú - Tỉnh/Tp", CHOICE, "@tinh", group=G_DIACHI),
        Field("HK_Xa", "Hộ khẩu thường trú - Xã/Phường", CHOICE, "@xa:HK_Tinh", group=G_DIACHI),
        Field("NoiSinh_ThongTin", "Nơi sinh - Thông tin nơi sinh", group=G_DIACHI),
        Field("NoiSinh_Tinh", "Nơi sinh - Tỉnh/Tp", CHOICE, "@tinh", group=G_DIACHI),
        Field("NoiSinh_Xa", "Nơi sinh - Xã/Phường", CHOICE, "@xa:NoiSinh_Tinh", group=G_DIACHI),
        Field("QueQuan_ThongTin", "Quê quán - Thông tin quê quán", group=G_DIACHI),
        Field("QueQuan_Tinh", "Quê quán - Tỉnh/Tp", CHOICE, "@tinh", group=G_DIACHI),
        Field("QueQuan_Xa", "Quê quán - Xã/Phường", CHOICE, "@xa:QueQuan_Tinh", group=G_DIACHI),
        Field("NoiKS_Tinh", "Nơi khai sinh - Tỉnh/Tp", CHOICE, "@tinh", group=G_DIACHI),
        Field("NoiKS_Xa", "Nơi khai sinh - Xã/Phường", CHOICE, "@xa:NoiKS_Tinh", group=G_DIACHI),
        # --- Giấy tờ & chính sách
        Field("CanCuoc", "Căn cước", group=G_GIAYTO),
        Field("NgayCapCanCuoc", "Ngày cấp Căn cước", DATE, group=G_GIAYTO),
        Field("NoiCapCanCuoc", "Nơi cấp Căn cước", group=G_GIAYTO),
        Field("DienChinhSach", "Diện chính sách", CHOICE, "@dien_chinh_sach", group=G_GIAYTO),
        Field("CanNgheo", "Cận nghèo", BOOL, group=G_GIAYTO),
        Field("DoanVien", "Đoàn viên", BOOL, group=G_GIAYTO),
        Field("DoiVien", "Đội viên", BOOL, group=G_GIAYTO),
        Field("KhuyetTat", "Khuyết tật", CHOICE, "@khuyet_tat", group=G_GIAYTO),
        Field("NoiTruBanTru", "N.trú, B.trú", CHOICE, "@noi_tru_ban_tru", group=G_GIAYTO),
        # chuyển Bán trú -> Nội trú giữa năm: đánh giá nội trú tính từ tháng này
        Field("NgayVaoNoiTru", "Ngày vào nội trú", DATE, group=G_GIAYTO),
        Field("MaBHYT", "Mã số BHYT", group=G_GIAYTO),
        Field("HoSoDaNop", "Hồ sơ đã nộp", NOTE, group=G_GIAYTO),
        # --- Gia đình
        Field("TenCha", "Tên cha", group=G_GIADINH),
        Field("NgheNghiepCha", "Nghề nghiệp cha", group=G_GIADINH),
        Field("NamSinhCha", "Năm sinh cha", group=G_GIADINH),
        Field("CanCuocCha", "Căn cước cha", group=G_GIADINH),
        Field("DonViCongTacCha", "Đơn vị công tác cha", group=G_GIADINH),
        Field("TenMe", "Tên mẹ", group=G_GIADINH),
        Field("NgheNghiepMe", "Nghề nghiệp mẹ", group=G_GIADINH),
        Field("NamSinhMe", "Năm sinh mẹ", group=G_GIADINH),
        Field("CanCuocMe", "Căn cước mẹ", group=G_GIADINH),
        Field("DonViCongTacMe", "Đơn vị công tác mẹ", group=G_GIADINH),
        Field("EmailCha", "Email cha", group=G_GIADINH),
        Field("EmailMe", "Email mẹ", group=G_GIADINH),
        Field("NguoiGiamHo", "Người giám hộ", group=G_GIADINH),
        Field("NamSinhNGH", "Năm sinh người giám hộ", group=G_GIADINH),
        Field("NgheNghiepNGH", "Nghề nghiệp người giám hộ", group=G_GIADINH),
        Field("CanCuocNGH", "Căn cước người giám hộ", group=G_GIADINH),
        Field("DienThoaiNGH", "Điện thoại người giám hộ", group=G_GIADINH),
        Field("EmailNGH", "Email người giám hộ", group=G_GIADINH),
        # --- Liên lạc & khác
        Field("DienThoaiSLL", "Điện thoại SLL", group=G_LIENLAC),
        Field("EmailSLL", "Email SLL", group=G_LIENLAC),
        Field("DienThoaiBo", "Điện thoại bố", group=G_LIENLAC),
        Field("DienThoaiMe", "Điện thoại mẹ", group=G_LIENLAC),
        Field("DienThoaiHS", "Điện thoại HS", group=G_LIENLAC),
        Field("KhanCap_Ten", "Liên hệ khẩn cấp - Họ tên", group=G_KHANCAP),
        Field("KhanCap_SDT", "Liên hệ khẩn cấp - SĐT", group=G_KHANCAP),
        Field("KhanCap_QuanHe", "Liên hệ khẩn cấp - Quan hệ", group=G_KHANCAP),
        Field("DangKyXe", "Đăng ký xe đưa đón", group=G_HOCPHI),
        Field("DiemDonTra", "Điểm đón trả", group=G_HOCPHI),
        # --- Quá trình học tập (điểm, học lực, hạnh kiểm ở trường cũ)
        *_diem_fields(),
        # --- Tài khoản ngân hàng (nhận hoàn phí)
        Field("TenChuTaiKhoan", "Tên chủ tài khoản", group=G_NGANHANG),
        Field("NganHang", "Ngân hàng", group=G_NGANHANG),
        Field("SoTaiKhoan", "Số tài khoản", group=G_NGANHANG),
        # --- Lựa chọn môn (tổ hợp môn THPT)
        Field("LuaChon1", "Lựa chọn 1", CHOICE, TO_HOP_MON, free=True, group=G_MON),
        Field("LuaChon2", "Lựa chọn 2", CHOICE, TO_HOP_MON, free=True, group=G_MON),
        Field("LuaChon3", "Lựa chọn 3", CHOICE, TO_HOP_MON, free=True, group=G_MON),
        # --- Hồ sơ & học phí
        Field("NgayNhanHoSo", "Ngày nhận hồ sơ", DATE, group=G_HOCPHI),
        Field("SoTienThanhToan", "Số tiền PHHS thanh toán", NUMBER, group=G_HOCPHI),
        Field("SoTienConLai", "Số tiền còn lại", NUMBER, group=G_HOCPHI),
        Field("TongDaThu", "Tổng số tiền đã thu", NUMBER, group=G_HOCPHI),
        Field("NgayDongPhi", "Ngày đóng phí", DATE, group=G_HOCPHI),
        Field("KeToanXacNhan", "Kế toán xác nhận", group=G_HOCPHI),
        Field("NguoiNhanHoSo", "Người nhận hồ sơ", group=G_HOCPHI),
        Field("NguoiCapNhat", "Người cập nhật", group=G_HOCPHI),
        Field("GhiChu", "Ghi chú", NOTE, group=G_LIENLAC),
    ),
)

# Danh mục giấy tờ cần nộp theo khối (chỉnh ở trang Cài đặt). Mỗi dòng = 1 giấy tờ của 1 khối.
GIAY_TO = ListDef(
    name="DanhMuc_GiayTo",
    title="Danh mục giấy tờ cần nộp theo khối",
    fields=(
        Field("Khoi", "Khối (vd 10-IEP, 7)", required=True),
        Field("TenGiayTo", "Tên giấy tờ", required=True),
        Field("ThuTu", "Thứ tự", NUMBER),
    ),
)

# ---------------------------------------------------------------- Nội trú
# Đánh giá hằng ngày của giáo viên quản nhiệm phòng (6 mục, xem tuyensinh/noi_tru.py)
MUC_DANH_GIA = ("Tốt", "Khá", "Trung bình", "Chưa tốt")
NOI_TRU_PHONG = ListDef(
    name="NoiTru_Phong",
    title="Phòng nội trú, giáo viên quản nhiệm và học sinh trong phòng",
    fields=(
        Field("NamHoc", "Năm học", required=True),
        Field("TenPhong", "Tên phòng", required=True),
        Field("Khu", "Khu / dãy nhà"),
        Field("GiaoVienID", "ID tài khoản giáo viên quản nhiệm"),
        Field("GiaoVien", "Giáo viên quản nhiệm"),
        # giáo viên quản nhiệm thứ hai (không bắt buộc) — cùng quyền đánh giá phòng
        Field("GiaoVien2ID", "ID tài khoản giáo viên quản nhiệm 2"),
        Field("GiaoVien2", "Giáo viên quản nhiệm 2"),
        Field("HocSinhIDs", "Học sinh trong phòng (ID hồ sơ nhập học)", NOTE),
        Field("GhiChu", "Ghi chú", NOTE),
    ),
)
# Đánh giá nội trú THEO THÁNG: mỗi học sinh mỗi tháng một dòng, 6 mục nhận xét bằng lời (không
# chấm mức), mỗi mục một cột (đọc thẳng trên SharePoint). List đánh giá theo ngày cũ (NoiTru_DanhGia) giữ nguyên, app không dùng nữa.
NOI_TRU_DANH_GIA = ListDef(
    name="NoiTru_DanhGiaThang",
    title="Đánh giá nội trú theo tháng — mỗi học sinh mỗi tháng một dòng",
    fields=(
        Field("NamHoc", "Năm học", required=True),
        Field("Thang", "Tháng (YYYY-MM)", required=True),
        Field("HocSinhID", "ID hồ sơ nhập học", required=True),
        Field("HoTen", "Học sinh"),
        Field("Lop", "Lớp"),
        Field("PhongID", "ID phòng"),
        Field("Phong", "Phòng"),
        Field("NeNep_NX", "Nhận xét nề nếp", NOTE),
        Field("HocTap_NX", "Nhận xét học tập", NOTE),
        Field("SucKhoe_NX", "Nhận xét sức khỏe - tâm lý", NOTE),
        Field("DiemSang", "Điểm sáng trong tháng", NOTE),
        Field("TraoDoi", "Quá trình trao đổi và hỗ trợ", NOTE),
        Field("DinhHuong", "Định hướng giáo dục", NOTE),
        Field("NguoiDanhGia", "Người đánh giá"),
        Field("NgayDanhGia", "Ngày đánh giá", DATE),
    ),
)

# Tài khoản đăng nhập của app (dùng khi chưa bật đăng nhập Microsoft 365)
VAI_TRO = ("Quản trị", "Tuyển sinh", "Kế toán", "Giáo vụ", "Chỉ xem báo cáo",
           "GV quản nhiệm", "Tổ trưởng quản nhiệm")
# Các trang có thể phân quyền (tên trùng tiêu đề trang trên thanh menu)
TRANG = ("Tổng quan", "Data tuyển sinh", "Sự kiện tuyển sinh", "Hồ sơ nhập học",
         "Email phụ huynh", "Giấy tờ cần thu", "Xu hướng", "Nội trú", "Báo cáo",
         "Cài đặt & đồng bộ")
QUYEN_MAC_DINH = {
    "Quản trị": TRANG,
    "Tuyển sinh": ("Tổng quan", "Data tuyển sinh", "Sự kiện tuyển sinh", "Hồ sơ nhập học",
                   "Email phụ huynh", "Giấy tờ cần thu", "Báo cáo"),
    "Kế toán": ("Tổng quan", "Hồ sơ nhập học", "Báo cáo"),
    "Giáo vụ": ("Tổng quan", "Hồ sơ nhập học", "Email phụ huynh", "Báo cáo"),
    "Chỉ xem báo cáo": ("Tổng quan", "Báo cáo"),
    "GV quản nhiệm": ("Nội trú",),
    "Tổ trưởng quản nhiệm": ("Nội trú",),
}
TAI_KHOAN = ListDef(
    name="DanhMuc_TaiKhoan",
    title="Tài khoản đăng nhập app tuyển sinh",
    fields=(
        Field("HoTen", "Họ tên", required=True),
        Field("TenDangNhap", "Tên đăng nhập", required=True),
        Field("MatKhau", "Mật khẩu (đã mã hóa)"),
        Field("VaiTro", "Vai trò", CHOICE, VAI_TRO),
        Field("Quyen", "Trang được phép", NOTE),
        Field("HoatDong", "Hoạt động", CHOICE, ("Có", "Không")),
    ),
)

# Nhật ký hoạt động: mỗi thao tác ghi thành công / đăng nhập một dòng (chỉ Quản trị xem)
NHAT_KY = ListDef(
    name="NhatKy_HoatDong",
    title="Nhật ký hoạt động (ai làm gì, lúc nào)",
    fields=(
        Field("ThoiGian", "Thời gian"),
        Field("NguoiDung", "Người thao tác"),
        Field("VaiTro", "Vai trò"),
        Field("HanhDong", "Hành động"),
        Field("Trang", "Trang"),
        Field("ChiTiet", "Chi tiết", NOTE),
    ),
)

# Lưu trữ rút hồ sơ: mỗi lần rút (ở Data tuyển sinh hoặc Hồ sơ nhập học) ghi một dòng, không
# sửa / xóa theo hồ sơ gốc — tra cứu lý do rút về sau
RUT_HO_SO = ListDef(
    name="LuuTru_RutHoSo",
    title="Lưu trữ danh sách rút hồ sơ và lý do",
    fields=(
        Field("NamHoc", "Năm học"),
        Field("NgayRut", "Ngày rút", DATE),
        Field("HoTen", "Họ tên HS", required=True),
        Field("NgaySinh", "Ngày sinh", DATE),
        Field("Khoi", "Khối"),
        Field("LopHoc", "Lớp"),
        Field("SDT", "SĐT liên hệ"),
        Field("CheDo", "Chế độ"),
        Field("Buoc", "Rút ở bước"),
        Field("LyDo", "Lý do rút", NOTE),
        Field("NguoiThucHien", "Người thực hiện"),
        Field("TuyenSinhID", "Mã Data tuyển sinh"),
        Field("NhapHocID", "Mã hồ sơ nhập học"),
    ),
)

# Phụ huynh tự cập nhật email (biểu mẫu không đăng nhập): mỗi lượt gửi một dòng — để kiểm tra,
# khôi phục email cũ, và xử lý lượt không khớp học sinh
CAP_NHAT_EMAIL = ListDef(
    name="CapNhat_EmailPHHS",
    title="Phụ huynh cập nhật email (nhật ký biểu mẫu)",
    fields=(
        Field("ThoiGian", "Thời gian"),
        Field("NamHoc", "Năm học"),
        Field("HoTen", "Họ tên HS (phụ huynh nhập)", required=True),
        Field("LopHoc", "Lớp"),
        Field("Email", "Email mới"),
        Field("EmailCu", "Email cũ"),
        Field("KetQua", "Kết quả"),
        Field("NhapHocID", "Mã hồ sơ nhập học"),
    ),
)

# Lịch sử sửa hồ sơ (2.34.0): mỗi lần lưu Data tuyển sinh / Hồ sơ nhập học ghi một dòng — trường nào
# đổi từ gì sang gì, ai đổi, lúc nào (chỉ Quản trị xem; khôi phục giá trị cũ được)
LICH_SU_HS = ListDef(
    name="LichSu_SuaHoSo",
    title="Lịch sử sửa hồ sơ (trường nào đổi từ gì sang gì)",
    fields=(
        Field("ThoiGian", "Thời gian"),
        Field("NguoiDung", "Người sửa"),
        Field("VaiTro", "Vai trò"),
        Field("DanhSach", "Danh sách"),
        Field("HoSoID", "Mã hồ sơ"),
        Field("HoTen", "Họ tên HS"),
        Field("HanhDong", "Hành động"),
        Field("SoTruong", "Số trường đổi"),
        Field("ThayDoi", "Thay đổi (JSON)", NOTE),
    ),
)

# list có file mẫu nhập Excel (nhật ký do app tự ghi, không nhập tay)
NHAP_DUOC = (TUYEN_SINH, NHAP_HOC, GIAY_TO, TAI_KHOAN, NOI_TRU_PHONG, NOI_TRU_DANH_GIA)
ALL_LISTS = NHAP_DUOC + (NHAT_KY, RUT_HO_SO, CAP_NHAT_EMAIL, LICH_SU_HS)


# Cột của Data_NhapHoc không có trong biểu mẫu VEMIS (chỉ dùng trong app / SharePoint)
NHAP_HOC_NGOAI_VEMIS = tuple(
    f.key for f in NHAP_HOC.fields
    if f.key in ("TuyenSinhID", "NamHoc", "TruongCu_Tinh", "TruongCu_PhuongXa", "TruongCu",
                 "Khoi", "PhanHe", "TinhTrangHS", "LopCu", "MaBHYT", "HoSoDaNop", "EmailCha",
                 "EmailMe", "NguoiGiamHo", "NamSinhNGH", "NgheNghiepNGH", "CanCuocNGH",
                 "DienThoaiNGH", "EmailNGH", "NgayVaoNoiTru")
    or f.group in (G_HOCTAP, G_KHANCAP, G_NGANHANG, G_MON, G_HOCPHI))
