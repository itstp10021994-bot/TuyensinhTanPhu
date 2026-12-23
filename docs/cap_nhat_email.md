# Cập nhật email phụ huynh (giáo viên chủ nhiệm nhập)

Thanh bên **Tuyển sinh → Email phụ huynh** (quyền "Email phụ huynh": vai trò Tuyển sinh và Giáo vụ
có sẵn; tài khoản khác Quản trị bật ở **Cài đặt → Tài khoản & phân quyền**).

## Gửi cho giáo viên chủ nhiệm

Chọn hạn nhận cập nhật → app tạo **đường dẫn + mã QR** (năm học đang chọn) → gửi cho các GVCN
(Zalo nhóm giáo viên, email…).

## Giáo viên chủ nhiệm nhập

1. Mở đường dẫn (không cần đăng nhập) → chọn **GVCN lớp** → bảng học sinh của lớp hiện ngay.
2. Bảng: **Họ và tên học sinh · Ngày sinh · Email phụ huynh**. Email đã có hiện sẵn để kiểm tra;
   gõ / sửa / dán cả cột từ Excel. Chọn lớp khác ở ô GVCN lớp nếu chủ nhiệm nhiều lớp.
3. **Lưu email** → ghi vào cột **Email SLL** của Data_NhapHoc (email sai định dạng thì báo, chưa
   lưu gì). Mỗi em được lưu ghi một dòng nhật ký `CapNhat_EmailPHHS` (email mới, email cũ, kết
   quả "Đã cập nhật (GVCN lớp …)"). Em đã có email mà GVCN lưu lại giữ nguyên cũng được tính là
   **đã cập nhật** (đã xác nhận năm nay).
4. Biểu mẫu luôn nền sáng, kể cả khi điện thoại / máy tính bật chế độ tối.

## Thống kê, danh sách, báo cáo (giữ nguyên)

- Số liệu: học sinh đang học, đã có email, chưa có email, lượt gửi chưa khớp.
- 4 tab: **Chưa cập nhật · Chưa có email · Đã cập nhật · Tất cả**, lọc theo lớp, xuất Excel.
- **Khôi phục email cũ** khi nhập nhầm; **Tải nhật ký cập nhật**.
- **Báo cáo → Nhập học → Cập nhật email phụ huynh**: trạng thái từng em, theo lớp, Excel 3 sheet.

## An toàn

Đường dẫn có chữ ký (khóa `COOKIE_SECRET`), quá hạn thì tự đóng. **Ai có đường dẫn đều xem được
họ tên và ngày sinh học sinh của mọi lớp** (không còn mã lớp) — chỉ gửi đường dẫn trong nhóm giáo
viên, đặt hạn ngắn, hết đợt thì để đường dẫn hết hạn. Nhật ký giữ email cũ để khôi phục.
