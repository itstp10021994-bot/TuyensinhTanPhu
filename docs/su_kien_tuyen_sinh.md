# Nguồn "Sự kiện tuyển sinh": biểu mẫu phụ huynh tự điền → Data_TuyenSinh

Nhân sự tuyển sinh gõ **tên sự kiện** trong app → app tạo **đường dẫn + mã QR** biểu mẫu →
phụ huynh quét QR, điền **Phiếu đăng ký tham gia sự kiện** trên điện thoại → app ghi **thẳng**
một liên hệ vào list **Data_TuyenSinh**:

| Cột | Giá trị |
|---|---|
| Nguồn | `Sự kiện tuyển sinh` |
| Chi tiết sự kiện | tên sự kiện nhân sự đã gõ |
| Bước | `Tư vấn` |
| Nam hoc | năm học chọn khi tạo biểu mẫu |
| Ngày liên hệ | ngày phụ huynh gửi |
| Tài khoản FB (tên liên hệ), SĐT | họ tên, số điện thoại phụ huynh điền |
| Khối | **khối lớp đang học** phụ huynh chọn (khối 6–12) |
| Họ tên HS | họ và tên học sinh phụ huynh điền |
| Trường cũ · Tỉnh · Phường/Xã | **trường đang theo học** (bắt buộc) — chọn Tỉnh/Thành phố → Phường/Xã → Tên trường từ danh mục của app (địa giới mới sau sáp nhập, chỉ THCS / THPT / liên cấp); ghi cả 3 cột `TruongCu`, `TruongCu_Tinh`, `TruongCu_PhuongXa`. Không thấy trường: chọn "Trường khác" rồi ghi tên |
| Nội dung đã trao đổi | `Xác nhận tham gia sự kiện: Có / Không`, `Tên Facebook: …`, `Link Facebook: …` (2 ô Facebook không bắt buộc) |

Phụ huynh phải tick **"Tôi đồng ý nhận liên hệ hướng dẫn tham gia sự kiện từ Trường Tân Phú"**
mới gửi được. Trang Sự kiện tuyển sinh đếm số phụ huynh **xác nhận tham gia** theo từng sự kiện.
| Người cập nhật | `PHHS (biểu mẫu sự kiện)` |

Không cần Microsoft Forms hay tạo flow riêng: app ghi qua flow `TuyenSinh-API` đang dùng.

## Làm một lần

1. App → **Cài đặt & đồng bộ → Kết nối SharePoint → 2. Tạo list / thêm cột còn thiếu** → bấm nút
   tạo / cập nhật: list Data_TuyenSinh có thêm cột **Chi tiết sự kiện**.
2. SharePoint → list **Data_TuyenSinh** → **Cài đặt list** → cột **Nguồn** → thêm lựa chọn
   **Sự kiện tuyển sinh** (hoặc bật *Cho phép giá trị điền thêm*). Năm học tuyển sinh chưa có
   trong cột **Nam hoc** thì thêm luôn.
3. App trên Streamlit Cloud phải để **Public** (Manage app → Settings → Sharing) để phụ huynh mở
   được đường dẫn — trang nội bộ vẫn bắt đăng nhập như cũ.

## Mỗi sự kiện

1. Thanh bên **Tuyển sinh → Sự kiện tuyển sinh** → nhập **Tên sự kiện** (vd `Ngày hội tư vấn 14/12/2026`),
   chọn **Năm học tuyển sinh**, **Nhận đăng ký đến hết ngày**.
2. App hiện mã QR + đường dẫn: **Tải mã QR** để in standee / chiếu màn hình, hoặc gửi đường dẫn
   qua Zalo / Facebook. **Mở thử biểu mẫu** để xem trước.
3. Cùng tên + năm học + hạn thì đường dẫn luôn giống nhau (không cần lưu). Hết hạn thì biểu mẫu tự
   đóng ("đã hết hạn nhận đăng ký").
4. Bảng **Các sự kiện**: số đăng ký, chưa tư vấn, nộp hồ sơ, nhập học theo từng sự kiện; chọn
   sự kiện → **Mở trong Data tuyển sinh** để xem danh sách phụ huynh.
5. Tài khoản vai trò Tuyển sinh có sẵn trang này; tài khoản khác: Quản trị thêm quyền
   *Sự kiện tuyển sinh* ở **Cài đặt → Tài khoản & phân quyền**.

## Bản in (PDF)

Ở trang Sự kiện tuyển sinh, sau khi nhập tên sự kiện:

- **Phiếu thông tin (4 phiếu / A4)** — A4 ngang, cắt làm 4 theo đường chấm. Đầu phiếu là **QR
  biểu mẫu của sự kiện** (phụ huynh quét để tự điền online), dưới tiêu đề là tên sự kiện; phụ
  huynh không quét thì viết tay họ tên HS, SĐT, lớp đăng ký.
- **Poster để bàn A4** — A4 dọc cho kệ mica để bàn: "Đăng ký tư vấn tại đây", tên sự kiện, QR
  lớn, 3 bước, hotline (`TRUONG_DIEN_THOAI` trong Secrets, mặc định 0911 97 71 71).
- In màu, chọn **Thực tế / 100%** (không "Vừa trang") để QR đúng kích thước.

## Phiếu viết tay

Mở **Nhập phiếu giấy (phụ huynh viết tay)** ngay dưới nút bản in → gõ mỗi phiếu một dòng (họ tên
HS, SĐT, lớp) hoặc dán nhiều dòng từ Excel → **Lưu vào Data tuyển sinh**. App kiểm tra hết các
dòng trước (SĐT 10 số, có lớp) rồi mới lưu; trùng họ tên + SĐT thì ghi thêm vào liên hệ cũ.

> Đọc chữ viết tay bằng camera điện thoại (không gõ) cần dịch vụ AI nhận dạng ảnh (có phí theo
> lượt, dữ liệu phụ huynh gửi ra ngoài) — chưa bật. Cách không tốn gì: mời phụ huynh quét QR
> trên phiếu để tự điền.

## Sau sự kiện

- **Data tuyển sinh** hiện thông báo *"N liên hệ mới phụ huynh đăng ký qua biểu mẫu Sự kiện tuyển
  sinh chưa được tư vấn"* → **Xem danh sách** (lọc Nguồn = Sự kiện tuyển sinh). **Bộ lọc** có thêm
  **Nguồn** và **Chi tiết sự kiện**.
- Gọi tư vấn xong: chọn **Tình trạng tư vấn** → em ra khỏi thông báo.
- Phụ huynh đã có trong Data tuyển sinh (trùng họ tên + SĐT cùng năm học): app **không tạo bản
  trùng**, chỉ ghi thêm vào *Nội dung đã trao đổi* "dd/mm/yyyy đăng ký lại tại sự kiện …".

## An toàn

- Đường dẫn chứa mã **đã ký** (khóa `COOKIE_SECRET` trong Secrets): sửa tên sự kiện / hạn trên
  đường dẫn thì biểu mẫu không mở. Đổi `COOKIE_SECRET` làm mọi đường dẫn cũ hết hiệu lực.
- Biểu mẫu chỉ **ghi thêm** liên hệ, không hiện bất kỳ dữ liệu nào của trường cho phụ huynh.
- Chống gửi dồn: tối đa 40 lượt / phút mỗi sự kiện, 10 lượt mỗi trình duyệt; có ô bẫy chặn máy
  gửi tự động; kiểm tra SĐT 10 số và ô bắt buộc.
