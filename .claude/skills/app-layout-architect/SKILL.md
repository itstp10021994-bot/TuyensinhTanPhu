---
name: app-layout-architect
description: Quy trình 6 bước (Giao diện · Bố cục · Trải nghiệm · Nghiệp vụ · Kiến trúc · Kiểm thử) để phát triển / cải tiến app Quản lý tuyển sinh Trường Tân Phú (Streamlit + SharePoint) theo tư duy Product Design, UX Architecture, Software Architecture và Business Analysis. Dùng khi được yêu cầu "phát triển ứng dụng", "làm tiếp các bước", "tối ưu giao diện / bố cục / thao tác", "giảm số lần bấm", "xử lý hàng loạt", "kiểm tra trùng", "trạng thái Loading / Empty / Error / Success", "phân quyền", "kiểm thử toàn app", hoặc khi người dùng dán lại yêu cầu 6 bước.
---

# App Layout Architect — quy trình 6 bước cho app Tuyển sinh Tân Phú

Làm trọn cả 6 bước, không dừng hỏi giữa chừng (người dùng không thích câu hỏi làm rõ: tự chọn
mặc định hợp lý và giải thích). Trả lời bằng tiếng Việt. Kết thúc bằng báo cáo chi tiết theo đúng 6 mục.

## 0. Trước khi viết code — phân tích

1. Đọc code thật của luồng liên quan (`views/*.py`, `tuyensinh/services.py`, `tuyensinh/ui.py`).
2. Đếm số lần bấm của việc thường ngày hiện tại; tìm chỗ vướng (làm từng em, phải mở menu ⋯, tìm
   phải gõ có dấu, không có nhắc việc…). Ưu tiên việc tốn thao tác nhất.
3. Đọc hàm nghiệp vụ mà thay đổi sẽ gọi tới: nó ghi những cột nào, có tạo bản ghi khác không
   (vd `set_trang_thai` sang Nhập học tạo hồ sơ nhập học), có an toàn khi gọi lại không.
4. Xem `docs/quy_trinh_thao_tac.md` (luồng + quy tắc đã có) — không làm lại việc đã xong.

## Ràng buộc bắt buộc (không vi phạm)

- Không xóa chức năng, không đổi phép tính / quy tắc nghiệp vụ, không đổi schema SharePoint khi
  chưa được đồng ý. Thêm mới phải đi qua đúng hàm nghiệp vụ cũ (vd mỗi em qua `cap_nhat_nhap_hoc`).
- Không thay dữ liệu thật bằng dữ liệu giả; không commit file dữ liệu học sinh
  (`*chuan_hoa*.xlsx`, `data_tuyensinh*.xlsx`, file tải lên). Ảnh / video chỉ dùng dữ liệu giả.
- Không lộ bí mật; mật khẩu chỉ lưu dạng băm; không ghi tên model vào commit / code.
- Không thêm thư viện khi chưa cần.
- Cảnh báo trùng chỉ **cảnh báo** — luôn có "Vẫn lưu".

## 1. Giao diện — design system đồng nhất

- Màu / chữ / bo góc / chuyển động chỉ lấy từ token: `static/styles/tokens.css` (sáng — Light
  Glassmorphism xanh da trời), `tokens_dark.css` (tối — "Neon glass" xanh ngọc → tím, **mặc định**),
  `ui.TOKENS` (Python), `.streamlit/config.toml`. Không viết cứng mã màu trong view.
- CSS chung ở `app.css`, riêng tông tối ở `dark.css`. Chữ tiêu đề Be Vietnam Pro, nội dung Inter.
- Chữ ≥ 12px; tương phản ≥ 4.5:1 ở cả hai tông (đo bằng ảnh chụp, không đoán). Nút chính dải màu:
  tối chữ `--on-grad`, sáng dải đậm chữ trắng.
- Biểu mẫu công khai (`?dk=`, `?em=`) luôn nền sáng, CSS riêng trong `ui_su_kien.py` /
  `ui_cap_nhat_email.py`.

## 2. Bố cục — Sidebar · Topbar · Dashboard · Data Table · Form · Detail Panel

- Menu ngang trên cùng (`st.navigation(position="top")`, nhóm theo nghiệp vụ `app.py` `_NHOM`, mỗi nhóm thả xuống) — không còn thanh bên; bên phải thanh trên = năm học + người dùng + đổi tông + tải lại.
- Trang danh sách: tiêu đề (`ui.page_header`) → thanh phân đoạn có số đếm → ô tìm + Bộ lọc (popover)
  + Thẻ / Bảng → danh sách (`ui.card_list`) hoặc bảng chọn nhiều (`ui.bang_chon`).
- Thẻ: thao tác thường dùng đặt **ngay trên thẻ** (key `nhanh_*`), thao tác hiếm / nguy hiểm trong ⋯.
- Bảng: tick nhiều dòng → thanh hành động (Xuất, Chuyển bước, Xếp lớp, Thu giấy tờ…) dạng popover.
- Phím tắt: `Alt+N` thêm mới (`shortcut=` của `st.button`), `Ctrl/⌘+K` hoặc `/` vào ô tìm
  (`ui.phim_tat_tim`; ô tìm phải có nhãn bắt đầu bằng "Tìm").
- Dashboard (Tổng quan) mục "Cần xử lý": mỗi việc tồn đọng có số + đường dẫn mở **sẵn bộ lọc**
  (`ui.page_link(..., query_params=...)`, trang đích đọc `qp` theo danh sách cho phép rồi xóa).

## 3. Trải nghiệm — User Flow & trạng thái

- Tìm kiếm: luôn dùng `services.khop_tim` (cột) / `khop_chuoi` / `loc_bang` — có dấu: đúng cụm;
  không dấu: khớp đầu chữ, không cần thứ tự; số khớp ở giữa.
- Hàng loạt: báo trước số em bỏ qua; spinner "Đang … N em…"; toast kết quả; lỗi giữa chừng giữ
  thông báo sau rerun (`S["..._loi"]`).
- Thao tác một chạm có thể đảo ngược → thanh **Hoàn tác** nổi đáy màn hình; thao tác tạo bản ghi
  khác (Nhập học) → bước xác nhận, không hoàn tác.
- Đủ 4 trạng thái: Loading (`st.spinner`), Empty (`ui.empty_state`, phân biệt chưa có dữ liệu /
  không khớp lọc), Error (`ui.error_state`, lỗi thân thiện + Thử lại), Success (`st.toast`).
- Điện thoại: vùng chạm ≥ 44px, ô nhập 16px, lề 16px.

## 4. Nghiệp vụ — quy tắc & ngoại lệ

- Logic nằm trong `tuyensinh/services.py`, view chỉ gọi. Mẫu hàm hàng loạt:
  bỏ qua em đã ở trạng thái đích → ghi từng em qua hàm nghiệp vụ cũ → lỗi thì
  `raise LoiGiuaChung(xong, tong, loi)` → bấm lại chỉ làm nốt. Đọc list nhiều lần → bọc
  `NhoDanhSach(storage)`.
- Ô trống từ pandas: dùng `services._empty` (NaT / NaN) — không dùng `if not v`.
- So trùng giữ dấu (`_chuan_ten`: NFC + gộp khoảng trắng); chỉ bỏ dấu khi **tìm kiếm**.
- Ghi đè dữ liệu cũ: mặc định **chỉ thêm** (vd `gop_giay_to`), ngày / người nhận chỉ điền khi trống.

## 5. Kiến trúc

- Giao diện `views/`, `tuyensinh/ui*.py`, `static/styles/` · Nghiệp vụ `services.py` ·
  Dữ liệu `tuyensinh/storage/` (Power Automate → SharePoint; SQLite khi chạy thử).
- Phân quyền: theo trang (`tai_khoan.py`, `ui.co_trang`, `ui.page_link` / `ui.switch_page` tự chặn)
  + quyền xóa theo vai trò (`ui.XOA_TS`, `ui.XOA_NH`) kiểm tra cả lúc hiện nút và lúc xóa.
- Hiệu năng: mỗi lần gọi flow ~1–3 s → gom đọc, tránh đọc cả list trong vòng lặp.
- Bảo mật: tham số URL chỉ nhận giá trị trong danh sách cho phép; JS chỉ thao tác giao diện.

## 6. Kiểm thử — bắt buộc trước khi đẩy

```bash
python -m pytest -q                                   # unit + tests/test_giao_dien.py (AppTest chạy thật app)
ruff check app.py views tuyensinh tests --select F,E9 # lỗi sẵn có ở scripts/ và test_importer.py bỏ qua
```

- Thêm unit test cho mọi hàm nghiệp vụ mới (dữ liệu giả, `LocalStorage(tmp_path/...)`), gồm ca lỗi
  giữa chừng (`monkeypatch`) và ca chạy lại không tạo trùng.
- Thêm / cập nhật `tests/test_giao_dien.py` (Streamlit AppTest) khi đổi luồng trang.
- Chạy thật bằng trình duyệt với bản sao dữ liệu giả:
  `LOCAL_DB=<bản sao>.db BACKEND=local COOKIE_SECRET=thu streamlit run app.py --server.port 8647 --server.headless true`
  rồi Playwright (`require('playwright')`, `chromium.launch()`), chụp cả `colorScheme: 'light'` và
  `'dark'`, 1440px và điện thoại; kiểm tra không có `[data-testid="stException"]`; đếm / đọc dữ liệu
  trong SQLite để xác nhận ghi đúng. Sửa Python trong `tuyensinh/` → khởi động lại server.

## Hoàn tất

1. Thêm mục mới **đầu** `LICH_SU` trong `tuyensinh/phien_ban.py` (phiên bản tăng dần, ngày, tên,
   gạch đầu dòng tiếng Việt cho người dùng cuối) — `tests/test_phien_ban.py` kiểm tra.
2. Cập nhật số bài test "(N bài)" trong `docs/trien_khai.md`; cập nhật `docs/quy_trinh_thao_tac.md`
   khi đổi luồng / quy tắc, `docs/ux_redesign.md` khi đổi token.
3. Commit trên nhánh làm việc, cuối message có đủ các dòng đồng tác giả theo hướng dẫn phiên;
   trước khi đẩy: `git fetch` + `git merge --no-edit` nhánh từ origin (GitHub Action tự cập nhật
   `truong_hoc.csv`), chạy lại test, rồi `git push -u origin <nhánh>`. Không tạo PR khi chưa được yêu cầu.
4. Báo cáo tiếng Việt theo 6 mục: đã làm gì, số lần bấm trước / sau, quy tắc xử lý, kết quả kiểm thử
   (số bài, thử trên trình duyệt), lưu ý khi dùng và những gì **chưa** làm / chưa kiểm được.
