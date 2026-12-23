# Phụ huynh tự cập nhật email

Thanh bên **Tuyển sinh → Email phụ huynh** (trang riêng, phân quyền "Email phụ huynh": vai trò
Tuyển sinh và Giáo vụ có sẵn; tài khoản khác Quản trị bật ở **Cài đặt → Tài khoản & phân
quyền**).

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

## Khi phụ huynh nhập sai

| Trường hợp | App xử lý |
|---|---|
| Sai họ tên / thiếu dấu / chọn nhầm lớp | Báo ngay "chưa tìm thấy học sinh…" để phụ huynh sửa và gửi lại; chắc đúng thì bấm **Vẫn gửi** → lượt gửi vào mục *chưa khớp*, nhân viên **ghép tay** vào đúng em |
| Hai em trùng tên cùng lớp | Không ghi đè em nào; nhân viên chọn đúng em rồi **Ghép** |
| Gõ nhầm email | Màn hình cảm ơn hiện lại email vừa lưu, bấm **Nhập sai? Sửa lại** để gửi lại (lượt sau ghi đè) |
| Ghi nhầm cho em khác / email sai đã lưu | Nhân viên mở **Khôi phục email cũ**, chọn lượt gửi → trả lại email trước đó |

Mọi thao tác đều ghi vào nhật ký `CapNhat_EmailPHHS` (kết quả, email cũ, người ghép / khôi phục).

## Xuất danh sách chưa cập nhật

- **Chưa cập nhật** (mặc định): phụ huynh chưa gửi biểu mẫu thành công năm học này — kể cả em
  đã có email cũ.
- **Chưa có email**: em đang học mà cột Email SLL còn trống.
- **Báo cáo → Nhập học → Cập nhật email phụ huynh**: trạng thái từng em (Đã cập nhật / Chưa cập
  nhật – có email cũ / Chưa cập nhật – chưa có email), số liệu, biểu đồ theo lớp, Excel 3 sheet.
- Lọc theo lớp → **Xuất Excel**: sheet danh sách (lớp, họ tên, SĐT liên lạc, email hiện có) và
  sheet đếm theo lớp để giáo viên chủ nhiệm nhắc phụ huynh.
- **Tải nhật ký cập nhật**: toàn bộ lượt gửi kèm email cũ — dùng để kiểm tra / khôi phục nếu có
  người nhập nhầm.

## An toàn

Đường dẫn có chữ ký (khóa `COOKIE_SECRET`), quá hạn thì tự đóng. Biểu mẫu chỉ ghi email, không
hiện dữ liệu học sinh; có chống gửi dồn và ô bẫy máy gửi tự động. Ai biết đúng họ tên + lớp có thể
gửi email cho em đó — nhật ký giữ email cũ để khôi phục.
