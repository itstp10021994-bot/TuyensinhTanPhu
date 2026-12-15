# Nguồn "Sự kiện tuyển sinh": form phụ huynh tự điền → Data_TuyenSinh

Tại ngày hội / buổi tư vấn, phụ huynh quét mã QR, điền **Microsoft Forms**. Một flow
**Power Automate** tự tạo liên hệ mới trong list **Data_TuyenSinh** với Nguồn = *Sự kiện tuyển
sinh*. App hiện ngay ở **Data tuyển sinh** (thông báo "N liên hệ mới… chưa được tư vấn" + bộ lọc
Nguồn / Sự kiện), bộ phận Tuyển sinh gọi lại và cập nhật như liên hệ bình thường.

```
Phụ huynh (QR) ─► Microsoft Forms ─► Flow "SuKien-Form → Data_TuyenSinh" ─► SharePoint ─► App
```

Không cần mở quyền gì thêm cho app: flow chạy bằng tài khoản Microsoft 365 của trường.

---

## Bước 0 — Chuẩn bị list (làm 1 lần, ~2 phút)

1. App → **Cài đặt & đồng bộ → Kết nối SharePoint → 2. Tạo list / thêm cột còn thiếu** → bấm nút
   tạo / cập nhật. List Data_TuyenSinh có thêm cột **Sự kiện tuyển sinh** (tên sự kiện).
2. SharePoint → list **Data_TuyenSinh** → **Cài đặt list** → cột **Nguồn** → thêm lựa chọn
   **Sự kiện tuyển sinh** (gõ đúng chữ này) → **OK**.
   - Nếu năm học tuyển sinh (vd `2027-2028`) chưa có trong cột **Nam hoc**, thêm luôn lựa chọn đó.

## Bước 1 — Tạo form mẫu (Microsoft Forms, ~10 phút)

<https://forms.office.com> → **Biểu mẫu mới** → tên ví dụ *"Đăng ký tư vấn tuyển sinh — Trường
TH, THCS & THPT Tân Phú"*. Thêm các câu hỏi theo đúng thứ tự (đáp án lựa chọn gõ **đúng** như cột
"Giá trị" — flow chép nguyên văn vào SharePoint):

| # | Câu hỏi | Loại | Bắt buộc | Giá trị / ghi chú |
|---|---|---|---|---|
| 1 | Họ và tên học sinh | Văn bản | ✔ | |
| 2 | Ngày sinh của học sinh | Ngày | | |
| 3 | Giới tính | Lựa chọn | | `Nam`, `Nữ` |
| 4 | Đăng ký vào khối (lớp) | Lựa chọn (danh sách thả xuống) | ✔ | `1` … `12` (chỉ ghi số) |
| 5 | Chương trình quan tâm | Lựa chọn | | `IEP`, `ESL`, `Chưa rõ` |
| 6 | Chế độ mong muốn | Lựa chọn | | `Nội trú`, `Bán trú`, `Ngoại trú` |
| 7 | Trường học sinh đang học | Văn bản | | |
| 8 | Họ tên phụ huynh | Văn bản | ✔ | |
| 9 | Số điện thoại phụ huynh | Văn bản | ✔ | Để **Văn bản** (kiểu Số làm mất số 0 đầu) |
| 10 | Phụ huynh cần tư vấn thêm điều gì? | Văn bản dài | | |
| 11 | Đồng ý để nhà trường liên hệ tư vấn | Lựa chọn | ✔ | `Đồng ý` |

- **Cài đặt** (⋯ → Cài đặt): *Bất kỳ ai cũng có thể trả lời*; bỏ *Ghi lại tên*.
- **Thu thập phản hồi → QR code** → tải ảnh QR in lên standee / màn hình tại sự kiện.
- Mỗi sự kiện có thể dùng chung một form; tên sự kiện đặt trong flow (bước 2, cột *Sự kiện
  tuyển sinh*). Sự kiện mới → sửa giá trị đó (hoặc **Sao chép** cả form + flow).

## Bước 2 — Tạo flow tự ghi vào Data_TuyenSinh (~10 phút)

<https://make.powerautomate.com> → **+ Tạo** → **Luồng đám mây tự động** → tên
`SuKien-Form → Data_TuyenSinh` → trigger **When a new response is submitted** (Microsoft Forms)
→ **Tạo**.

1. Trigger: **Form Id** = form vừa tạo.
2. **+ Bước mới** → **Get response details** (Microsoft Forms): Form Id = form đó,
   Response Id = *List of response notifications Response Id* (Power Automate tự bọc
   **Apply to each** — để nguyên).
3. **+ Bước mới** → **Create item** (SharePoint):
   - **Site Address**: site SharePoint của app (site có list Data_TuyenSinh).
   - **List Name**: `Data_TuyenSinh`.
   - Điền các cột (bấm vào ô → *Nội dung động* chọn câu trả lời, hoặc *Biểu thức* / gõ chữ):

| Cột SharePoint | Giá trị |
|---|---|
| Title | (1) Họ và tên học sinh |
| Họ tên HS | (1) Họ và tên học sinh |
| Nam hoc | gõ `2027-2028` (**Enter custom value**) — năm học đang tuyển, đổi mỗi năm |
| Ngày liên hệ | Biểu thức `formatDateTime(convertFromUtc(utcNow(),'SE Asia Standard Time'),'yyyy-MM-dd')` |
| SĐT | (9) Số điện thoại phụ huynh |
| Nguồn | gõ `Sự kiện tuyển sinh` (**Enter custom value**) |
| Sự kiện tuyển sinh | gõ tên sự kiện, vd `Ngày hội tư vấn 14/12/2026` |
| Tài khoản FB | (8) Họ tên phụ huynh |
| Bước | gõ `Tư vấn` (**Enter custom value**) |
| Ngày sinh | Biểu thức `if(empty(outputs('Get_response_details')?['body/<mã câu 2>']), null, outputs('Get_response_details')?['body/<mã câu 2>'])` — hoặc để trống nếu không bắt buộc ngày sinh |
| Khối | (4) Đăng ký vào khối |
| Phân hệ | (5) Chương trình quan tâm (đáp án `Chưa rõ` để nguyên, Tuyển sinh sửa sau) |
| Giới tính | (3) Giới tính |
| Chế độ | (6) Chế độ mong muốn |
| Trường cũ | (7) Trường học sinh đang học |
| Nội dung đã trao đổi | `Phụ huynh hỏi (form sự kiện): ` + (10) |

   Để **trống** cột *Tình trạng* (Tình trạng tư vấn): app dựa vào cột này để biết liên hệ nào
   **chưa được tư vấn**.
4. **Lưu** → bấm **Kiểm tra** → điền thử form một lần → mở app → **Data tuyển sinh**: thấy thông
   báo *"1 liên hệ mới phụ huynh đăng ký qua form Sự kiện tuyển sinh…"*. Xóa liên hệ thử.

> Muốn chỉ nhận phụ huynh đã đồng ý liên hệ: thêm **Condition** trước *Create item*:
> câu (11) *is equal to* `Đồng ý`.

## Bước 3 — Dùng trong app

- **Data tuyển sinh** hiện thông báo số liên hệ từ form **chưa được tư vấn** (bước *Tư vấn*,
  chưa ghi *Tình trạng tư vấn*) và số em **trùng SĐT** với liên hệ đã có cùng năm học → bấm
  **Xem danh sách** để lọc đúng nguồn *Sự kiện tuyển sinh*.
- **Bộ lọc** có thêm **Nguồn** và **Sự kiện tuyển sinh** (lọc theo từng ngày hội).
- Gọi tư vấn xong: mở hồ sơ, chọn **Tình trạng tư vấn**, ghi nội dung → em không còn trong
  thông báo "chưa được tư vấn".
- Phụ huynh đã là liên hệ cũ (trùng SĐT): mở cả hai, giữ bản đầy đủ, xóa bản thừa (chỉ Quản trị
  được xóa).
- **Báo cáo** theo nguồn tự có thêm dòng *Sự kiện tuyển sinh*.

## Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| Flow lỗi *"… is not a valid choice"* ở Nguồn / Nam hoc / Bước | Thêm lựa chọn đó vào cột trên SharePoint (Bước 0), hoặc bật *Cho phép giá trị điền thêm* của cột |
| Flow lỗi ở Ngày sinh khi phụ huynh bỏ trống | Dùng biểu thức `if(empty(...), null, ...)` như bảng trên |
| App chưa thấy liên hệ mới | App tự đọc lại sau tối đa 10 phút, hoặc bấm ⟳ trên thanh menu |
| Cột *Sự kiện tuyển sinh* không có trong Create item | Làm Bước 0.1, rồi mở lại bước Create item trong flow |

Dữ liệu phụ huynh chỉ đi Forms → SharePoint của trường; không gửi ra dịch vụ ngoài.
