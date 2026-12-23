# Phụ huynh tự cập nhật email

**Hồ sơ nhập học → Công cụ → Phụ huynh cập nhật email**

1. Chọn hạn nhận cập nhật → app tạo **đường dẫn + mã QR** cho năm học đang chọn. Gửi đường dẫn vào
   Zalo / nhóm lớp hoặc in QR.
2. Phụ huynh mở trên điện thoại (không cần đăng nhập), nhập **Họ và tên học sinh**, chọn **Lớp**
   (danh sách lớp đang học của năm), nhập **Email** → Gửi.
3. App tìm hồ sơ nhập học **đang học** đúng họ tên (không phân biệt hoa thường, khoảng trắng
   thừa; phải đúng dấu) + đúng lớp → ghi vào cột **Email SLL** của Data_NhapHoc. Trang Hồ sơ nhập
   học thấy ngay.
4. Mỗi lượt gửi ghi một dòng vào list **CapNhat_EmailPHHS** (app tự tạo lần đầu): thời gian, tên
   phụ huynh nhập, lớp, email mới, **email cũ**, kết quả.
   - *Không tìm thấy HS* (sai tên) / *Trùng tên, chưa ghi* (2 em cùng tên cùng lớp): **không ghi
     đè** hồ sơ, hiện ở mục "lượt gửi chưa khớp" để nhân viên nhập tay vào hồ sơ.
   - Phụ huynh luôn thấy cùng một lời cảm ơn (không lộ học sinh nào có / không có trong danh sách).

## Xuất danh sách chưa cập nhật

- **Chưa có email**: em đang học mà cột Email SLL còn trống.
- **Chưa gửi biểu mẫu**: em chưa có lượt gửi thành công trong năm học (kể cả em đã có email cũ).
- Lọc theo lớp → **Xuất Excel**: sheet danh sách (lớp, họ tên, SĐT liên lạc, email hiện có) và
  sheet đếm theo lớp để giáo viên chủ nhiệm nhắc phụ huynh.
- **Tải nhật ký cập nhật**: toàn bộ lượt gửi kèm email cũ — dùng để kiểm tra / khôi phục nếu có
  người nhập nhầm.

## An toàn

Đường dẫn có chữ ký (khóa `COOKIE_SECRET`), quá hạn thì tự đóng. Biểu mẫu chỉ ghi email, không
hiện dữ liệu học sinh; có chống gửi dồn và ô bẫy máy gửi tự động. Ai biết đúng họ tên + lớp có thể
gửi email cho em đó — nhật ký giữ email cũ để khôi phục.
