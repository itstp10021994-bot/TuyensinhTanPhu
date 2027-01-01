# Cập nhật email phụ huynh (giáo viên chủ nhiệm nhập)

Thanh bên **Tuyển sinh → Email phụ huynh** (quyền "Email phụ huynh": vai trò Tuyển sinh và Giáo vụ
có sẵn; tài khoản khác Quản trị bật ở **Cài đặt → Tài khoản & phân quyền**).

## Gửi cho giáo viên chủ nhiệm

Chọn hạn nhận cập nhật → app tạo **đường dẫn + mã QR** (năm học đang chọn) → gửi cho các GVCN
(Zalo nhóm giáo viên, email…).

## Giáo viên chủ nhiệm nhập (nhập mới 100%)

1. Mở đường dẫn (không cần đăng nhập) → chọn **GVCN lớp** → bảng học sinh của lớp hiện ngay.
2. Bảng: **Họ và tên học sinh · Ngày sinh · Email phụ huynh · Trạng thái**. Cột email **để trống**
   (không hiện email cũ trong hồ sơ) để GVCN nhập mới hoàn toàn; gõ hoặc dán cả cột từ Excel.
3. **Lưu email** → app kiểm tra từng email, kể cả **tên miền gõ nhầm** (gmial.com, gmail.con,
   yahoo.co, hotmial.com…) kèm gợi ý “có phải …@gmail.com?”. Còn email sai thì chưa lưu gì.
4. Lưu xong: email GVCN nhập **thay vào** cột Email SLL của hồ sơ; nhật ký `CapNhat_EmailPHHS` giữ
   email cũ. Mở lại lớp sẽ thấy đúng email mình đã nhập (trạng thái "✓ Đã nhập") để **sửa** hoặc
   **nhập bổ sung** em còn thiếu; chỉ dòng thay đổi được ghi. Ô để trống không xóa email đã lưu.

## So sánh email cũ – nhập mới

Trang Email phụ huynh → **So sánh email cũ – nhập mới** (theo lớp đang lọc):
**Khác email cũ** · **Trùng khớp** · **Mới (trước chưa có)** · **Chưa nhập**. Email cũ là email
trong hồ sơ **trước đợt** (lần nhập đầu tiên), không phải lần sửa trước đó. Xuất Excel có sheet
toàn bộ và sheet "Khác email cũ" để kiểm tra lại; Báo cáo → Cập nhật email phụ huynh có thêm sheet
"So_sanh_cu_moi".

## Thống kê, danh sách, báo cáo (giữ nguyên)

- Số liệu: học sinh đang học, đã có email, chưa có email, lượt gửi chưa khớp.
- 4 tab: **Chưa cập nhật · Chưa có email · Đã cập nhật · Tất cả**, lọc theo lớp, xuất Excel.
- **Khôi phục email cũ** khi nhập nhầm; **Tải nhật ký cập nhật**.
- **Báo cáo → Nhập học → Cập nhật email phụ huynh**: trạng thái từng em, theo lớp, Excel 3 sheet.

## An toàn

Đường dẫn có chữ ký (khóa `COOKIE_SECRET`), quá hạn thì tự đóng. Từ **2.30.0** có hai loại:

- **Riêng từng lớp (khuyên dùng):** tên lớp nằm trong mã đã ký — GVCN mở ra là đúng bảng học sinh
  lớp mình, không chọn / xem được lớp khác; sửa tên lớp trong đường dẫn làm chữ ký sai. Trang Email
  phụ huynh có bảng đường dẫn + QR từng lớp và nút tải danh sách đường dẫn (Excel).
- **Chung + mã PIN:** một đường dẫn cho mọi lớp, người mở phải nhập **mã PIN 6 số** (tính từ khóa
  bí mật, không lưu ở đâu) mới xem được danh sách lớp. Gửi PIN **riêng** (vd Zalo), không kèm đường
  dẫn. Sai quá 10 lần / 15 phút thì tạm khóa đường dẫn đó. Đường dẫn chung đã phát trước 2.30.0
  giờ cũng phải nhập PIN (xem PIN ở trang Email phụ huynh → *Chung + mã PIN*, cùng hạn).

Nhật ký giữ email cũ để khôi phục.
