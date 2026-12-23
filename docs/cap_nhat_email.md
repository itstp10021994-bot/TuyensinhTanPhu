# Cập nhật email phụ huynh (giáo viên chủ nhiệm nhập)

Thanh bên **Tuyển sinh → Email phụ huynh** (quyền "Email phụ huynh": vai trò Tuyển sinh và Giáo vụ
có sẵn; tài khoản khác Quản trị bật ở **Cài đặt → Tài khoản & phân quyền**).

## Gửi cho giáo viên chủ nhiệm

1. Chọn hạn nhận cập nhật → app tạo **đường dẫn + mã QR** (năm học đang chọn).
2. Mở **Mã lớp gửi giáo viên chủ nhiệm** → mỗi lớp một **mã 6 số** (cố định theo năm học) →
   **Tải bảng mã lớp (Excel)** (có sẵn cột đường dẫn).
3. Gửi riêng cho từng GVCN: đường dẫn + mã lớp của lớp mình.

## Giáo viên chủ nhiệm nhập

1. Mở đường dẫn (không cần đăng nhập) → chọn **GVCN lớp**, ghi **họ tên GVCN**, nhập **mã lớp**
   → **Mở danh sách lớp**. Sai mã 8 lần trong 10 phút thì lớp tạm khóa.
2. Bảng học sinh của lớp: **STT · Họ và tên · Ngày sinh · Email phụ huynh**. Email đã có sẵn hiện
   lên để kiểm tra; gõ / sửa / dán cả cột từ Excel.
3. **Lưu email** → ghi vào cột **Email SLL** của Data_NhapHoc (email sai định dạng thì báo, chưa
   lưu gì). Lưu lại nhiều lần được; **Đổi lớp** nếu chủ nhiệm nhiều lớp.
4. Mỗi em được lưu ghi một dòng nhật ký `CapNhat_EmailPHHS` (email mới, email cũ, kết quả
   "Đã cập nhật (GVCN: họ tên)"). Em đã có email mà GVCN lưu lại giữ nguyên cũng được tính là
   **đã cập nhật** (đã xác nhận năm nay).

## Thống kê, danh sách, báo cáo (giữ nguyên)

- Số liệu: học sinh đang học, đã có email, chưa có email, lượt gửi chưa khớp.
- 4 tab: **Chưa cập nhật · Chưa có email · Đã cập nhật · Tất cả**, lọc theo lớp, xuất Excel.
- **Khôi phục email cũ** khi nhập nhầm; **Tải nhật ký cập nhật**.
- **Báo cáo → Nhập học → Cập nhật email phụ huynh**: trạng thái từng em, theo lớp, Excel 3 sheet.

## An toàn

Đường dẫn có chữ ký (khóa `COOKIE_SECRET`), quá hạn thì tự đóng. Danh sách học sinh (họ tên,
ngày sinh) chỉ mở khi đúng **mã lớp** — chỉ gửi mã cho GVCN lớp đó. Đổi `COOKIE_SECRET` thì mọi
đường dẫn và mã lớp đổi theo.
