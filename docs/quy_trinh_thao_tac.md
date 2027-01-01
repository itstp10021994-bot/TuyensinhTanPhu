# Quy trình thao tác & quy tắc nghiệp vụ (2.29.0)

Tài liệu cho nhân viên tuyển sinh / giáo vụ và người bảo trì app: luồng thao tác thường ngày,
số lần bấm, quy tắc xử lý khi ghi hàng loạt, trạng thái màn hình và kiểm thử.

## 1. Luồng chính

```
Liên hệ (Data tuyển sinh) ─► Tư vấn ─► Nộp hồ sơ ─► Nhập học ─► Hồ sơ nhập học
                                  │           │            │        (xếp lớp, thu giấy tờ,
                                  └───────────┴────────────┴─► Rút hồ sơ (cần lý do)   học phí, xe, nội trú)
```

| Việc thường ngày | Cách làm nhanh nhất | Số lần bấm |
|---|---|---|
| Thêm liên hệ | **Alt+N** (hoặc nút Thêm liên hệ) → nhập → *Lưu và thêm tiếp* | 1 + nhập |
| Tìm học sinh | **Ctrl/⌘+K** hoặc **/** → gõ (có dấu / không dấu) | 0 chuột |
| Tư vấn → Nộp hồ sơ | nút **Nộp hồ sơ** trên thẻ (có **Hoàn tác**) | 1 |
| Nộp hồ sơ → Nhập học | nút **Nhập học** trên thẻ → Xác nhận | 2 |
| Chuyển bước nhiều em | Bảng → tick → Chuyển bước | 3 + tick |
| Xếp lớp một em | nút **Xếp lớp** trên thẻ chưa có lớp → chọn → Lưu | 3 |
| Xếp lớp cả nhóm | Bảng → tick → Xếp lớp → chọn / gõ lớp → Xếp | 3 + tick |
| Thu cùng giấy tờ cho nhiều em | Bảng → tick → Thu giấy tờ → chọn giấy tờ → Ghi nhận | 3 + tick |
| Nhắc em quá hạn bổ sung | Tổng quan → *Cần xử lý* → **Quá hạn bổ sung giấy tờ** → mở sẵn danh sách | 1 |

**Menu** (theo hành trình): Tổng quan · **Tuyển sinh** (Data tuyển sinh, Sự kiện tuyển sinh) ·
**Học sinh** (Hồ sơ nhập học, Email phụ huynh, Nội trú) · **Phân tích** (Báo cáo, Xu hướng) ·
**Hệ thống** (Giấy tờ cần thu, Cài đặt & đồng bộ).

**Tổng quan** bắt đầu bằng *Việc cần làm* — mỗi việc một ô, bấm *Xem danh sách* mở trang đích đã
lọc đúng (dòng *Đang lọc … · Bỏ lọc*):

| Ô | Quy tắc (`services`) | Mở |
|---|---|---|
| Quá hạn bổ sung giấy tờ | `tinh_trang_bo_sung` = Quá hạn | Hồ sơ nhập học, lọc Giấy tờ |
| Sắp đến hạn bổ sung | hạn trong `SAP_HAN_NGAY` (3) ngày | Hồ sơ nhập học, lọc Giấy tờ |
| Tư vấn chậm | `tu_van_cham`: bước Tư vấn, liên hệ quá `TU_VAN_CHAM_NGAY` (14) ngày | Data tuyển sinh |
| Hồ sơ thiếu thông tin | `ho_so_thieu_tin`: hoàn thiện < 100% | Hồ sơ nhập học |

## 2. Quy tắc xử lý

**Tìm kiếm** (mọi ô tìm): gõ có dấu → tìm đúng cụm đã gõ; gõ không dấu → khớp *đầu chữ*, không cần
thứ tự ("nguy va" ra Nguyễn Văn; "an" không ra Trần); dãy số (SĐT, mã) khớp cả ở giữa.

**Kiểm tra trùng** (chỉ cảnh báo, người dùng vẫn được *Vẫn lưu*):
- Liên hệ: cùng năm học + cùng SĐT + cùng họ tên (chuẩn Unicode, gộp khoảng trắng, giữ dấu).
- Hồ sơ nhập học thêm mới: cùng năm học + (cùng họ tên + ngày sinh, hoặc cùng mã học sinh).
- Khác dấu (An / Ân) là hai em khác nhau.

**Ghi hàng loạt** (chuyển bước, xếp lớp, thu giấy tờ) — mỗi em đi qua đúng hàm nghiệp vụ như làm lẻ:
- Bỏ qua em đã ở đúng trạng thái đích (báo trước số em bỏ qua).
- Mất kết nối giữa chừng: báo *đã ghi x/y em*; bấm lại chỉ ghi nốt các em còn lại (không trùng).
- Chuyển bước hàng loạt đọc list hồ sơ nhập học **một lần** cho cả lượt (trước đây mỗi em một lần).
- Rút hồ sơ không làm hàng loạt (cần lý do từng em).

**Thu giấy tờ hàng loạt — chỉ thêm, không xóa**: giấy tờ / bản gốc-sao đã có giữ nguyên; giấy tờ vừa
nhận được bỏ khỏi *Cần bổ sung*; *Đã thu đủ* vẫn do nhân viên xác nhận; ngày nộp, người nhận hồ sơ chỉ
điền khi đang trống.

**Hoàn tác chuyển bước nhanh**: chỉ cho Tư vấn → Nộp hồ sơ (không tạo bản ghi khác); trả lại bước và
người nhận hồ sơ cũ; từ chối nếu em đó đã được chuyển sang bước khác. Nhập học không hoàn tác (đã tạo
hồ sơ nhập học) nên luôn có bước xác nhận.

**Hạn bổ sung giấy tờ**: còn thiếu và đã qua hạn → *Quá hạn*; hạn trong 3 ngày tới → *Sắp đến hạn*;
còn thiếu mà chưa có hạn / hạn còn xa → *Còn thiếu*. Bộ lọc **Giấy tờ** ở Hồ sơ nhập học dùng đúng
quy tắc này.

## 3. Trạng thái màn hình

| Trạng thái | Cách hiện |
|---|---|
| Loading | "Đang tải dữ liệu từ SharePoint…", "Đang lưu…", "Đang chuyển / xếp / ghi nhận N em…" |
| Empty | biểu tượng + tiêu đề + việc nên làm; phân biệt *chưa có dữ liệu* và *không khớp bộ lọc* |
| Error | lỗi dễ hiểu (mất mạng, flow chậm, thiếu list, quyền) + Chi tiết kỹ thuật cho quản trị + Thử lại |
| Success | thông báo nổi (toast); chuyển bước nhanh có thanh **Hoàn tác** ở đáy màn hình |

## 4. Kiến trúc

- Giao diện: `views/*.py`, `tuyensinh/ui*.py`, `static/styles/*.css` (token ở `tokens.css`).
- Nghiệp vụ: `tuyensinh/services.py` (tìm kiếm, trùng, chuyển bước, xếp lớp, giấy tờ, hạn bổ sung).
- Dữ liệu: `tuyensinh/storage/` (SharePoint qua Power Automate; SQLite khi chạy thử).
- Phân quyền: theo trang (`tai_khoan.py`) + quyền xóa theo vai trò (`ui.XOA_TS`, `ui.XOA_NH`).

## 5. Kiểm thử

`python -m pytest -q` — unit test nghiệp vụ + `tests/test_giao_dien.py` chạy thật app (Streamlit
AppTest, dữ liệu giả, không gọi mạng): mọi trang không lỗi, Tổng quan nhắc quá hạn và mở đúng bộ lọc,
tìm không dấu, chuyển bước nhanh + Hoàn tác, biểu mẫu công khai với mã hỏng, trang Xu hướng khi mất mạng.
