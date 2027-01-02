"""Lịch sử phiên bản của app (Quản trị xem ở Cài đặt & đồng bộ → Lịch sử phiên bản).

Mỗi lần cập nhật app: THÊM một mục mới lên ĐẦU danh sách, số phiên bản lớn hơn bản trước
(MAJOR.MINOR.PATCH — thêm tính năng: tăng MINOR; sửa lỗi / chỉnh nhỏ: tăng PATCH). Phiên bản
hiện ở chân trang lấy theo mục đầu tiên. tests/test_phien_ban.py kiểm tra số phiên bản tăng dần.
"""
from __future__ import annotations

# (phiên bản, ngày phát hành dd/mm/yyyy, tiêu đề, các thay đổi) — mới nhất trước
LICH_SU: list[tuple[str, str, str, list[str]]] = [
    ("2.34.0", "02/01/2027", "Quản trị: Lịch sử sửa hồ sơ và Sao lưu định kỳ", [
        "Lịch sử sửa hồ sơ (Cài đặt → Lịch sử sửa hồ sơ): mỗi lần lưu Data tuyển sinh / Hồ sơ nhập "
        "học — kể cả thao tác hàng loạt — app tự ghi ai sửa, lúc nào, trường nào đổi từ gì sang "
        "gì. Lọc theo danh sách, người sửa, hành động, khoảng ngày; tìm theo tên học sinh / giá trị; "
        "tải Excel.",
        "Khôi phục giá trị cũ: tick một dòng → Khôi phục (chỉ đổi đúng trường đó, có ghi lại).",
        "Trong cửa sổ hồ sơ, Quản trị thấy mục Lịch sử sửa của riêng hồ sơ đó.",
        "Sao lưu (Cài đặt → Sao lưu): toàn bộ dữ liệu ra một file Excel (không chép mật khẩu), lưu "
        "vào thư viện tài liệu SharePoint, giữ 12 bản mới nhất; Sao lưu ngay / Tải về máy.",
        "Tự sao lưu mỗi 7 ngày: lịch GitHub hằng tuần (cần secret STREAMLIT_SECRETS) và dự phòng "
        "khi Quản trị mở app lúc đã đến hạn.",
    ]),
    ("2.33.0", "02/01/2027", "Menu ngang trên cùng, bỏ thanh bên", [
        "Các mục menu (Tổng quan · Tuyển sinh · Học sinh · Phân tích · Hệ thống) chuyển lên thanh "
        "trên cùng, cạnh logo; mỗi nhóm bấm vào là thả xuống các trang. Bỏ thanh bên trái nên nội "
        "dung rộng hơn (thêm một cột thẻ trên màn hình rộng).",
        "Tên người đang đăng nhập xem ở nút tài khoản góc phải thanh trên. Điện thoại: menu mở bằng "
        "nút » ở góc trái.",
    ]),
    ("2.32.3", "02/01/2027", "Giao diện gọn cho màn hình 16:9", [
        "Bỏ khoảng trống thừa ở đầu mọi trang (nội dung bắt đầu ngay dưới thanh trên cùng) và giữa "
        "ô tìm kiếm với danh sách thẻ.",
        "Các thẻ học sinh trong cùng một hàng cao bằng nhau; nút thao tác luôn nằm ở đáy thẻ. Thẻ "
        "hẹp (laptop) tự xếp nút thành hàng, không cắt chữ.",
        "Cửa sổ hồ sơ nhập học vừa màn hình laptop 1366×768 và màn 1920×1080: phần thông tin co "
        "theo chiều cao, thanh nút Thu hồ sơ · Thanh toán học phí · Lưu hồ sơ luôn thấy ở đáy.",
        "Nút Lưu hồ sơ trên thanh tiêu đề xanh: chữ trắng trên nền kính mờ, rõ ở cả tông sáng và tối.",
        "Nút Xác nhận chính thức nhập học trên thẻ: chữ rõ trên dải màu ở tông sáng (trước bị chữ tối).",
    ]),
    ("2.32.2", "01/01/2027", "Tổng quan gọn hơn", [
        "Bỏ ô \"Tư vấn chậm\" khỏi Việc cần làm ở Tổng quan.",
    ]),
    ("2.32.1", "01/01/2027", "Hoàn tất thủ tục: 3 nút rõ ràng, đếm giấy tờ theo số đã tick", [
        "Thẻ ở Hoàn tất thủ tục luôn có 3 nút: Thanh toán học phí, Thu hồ sơ (có dấu ✓ khi đã "
        "xong) và nút lớn Xác nhận chính thức nhập học.",
        "Giấy tờ đếm theo số đã tick / số giấy tờ khối phải nộp (mục Giấy tờ cần thu): khối cần 5, "
        "phụ huynh nộp 5 → 5/5 đủ. Tick đủ thì Thu hồ sơ tự ghi Đã thu đủ, không phải chọn thêm.",
    ]),
    ("2.32.0", "01/01/2027", "Quy trình mới: Hoàn tất thủ tục → Chính thức nhập học", [
        "Hồ sơ nhập học chia hai danh sách: Hoàn tất thủ tục (đã nộp hồ sơ, đang đóng học phí / "
        "thu giấy tờ) và Chính thức nhập học (đã bấm Nhập học), kèm Tất cả; số em ghi trên nút.",
        "Chuyển sang Nộp hồ sơ ở Data tuyển sinh là app tạo hồ sơ nhập học ngay, em vào Hoàn tất "
        "thủ tục. Thẻ có nút Học phí, Thu hồ sơ, Nhập học — không phải mở hồ sơ.",
        "Bấm Nhập học: hộp xác nhận cho biết học phí / giấy tờ còn thiếu (vẫn nhập học được nếu bổ "
        "sung sau); em sang Chính thức nhập học, Data tuyển sinh tự sang bước Nhập học.",
        "Chế độ Bảng: tick nhiều em → Nhập học cả nhóm; cột Học phí, Giấy tờ thiếu ở Hoàn tất thủ tục.",
        "Học sinh đã bấm Nhập học từ trước vẫn nằm ở Chính thức nhập học. Đóng nốt học phí sau khi "
        "nhập học không đưa em về Hoàn tất thủ tục. Hoàn tác Nộp hồ sơ xóa luôn hồ sơ vừa tạo nếu "
        "chưa ghi gì.",
    ]),
    ("2.31.0", "01/01/2027", "Phiếu sự kiện: chọn trường từ danh mục", [
        "Phiếu đăng ký sự kiện của phụ huynh: trường đang theo học chọn theo Tỉnh/Thành phố → "
        "Phường/Xã → Tên trường giống form Thêm liên hệ trong app (địa giới mới sau sáp nhập, tỉnh "
        "Đồng Nai chọn sẵn, chỉ trường THCS / THPT / liên cấp) — không còn gõ tay.",
        "Hồ sơ ghi đủ Trường cũ + Tỉnh + Phường/Xã nên lọc, báo cáo theo trường / địa bàn chính xác "
        "hơn. Trường chưa có trong danh mục: chọn \"Trường khác\" rồi ghi tên.",
    ]),
    ("2.30.0", "01/01/2027", "Chắc chắn hơn: khóa phiên bản, kiểm thử tự động, bảo vệ biểu mẫu GVCN", [
        "Biểu mẫu Email GVCN: đường dẫn RIÊNG từng lớp (chỉ mở đúng lớp mình, kèm QR và danh sách "
        "tải về); đường dẫn chung phải nhập mã PIN 6 số gửi riêng, sai nhiều lần thì tạm khóa.",
        "Khóa phiên bản thư viện (Streamlit 1.68.x…) để bản cập nhật tự động không làm vỡ giao diện; "
        "GitHub tự chạy toàn bộ kiểm thử mỗi lần đẩy code.",
        "Nút trên thẻ ghi rõ hành động: \"Chuyển sang Nộp hồ sơ\", \"Chuyển sang Nhập học\"; nút Lưu "
        "trong hộp thoại ghi rõ lưu gì (lớp, đăng ký xe, nhóm môn).",
        "Biểu đồ theo bảng màu mới (tối: xanh ngọc – tím); biểu đồ không có số liệu hiện \"Chưa có "
        "số liệu\" thay vì khung trống / đường phẳng. Emoji thay bằng biểu tượng cùng bộ với app.",
        "Bên trong: tách tìm kiếm và thao tác hàng loạt khỏi services.py, thành phần JavaScript khỏi "
        "ui.py; lỗi bị bỏ qua nay được ghi nhật ký máy chủ để dễ tra.",
    ]),
    ("2.29.0", "01/01/2027", "Bố cục mới: menu theo hành trình, Việc cần làm lên đầu", [
        "Menu xếp theo hành trình của học sinh: Tổng quan · Tuyển sinh (Data tuyển sinh, Sự kiện) "
        "· Học sinh (Hồ sơ nhập học, Email phụ huynh, Nội trú) · Phân tích (Báo cáo, Xu hướng) · "
        "Hệ thống (Giấy tờ cần thu, Cài đặt). Quyền truy cập từng trang giữ nguyên.",
        "Tổng quan bắt đầu bằng \"Việc cần làm\": mỗi việc một ô lớn (quá hạn đỏ, sắp đến hạn cam) "
        "— Quá hạn bổ sung, Sắp đến hạn, Tư vấn chậm, Hồ sơ thiếu thông tin; bấm \"Xem danh sách\" "
        "mở đúng các em đó. Sau đó mới đến chỉ số và biểu đồ.",
        "Trang mở từ một việc hiện dòng \"Đang lọc: … · N học sinh\" kèm nút Bỏ lọc. Con số ở Tổng "
        "quan và danh sách dùng chung một quy tắc nên luôn khớp nhau.",
    ]),
    ("2.28.1", "01/01/2027", "Giao diện tối là mặc định", [
        "Lần đầu mở app (trình duyệt chưa từng chọn giao diện) tự chuyển sang giao diện tối "
        "\"Neon glass\" — tải lại một lần, không lặp.",
        "Ai đã bấm nút đổi sáng / tối thì giữ nguyên lựa chọn của người đó trên mọi trang. Biểu "
        "mẫu gửi phụ huynh / GVCN vẫn luôn nền sáng.",
    ]),
    ("2.28.0", "01/01/2027", "Giao diện tối \"Neon glass\": xanh ngọc – tím", [
        "Tông tối mới theo mẫu: nền đen xanh có quầng sáng xanh ngọc / tím, thẻ kính tối viền mảnh "
        "(rê chuột viền xanh ngọc phát sáng), số liệu lớn chữ chuyển màu xanh ngọc -> tím.",
        "Nút chính dải màu xanh ngọc -> tím ở cả hai tông (tối: chữ xanh đen đậm 4.7–9:1; sáng: "
        "dải đậm, chữ trắng 5.7–7.2:1). Thay cho tông \"gương\" của 2.22.",
        "Menu bên đang chọn có vạch xanh ngọc; tab / nút phân đoạn đang chọn viền xanh ngọc; chân "
        "trang kính tối có vạch sáng; thanh Hoàn tác và nhãn phím tắt theo cùng tông.",
    ]),
    ("2.27.0", "01/01/2027", "Nhắc hạn bổ sung, Ctrl+K tìm nhanh, bắt trùng hồ sơ nhập học", [
        "Tổng quan — Cần xử lý: thêm \"Quá hạn bổ sung giấy tờ\" và \"Sắp đến hạn bổ sung (3 ngày "
        "tới)\"; bấm là mở Hồ sơ nhập học đã lọc sẵn đúng các em đó.",
        "Hồ sơ nhập học: bộ lọc Giấy tờ (Còn thiếu / Sắp đến hạn / Quá hạn bổ sung).",
        "Thêm hồ sơ nhập học: cảnh báo khi năm học đã có hồ sơ trùng họ tên + ngày sinh hoặc mã "
        "học sinh (vẫn lưu được nếu đúng là em khác).",
        "Phím tắt Ctrl/⌘+K hoặc / để nhảy vào ô tìm của trang đang mở.",
        "Chuyển bước hàng loạt nhanh hơn: đọc danh sách hồ sơ nhập học một lần cho cả lượt thay "
        "vì mỗi em một lần.",
        "Kiểm thử chạy thật toàn bộ app (mọi trang, biểu mẫu công khai, lỗi mạng) bằng dữ liệu giả; "
        "tài liệu quy trình thao tác & quy tắc nghiệp vụ (docs/quy_trinh_thao_tac.md).",
    ]),
    ("2.26.1", "01/01/2027", "Phím tắt thêm mới, gợi ý lớp đúng khối", [
        "Phím tắt Alt+N: Thêm liên hệ (Tổng quan, Data tuyển sinh) và Thêm hồ sơ (Hồ sơ nhập học); "
        "nút hiện sẵn \"Alt + N\". Đang gõ trong ô nhập thì phím tắt không kích hoạt.",
        "Hộp Xếp lớp từng em: gợi ý lớp đúng khối — khối 1 không còn gợi ý nhầm lớp 10A1, 11B2 "
        "(dùng chung quy tắc với xếp lớp hàng loạt).",
    ]),
    ("2.26.0", "01/01/2027", "Thu giấy tờ hàng loạt", [
        "Hồ sơ nhập học — chế độ Bảng: tick chọn nhiều em → Thu giấy tờ → chọn giấy tờ (vd Giấy "
        "khai sinh, bản gốc / bản sao) → ghi nhận cho cả nhóm một lần.",
        "Chỉ THÊM: giấy tờ đã có của từng em giữ nguyên (kể cả bản gốc / sao); giấy tờ vừa nhận "
        "được bỏ khỏi mục cần bổ sung; \"Đã thu đủ\" vẫn do nhân viên xác nhận. Ngày nộp, người "
        "nhận hồ sơ chỉ điền khi đang trống. Em đã có đủ các giấy tờ đó được bỏ qua.",
        "Mất kết nối giữa chừng: báo đã ghi x/y em, bấm lại chỉ ghi nốt các em còn lại.",
    ]),
    ("2.25.0", "01/01/2027", "Xếp lớp nhanh và xếp lớp hàng loạt", [
        "Hồ sơ nhập học — chế độ Bảng: tick chọn nhiều em → Xếp lớp → chọn hoặc gõ lớp mới → xếp "
        "cả nhóm một lần (trước đây từng em, 4 lần bấm mỗi em). Báo trước em đã ở lớp đó (bỏ qua) "
        "và khi chọn học sinh nhiều khối.",
        "Thẻ chưa xếp lớp có nút \"Xếp lớp\" mở thẳng hộp chọn lớp, không cần menu ⋯.",
        "Mất kết nối giữa chừng: báo đã xếp x/y em, bấm lại chỉ xếp nốt các em còn lại. Gợi ý lớp "
        "theo khối không còn lẫn khối 1 với lớp 10, 11.",
    ]),
    ("2.24.0", "01/01/2027", "Chuyển bước ngay trên thẻ, có Hoàn tác", [
        "Thẻ học sinh ở bước Tư vấn có nút \"Nộp hồ sơ\": một lần bấm là chuyển (trước đây phải mở "
        "menu ⋯); thanh nổi ở đáy màn hình cho Hoàn tác — trả lại bước và người nhận hồ sơ cũ.",
        "Thẻ ở bước Nộp hồ sơ có nút \"Nhập học\" kèm ô xác nhận (vì bước này tạo hồ sơ nhập học, "
        "không hoàn tác). Menu ⋯ giữ nguyên các thao tác cũ.",
        "Hoàn tác từ chối nếu em đó đã được chuyển sang bước khác trong lúc đó.",
    ]),
    ("2.23.1", "01/01/2027", "Tìm không dấu khắp app", [
        "Mọi ô tìm dùng chung một quy tắc: gõ có dấu -> tìm đúng cụm đã gõ; gõ không dấu -> khớp "
        "đầu chữ, không cần thứ tự (\"nguy va\" ra Nguyễn Văn; \"an\" không còn ra Trần, Thanh); "
        "dãy số (SĐT, mã) khớp cả ở giữa.",
        "Áp dụng: Data tuyển sinh, Hồ sơ nhập học, Nội trú (tìm học sinh, tìm trong nhận xét, xếp "
        "phòng), Lưu trữ rút hồ sơ, Nhật ký (Cài đặt).",
        "Email phụ huynh: thêm ô tìm (tên học sinh, lớp, email) cho danh sách phụ huynh; Xuất Excel "
        "theo đúng kết quả đang lọc.",
    ]),
    ("2.23.0", "01/01/2027", "Tìm không dấu, bắt trùng chắc hơn, chuyển bước hàng loạt an toàn", [
        "Tìm kiếm (Data tuyển sinh, Hồ sơ nhập học): gõ không dấu vẫn ra (\"nguyen van an\" → "
        "Nguyễn Văn An), nhiều chữ không cần đúng thứ tự; gõ có dấu vẫn tìm chính xác như cũ.",
        "Thêm liên hệ: cảnh báo trùng (cùng năm học, SĐT, họ tên) bắt được cả tên thừa khoảng "
        "trắng hoặc dán từ Zalo / Excel; khác dấu (An / Ân) vẫn là hai em khác nhau.",
        "Chuyển bước hàng loạt: báo trước số em đã ở bước đó và bỏ qua (đỡ gọi SharePoint); mất kết "
        "nối giữa chừng thì báo rõ đã chuyển x/y em, bấm lại chỉ chuyển nốt các em còn lại.",
    ]),
    ("2.22.1", "01/01/2027", "Màu chữ nổi bật theo từng tông", [
        "Nhãn trạng thái (Tư vấn, Nộp hồ sơ, Nhập học, Rút hồ sơ, tình trạng hồ sơ nhập học) tự pha "
        "màu theo tông: đậm hơn trên nền sáng, sáng hơn trên nền gương tối — cùng sắc, luôn ≥ 4.5:1.",
        "Chữ đỏ cảnh báo (Chưa xếp lớp, giấy tờ thiếu) đậm hơn ở tông sáng; tên học sinh trên thẻ "
        "ở tông tối chuyển trắng bạc.",
    ]),
    ("2.22.0", "01/01/2027", "Giao diện Light Glassmorphism: sáng xanh da trời, tối gương", [
        "Tông sáng: nền gradient xanh da trời, thẻ / ô chỉ số / bảng là kính trắng mờ có mép sáng, "
        "thanh trên và thanh bên kính mờ; nút chính xanh trời #0369A1 có ánh sáng mảnh.",
        "Tông tối \"gương\": nền đen bóng có dải sáng chéo; thẻ, ô chỉ số, hộp thoại là mặt gương "
        "đen viền crôm (bạc sáng – tối như kim loại đánh bóng) có vệt phản chiếu chéo; ô chỉ số có "
        "bóng soi ngược bên dưới; số liệu và tiêu đề chữ bạc; nút chính mặt gương bạc chữ tối "
        "(tương phản 14:1); thanh bên, thanh trên, chân trang kim loại graphite.",
        "Kính đủ đục để chữ luôn đạt tương phản WCAG AA; tự chuyển nền đặc khi máy bật giảm độ "
        "trong suốt. Nút phân đoạn đang chọn và nhãn trạng thái đọc rõ ở tông tối.",
        "Chỉ đổi giao diện — nghiệp vụ, dữ liệu, phân quyền và biểu mẫu gửi phụ huynh giữ nguyên.",
    ]),
    ("2.21.1", "01/01/2027", "Rà soát khả năng tiếp cận theo bộ quy tắc UI/UX", [
        "Không còn chữ nhỏ hơn 12px (nhãn trạng thái, tên nhóm menu, chân thanh bên, số liệu "
        "báo cáo, thanh bản quyền trên điện thoại).",
        "Điện thoại: nút, ô nhập, tên học sinh trên thẻ và nút ⋯ có vùng chạm ≥ 44px; chữ trong ô "
        "nhập 16px để iPhone không tự phóng to khi gõ; ô chọn năm học không còn bị cắt chữ.",
    ]),
    ("2.21.0", "01/01/2027", "Làm mới giao diện theo nhận diện trường", [
        "Màu: thống nhất theo nhận diện Trường Tân Phú — navy #0B3B8C và một màu xanh tương tác "
        "#1856C9 (thay xanh Apple); nền, chữ, viền chuyển sang tông slate lạnh; chữ phụ đậm hơn "
        "để đạt độ tương phản WCAG AA.",
        "Chữ: tiêu đề dùng Be Vietnam Pro (vẽ riêng cho dấu tiếng Việt), nội dung dùng Inter.",
        "Phẳng hơn: thẻ, ô chỉ số, bảng chính dùng viền mảnh thay cho đổ bóng; bỏ khung lồng quanh "
        "danh sách thẻ; ô số liệu báo cáo dùng chấm màu thay sọc trái.",
        "Chuyển động: nút, menu, tab, ô nhập đổi màu mượt (120–260ms), nút nhấn lún nhẹ, hộp thoại "
        "và menu hiện dần; tự tắt khi máy bật giảm chuyển động.",
        "Giao diện tối dùng chung bộ màu; nút chính tối đủ tương phản với chữ trắng; điện thoại: "
        "vùng chạm nút ≥ 40px, lề 16px. Không đổi chức năng hay dữ liệu.",
    ]),
    ("2.20.0", "30/12/2026", "Phiếu đăng ký tham gia sự kiện", [
        "Biểu mẫu sự kiện đổi tên \"Phiếu đăng ký tham gia sự kiện\"; Khối → Khối lớp đang học.",
        "Thêm Trường đang theo học (bắt buộc), Tên Facebook, Link Facebook (không bắt buộc, "
        "kiểm tra đúng link Facebook), Xác nhận đăng ký tham gia sự kiện Có / Không.",
        "Ô tick: Tôi đồng ý nhận liên hệ hướng dẫn tham gia sự kiện từ Trường Tân Phú.",
        "Trang Sự kiện: đếm số phụ huynh xác nhận tham gia theo từng sự kiện; ô chọn, ô tick "
        "luôn sáng kể cả khi máy bật chế độ tối.",
    ]),
    ("2.19.1", "23/12/2026", "Bảng GVCN 3D, tô đỏ em chưa nhập, lời cảm ơn", [
        "Bảng nhập email của GVCN: dải tiêu đề xanh đậm nổi 3D với thanh tiến độ x/y đã nhập, "
        "khung bóng nhiều lớp, nút Lưu 3D.",
        "Em chưa nhập tô nền đỏ nhạt, trạng thái \"✗ Chưa nhập\" chữ đỏ; đã nhập trạng thái xanh "
        "(đúng màu cả khi máy bật chế độ tối).",
        "Lưu xong hiện khung \"Cảm ơn thầy cô!\" kèm số em vừa lưu và số em còn thiếu.",
    ]),
    ("2.19.0", "23/12/2026", "Email phụ huynh: GVCN nhập mới 100%, so sánh cũ – mới", [
        "Bảng GVCN để trống cột email (không hiện email cũ) để nhập mới hoàn toàn; email GVCN "
        "nhập thay vào hồ sơ, nhật ký giữ email cũ.",
        "Kiểm tra tên miền email: chặn gõ nhầm (gmial.com, gmail.con, yahoo.co…) kèm gợi ý sửa.",
        "GVCN mở lại lớp thấy email mình đã nhập (cột Trạng thái) để sửa / nhập bổ sung.",
        "So sánh email cũ – nhập mới: khác, trùng khớp, mới, chưa nhập; xuất Excel, thêm sheet "
        "trong báo cáo.",
    ]),
    ("2.18.1", "23/12/2026", "Biểu mẫu GVCN: chỉ chọn lớp; ô nhập luôn sáng", [
        "Bỏ mã lớp và ô họ tên GVCN: GVCN chỉ chọn lớp là mở bảng học sinh (họ tên, ngày sinh, "
        "email phụ huynh).",
        "Biểu mẫu GVCN và biểu mẫu sự kiện: ô nhập, ô chọn, danh sách xổ xuống, bảng luôn nền "
        "sáng kể cả khi máy bật chế độ tối.",
    ]),
    ("2.18.0", "23/12/2026", "Email phụ huynh: giáo viên chủ nhiệm nhập theo lớp", [
        "Biểu mẫu dành cho GVCN: chọn GVCN lớp, ghi họ tên, nhập mã lớp 6 số → bảng học sinh "
        "(STT, họ tên, ngày sinh, email phụ huynh) để điền / sửa / dán cả cột → Lưu email.",
        "Trang Email phụ huynh: bảng mã lớp gửi GVCN (tải Excel kèm đường dẫn); thống kê, 4 tab, "
        "báo cáo giữ nguyên. Sai mã 8 lần / 10 phút thì lớp tạm khóa.",
    ]),
    ("2.17.0", "23/12/2026", "Trang Email phụ huynh riêng, phân quyền", [
        "Cập nhật email phụ huynh thành trang riêng trên thanh bên (nhóm Tuyển sinh) với quyền "
        "\"Email phụ huynh\": vai trò Tuyển sinh và Giáo vụ có sẵn, tài khoản khác Quản trị bật "
        "trong phân quyền.",
        "Bỏ mục trong Hồ sơ nhập học → Công cụ (đã chuyển sang trang mới).",
    ]),
    ("2.16.1", "23/12/2026", "Email phụ huynh: 4 tab danh sách", [
        "Hộp Phụ huynh cập nhật email có 4 tab kèm số lượng: Chưa cập nhật, Chưa có email, Đã "
        "cập nhật, Tất cả; bảng có cột Trạng thái và Cập nhật lúc; Excel theo tab đang xem.",
    ]),
    ("2.16.0", "23/12/2026", "Email phụ huynh: xử lý nhập sai, báo cáo chưa cập nhật", [
        "Biểu mẫu: không tìm thấy học sinh thì báo phụ huynh kiểm tra lại họ tên / lớp (vẫn gửi "
        "được để nhà trường kiểm tra); màn hình cảm ơn hiện email vừa lưu, có nút Sửa lại.",
        "Nhân viên: ghép tay lượt gửi chưa khớp vào đúng học sinh; khôi phục email cũ khi nhập "
        "nhầm. Danh sách mặc định là Chưa cập nhật (chưa gửi biểu mẫu), không chỉ chưa có email.",
        "Báo cáo → Nhập học → Cập nhật email phụ huynh: trạng thái từng em, tổng hợp theo lớp, "
        "biểu đồ, xuất Excel (chưa cập nhật, theo lớp, tất cả).",
    ]),
    ("2.15.0", "23/12/2026", "Phụ huynh tự cập nhật email", [
        "Biểu mẫu không cần đăng nhập (đường dẫn / QR): họ tên học sinh, lớp (chọn trong danh "
        "sách lớp đang học), email → ghi thẳng vào cột Email SLL của hồ sơ nhập học.",
        "Mỗi lượt gửi ghi nhật ký (list CapNhat_EmailPHHS, giữ email cũ); sai tên / trùng tên "
        "thì không ghi đè, hiện ở danh sách chưa khớp để nhân viên xử lý.",
        "Hồ sơ nhập học → Công cụ → Phụ huynh cập nhật email: số liệu, QR, xuất Excel phụ "
        "huynh chưa cập nhật (chưa có email / chưa gửi biểu mẫu), theo lớp.",
    ]),
    ("2.14.0", "23/12/2026", "Xu hướng: lượt tìm Google tại TP.HCM", [
        "Bảng từ khóa đang được tìm nhiều trên Google tại TP.HCM và cả nước, kèm lượt tìm ước tính "
        "(mọi lĩnh vực).",
        "Từ khóa giáo dục được dò ở cả nước và 15 tỉnh, thành, có cột cho biết nơi được tìm nhiều.",
    ]),
    ("2.13.0", "23/12/2026", "Xu hướng: thêm YouTube và App Store", [
        "Video YouTube về giáo dục được xem nhiều (22 kênh báo chí, giáo dục) và bảng ứng dụng học "
        "tập được tải nhiều trên App Store Việt Nam.",
        "Wikipedia chuyển xuống dưới, chỉ còn là nguồn tham khảo thêm.",
    ]),
    ("2.12.0", "23/12/2026", "Trang Xu hướng giáo dục", [
        "Trang Xu hướng (nhóm Tuyển sinh): báo chí và mọi người đang quan tâm gì về giáo dục — "
        "biểu đồ theo ngày, so sánh chủ đề, từ khóa, gợi ý tìm kiếm Google, bài viết mới.",
        "Số liệu công khai, tự cập nhật mỗi 3 giờ; app chỉ tải về, không gửi dữ liệu ra ngoài.",
        "Quản trị thấy ngay; tài khoản khác cần được cấp quyền trang Xu hướng ở Cài đặt → Tài "
        "khoản.",
    ]),
    ("2.11.3", "18/12/2026", "Tự đọc lại list khi lỗi kết nối tạm thời", [
        "List đọc lỗi kết nối (Power Automate chậm / giới hạn lượt) tự thử lại ngay 1 lần, "
        "vẫn lỗi thì tự đọc lại sau 20 giây thay vì giữ lỗi 10 phút (trước đây làm màn hình "
        "đăng nhập không thấy tài khoản).",
        "Cài đặt → Tài khoản: nút Thử lại và chi tiết lỗi cho Quản trị.",
    ]),
    ("2.11.2", "16/12/2026", "Trang Sự kiện: 3 ô bản in nổi bật", [
        "Phiếu thông tin, Poster để bàn, Nhập phiếu giấy thành 3 ô bằng nhau (biểu tượng, mô "
        "tả, nút bấm cùng cỡ); Nhập phiếu giấy mở trong hộp thoại riêng.",
    ]),
    ("2.11.1", "16/12/2026", "Biểu mẫu sự kiện: 4 thông tin", [
        "Biểu mẫu online gồm họ và tên học sinh, họ và tên phụ huynh, số điện thoại, khối "
        "(6–12) — đều bắt buộc.",
    ]),
    ("2.11.0", "16/12/2026", "Biểu mẫu sự kiện chỉ hỏi phụ huynh", [
        "Biểu mẫu online chỉ còn: họ tên phụ huynh, khối lớp cần tư vấn (khối 6–12), số điện "
        "thoại (và ô đồng ý liên hệ).",
        "Họ tên HS ghi tạm \"Con của PH …\" để Tuyển sinh sửa khi gọi tư vấn.",
    ]),
    ("2.10.1", "16/12/2026", "Phiếu thông tin: mã QR nhỏ gọn hơn", [
        "QR trên phiếu thông tin thu từ 27 mm xuống 19 mm (gọn bằng khối hotline), ô mã đều "
        "nhau để vẫn quét tốt.",
    ]),
    ("2.10.0", "16/12/2026", "Bản in sự kiện: phiếu thông tin, poster để bàn A4; nhập phiếu giấy", [
        "Trang Sự kiện tuyển sinh tạo PDF Phiếu thông tin (4 phiếu / A4 ngang, QR biểu mẫu của "
        "sự kiện ở đầu phiếu, tên sự kiện dưới tiêu đề, ô viết tay họ tên HS, SĐT, lớp).",
        "Poster để bàn A4 dọc: Đăng ký tư vấn tại đây, tên sự kiện, QR lớn, 3 bước, hotline.",
        "Nhập phiếu giấy: gõ / dán nhanh họ tên HS, SĐT, lớp → Data tuyển sinh của sự kiện "
        "(kiểm tra hết rồi mới lưu, không tạo bản trùng).",
        "Đường dẫn biểu mẫu ngắn hơn để QR thưa, dễ quét (đường dẫn cũ vẫn dùng được).",
    ]),
    ("2.9.3", "15/12/2026", "Chân trang hết bề ngang, nổi 3D; thêm LTA", [
        "Thanh chân trang chạy hết bề ngang màn hình (cả dưới thanh bên), hiệu ứng nổi 3D.",
        "Dòng phát triển ghi Chuyên viên Quản lý hệ thống LTA.",
    ]),
    ("2.9.2", "15/12/2026", "Thanh chân trang màu xanh đậm, năm phát hành 2025", [
        "Thanh bản quyền ở chân trang nền xanh đậm, chữ trắng (khác màu nền trang).",
        "Năm phát hành ghi © 2025 (chân trang, màn hình đăng nhập, biểu mẫu phụ huynh).",
    ]),
    ("2.9.1", "15/12/2026", "Thanh bản quyền cố định ở chân trang", [
        "Dòng bản quyền, người phát triển, phiên bản chuyển từ thanh bên xuống một thanh cố "
        "định ở chân trang mọi trang (điện thoại tự xuống dòng).",
    ]),
    ("2.9.0", "15/12/2026", "Trang Sự kiện tuyển sinh riêng, biểu mẫu phụ huynh mới", [
        "Sự kiện tuyển sinh thành mục riêng trên thanh bên (nhóm Tuyển sinh), có phân quyền; bỏ "
        "nút Sự kiện trong Data tuyển sinh.",
        "Trang Sự kiện: chỉ số theo năm học, tạo biểu mẫu, bảng các sự kiện, mở danh sách phụ "
        "huynh của từng sự kiện trong Data tuyển sinh.",
        "Mã QR màu xanh đậm; tải mã QR độ phân giải cao để in.",
        "Biểu mẫu phụ huynh thiết kế lại: đầu trang có logo, chia 3 mục, nút gửi lớn, màn hình "
        "cảm ơn.",
    ]),
    ("2.8.0", "15/12/2026", "Biểu mẫu đăng ký Sự kiện tuyển sinh ngay trong app", [
        "Data tuyển sinh → nút Sự kiện: nhân sự tuyển sinh nhập tên sự kiện, năm học, hạn nhận "
        "đăng ký → app tạo đường dẫn và mã QR biểu mẫu cho phụ huynh.",
        "Phụ huynh điền biểu mẫu (không cần đăng nhập, dùng được trên điện thoại) → liên hệ ghi "
        "thẳng vào Data_TuyenSinh: Nguồn = Sự kiện tuyển sinh, Chi tiết sự kiện = tên sự kiện.",
        "Đã có liên hệ trùng họ tên + SĐT thì không tạo bản trùng, ghi thêm vào nội dung trao "
        "đổi; chống gửi dồn / máy gửi tự động; đường dẫn hết hạn theo ngày đã đặt.",
        "Cột tên sự kiện đổi tên thành Chi tiết sự kiện; không cần Microsoft Forms / flow riêng.",
    ]),
    ("2.7.0", "15/12/2026", "Nguồn Sự kiện tuyển sinh (form phụ huynh)", [
        "Thêm nguồn Sự kiện tuyển sinh và cột Sự kiện tuyển sinh (tên sự kiện) cho Data tuyển "
        "sinh.",
        "Phụ huynh điền Microsoft Forms tại sự kiện, flow Power Automate tự tạo liên hệ trong "
        "Data_TuyenSinh (hướng dẫn: docs/su_kien_tuyen_sinh.md).",
        "Data tuyển sinh: thông báo liên hệ mới từ biểu mẫu chưa được tư vấn, số em trùng SĐT; bộ "
        "lọc thêm Nguồn và Sự kiện tuyển sinh.",
    ]),
    ("2.6.0", "08/12/2026", "Lịch sử phiên bản", [
        "Thêm tab Lịch sử phiên bản trong Cài đặt & đồng bộ để Quản trị theo dõi các lần cập "
        "nhật; số phiên bản tự tăng dần theo mỗi lần cập nhật.",
    ]),
    ("2.5.0", "08/12/2026", "Đối chiếu Hồ sơ nhập học với Data tuyển sinh", [
        "Số học sinh đang học (Hồ sơ nhập học, Tổng quan, Báo cáo, Nội trú) tính theo cột Tình "
        "trạng hồ sơ của Data_NhapHoc, khớp với lọc trên SharePoint.",
        "Cảnh báo và hộp thoại Đối chiếu & sửa: liệt kê em hồ sơ ghi đang học nhưng Data tuyển "
        "sinh ghi Rút hồ sơ; chuyển hồ sơ sang Rút hồ sơ hoặc đưa Data tuyển sinh về Nhập học.",
        "Rút hồ sơ ở Data tuyển sinh thì hồ sơ nhập học liên kết tự chuyển Rút hồ sơ.",
    ]),
    ("2.4.0", "08/12/2026", "Ô Đang học và tìm kiếm đúng tên", [
        "Trang Hồ sơ nhập học: ô số học sinh đang học cạnh nút Công cụ.",
        "Tìm kiếm chính xác: gõ đủ họ tên ra đúng em đó; không có kết quả đúng thì hiện kết quả "
        "gần giống kèm dòng nhắc.",
    ]),
    ("2.3.0", "28/11/2026", "Nội trú: đánh giá từ tháng chuyển chế độ", [
        "Thêm cột Ngày vào nội trú (tự ghi khi chuyển Bán trú → Nội trú).",
        "Em chuyển giữa năm chỉ có tên trong đánh giá, báo cáo từ tháng chuyển trở đi.",
    ]),
    ("2.2.0", "27/11/2026", "Lưu trữ rút hồ sơ", [
        "List LuuTru_RutHoSo: mỗi lần rút hồ sơ ghi học sinh, lớp, ngày, lý do, người thực hiện.",
        "Màn hình Lưu trữ rút hồ sơ: lọc, tìm, tải Excel, bổ sung hồ sơ đã rút trước đây.",
    ]),
    ("2.1.1", "27/11/2026", "Rút hồ sơ trong hồ sơ nhập học", [
        "Nút Rút hồ sơ… trong hồ sơ học sinh; rút hồ sơ thì bỏ khỏi phòng nội trú.",
        "Menu ⋯ trên thẻ: lưới 2 cột gọn, không bị cắt trên màn hình thấp.",
    ]),
    ("2.1.0", "25/11/2026", "Nội trú theo tháng, giấy tờ theo khối, bỏ giữ chỗ", [
        "Nội trú: nhận xét theo tháng từng học sinh (chỉ giáo viên phòng, tổ trưởng, quản trị); "
        "phòng có thể có 2 giáo viên.",
        "Đồng bộ chế độ Nội trú ⇄ Bán trú hai chiều; nút Chế độ có xác nhận.",
        "Trang Giấy tờ cần thu: cấu hình giấy tờ theo khối; chỉ học sinh mới phải nộp.",
        "Thu hồ sơ: Cần bổ sung / Đã thu đủ; người ký nhận là tài khoản đang thao tác.",
        "Tốc độ và bảo mật: ghi thẳng vào bản đệm, tải trước nền, chặn công thức Excel.",
        "Bỏ trợ lý AI và giữ chỗ (kể cả trang Kế toán); thêm dòng bản quyền.",
    ]),
    ("2.0.0", "01/11/2026", "Giao diện mới", [
        "Khung ứng dụng mới, chế độ Bảng, thanh lọc gọn, nhật ký hoạt động, tài khoản và phân "
        "quyền, chuẩn hóa địa giới hành chính mới.",
    ]),
]


def so(ban: str) -> tuple[int, ...]:
    """'2.10.1' -> (2, 10, 1) để so sánh đúng thứ tự."""
    return tuple(int(x) for x in ban.split("."))


PHIEN_BAN = LICH_SU[0][0]
