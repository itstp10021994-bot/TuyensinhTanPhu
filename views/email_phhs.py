"""Email phụ huynh: biểu mẫu để phụ huynh tự cập nhật email (đường dẫn / QR), danh sách chưa cập
nhật theo lớp, ghép lượt gửi chưa khớp, khôi phục email cũ. Phân quyền trang "Email phụ huynh"."""
from tuyensinh import ui, ui_cap_nhat_email

ui.page_header("Email phụ huynh", f"Phụ huynh tự cập nhật email · năm học {ui.nam_hoc()}",
               eyebrow="Tuyển sinh")
with ui.section():
    ui_cap_nhat_email.quan_ly()
