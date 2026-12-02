# Checklist nghiệm thu Railway trên máy học sinh

**Giai đoạn A: chưa chạy các mục cloud/thiết bị dưới đây.** Học sinh ghi kết quả thực tế và chỉ đánh dấu mục đã thử. Chụp ảnh/log đã che key, password, JWT, reset code và dữ liệu cá nhân. Dùng hồ sơ demo hư cấu.

## Ghi nhận phiên demo

Ghi ngày/giờ UTC+7; tên project/environment; branch và SHA hai repo; phiên bản PostgreSQL và migration current; API/web origin; versionCode/versionName và SHA-256 APK; loại khóa ký đang dùng; gói, hạn credit và ngưỡng ngân sách. Không ghi secret hoặc mật khẩu.

## Điều kiện triển khai

- [ ] Tài khoản/workspace/gói/ngân sách được chủ tài khoản đồng ý.
- [ ] Source đúng branch, không nhầm bản sprint hoặc backend tham khảo.
- [ ] PostgreSQL private, major 17, volume dữ liệu riêng.
- [ ] API production, một replica/worker, volume ảnh gắn thật `/data/food`.
- [ ] Current và heads cùng một revision `20261119_0016`; không stamp/trộn migration.
- [ ] API `/health` và `/ready` trả 200; environment production.
- [ ] Domain API HTTPS và target port đúng.
- [ ] Không có secret trong APK, VITE, source, Docker context, ảnh chụp hay báo cáo.

## Tài khoản và quyền

- [ ] Đăng ký hai tài khoản thường A/B và đăng nhập email/password thành công.
- [ ] Mật khẩu sai trả lỗi; không lộ input/hash/token trong response lỗi.
- [ ] Đăng nhập Google trên APK có ký đúng SHA-1; thử trên web nếu có.
- [ ] Refresh hoạt động; logout không còn dùng được refresh token cũ.
- [ ] Cấp Admin bằng app.admin_setup cho tài khoản đã tồn tại.
- [ ] Tài khoản thường bị từ chối khi gọi Admin; không chỉ kiểm tra việc ẩn nút UI.
- [ ] Đổi role/status và reload để xác nhận quyền do BE quyết định.
- [ ] A không xem/sửa/xóa được nhật ký và ảnh món riêng của B.

## Dữ liệu sức khỏe

- [ ] Lưu hồ sơ và đọc lại sau khi tắt/mở app.
- [ ] Mục tiêu giảm/giữ/tăng tự tính đúng từ cân nặng mong muốn; tùy chỉnh calo vẫn ưu tiên.
- [ ] Trang chủ/Nhật ký/Macro cùng mục tiêu; giữ nguyên maintenance TDEE trong hồ sơ.
- [ ] Thêm/sửa/xóa món, nước và vận động cập nhật đúng ngày.
- [ ] Tạo món riêng có ảnh, tạo bữa đã lưu và thêm nhanh.
- [ ] Cân nặng có thể đọc/sửa ngày hợp lệ; lịch/thống kê phản ánh dữ liệu.
- [ ] Ngày nghiệp vụ theo Asia/Bangkok, thử sát 00:00 nếu cần; timestamp giữ quy ước hiện có.
- [ ] Mất phản hồi sau một thao tác ghi không tạo bản ghi trùng khi người dùng phục hồi.

## Ảnh và lưu trữ bền vững

- [ ] Ảnh catalog đóng gói hiện được, không cần chép thủ công vào volume.
- [ ] Upload ảnh món riêng từ tài khoản A; đọc lại được từ app.
- [ ] Upload ảnh catalog bằng Admin; tài khoản thường không upload catalog được.
- [ ] File sai loại, quá kích thước hoặc ảnh không hợp lệ bị từ chối.
- [ ] Restart API, ảnh đã upload vẫn đọc được.
- [ ] Redeploy API cùng volume, ảnh và nhật ký vẫn còn.
- [ ] Tắt/bật theo Operations rồi xác nhận ảnh không mất.

## Email và AI thật

- [ ] Resend sender/domain cho phép gửi đúng người nhận demo; email thực sự đến inbox/spam.
- [ ] Quên mật khẩu không tiết lộ có/không tài khoản; response 202 không thay thế kiểm tra thư.
- [ ] Mã reset sai/hết hạn/đã dùng bị từ chối; giới hạn số lần thử còn hiệu lực.
- [ ] Reset thành công, password mới đăng nhập được, refresh token cũ bị thu hồi.
- [ ] Groq chat hoạt động với hồ sơ demo; vision nhận ảnh thật và trả dữ liệu có thể sửa/xác nhận.
- [ ] Phân tích ảnh không tự tạo food log trước xác nhận.
- [ ] Lỗi model/quota/timeout có thông báo; không tự gửi lại thao tác ghi gây trùng.
- [ ] Rate limit auth/AI trả 429 + Retry-After; quota/billing provider được kiểm soát riêng.

## APK, web và tính độc lập

- [ ] APK release dùng HTTPS origin thật, không còn api.example.invalid, 10.0.2.2 hay IP LAN.
- [ ] APK đã ký, cập nhật được bằng cùng khóa; không công khai keystore/password.
- [ ] Điện thoại dùng 4G hoặc Wi-Fi khác vẫn đọc/ghi được.
- [ ] Admin web production hoạt động; origin được thêm vào CORS và Google JS origins.
- [ ] Sau khi thay VITE phải rebuild/redeploy; trang web hiển thị đúng API.
- [ ] Tắt laptop nguồn và laptop học sinh, chỉ dùng điện thoại vẫn truy cập được cloud.

## Khôi phục và chi phí

- [ ] Backup DB và ảnh cùng khoảng thời gian nhất quán, có bản sao ngoài Railway.
- [ ] Có checksum; file nhị phân không bị chuyển mã bởi PowerShell.
- [ ] Restore thử vào DB/volume riêng và đọc được nhật ký/ảnh, không ghi đè môi trường chính.
- [ ] Nắm thứ tự dừng API/web trước DB; bật DB trước API/web.
- [ ] Đã kiểm tra Remaining credit, Usage và hạn mức trước buổi demo.
- [ ] Phân biệt dừng compute với subscription/volume vẫn tính phí; không xóa service/volume để tắt hằng ngày.

## Khi có mục chưa đạt

Ghi rõ mục, lỗi, bằng chứng, ảnh hưởng và bước xử lý tiếp. Có thể nghiệm thu riêng API/DB trước rồi tiếp tục OAuth/email/thiết bị, nhưng không báo toàn bộ hệ thống đã hoàn tất. Các test SQLite/provider giả ở máy nguồn không xác nhận được các mục live này.
