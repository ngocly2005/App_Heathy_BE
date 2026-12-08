# Ảnh món ăn trong nhật ký — 08/12/2026

Danh sách món đã tải ảnh từ API, nhưng thẻ món ở Nhật ký và mục gần đây của
Trang chủ chỉ vẽ icon cố định. Đây là nguyên nhân ảnh Apple có ở danh sách
nhưng không xuất hiện trong nhật ký; không phải database bị mất ảnh.

Với món cá nhân còn có lỗi dữ liệu: khi ghi nhật ký, backend bỏ `custom_food_id`,
chỉ giữ tên và dinh dưỡng. Bản sửa giữ ID nguồn cho lần ghi mới, không suy đoán
ảnh qua tên món vì hai món hoặc hai tài khoản có thể trùng tên.

## 1. Deploy backend và migration trước

Thực hiện trên máy học sinh/Railway đã triển khai, không cài lại PostgreSQL.
Branch của cả hai repo là `codex/railway-demo-setup`. Kiểm tra `git status` và
lưu thay đổi riêng trước khi pull; không xóa `.env`, `local.properties`, keystore
hoặc database. Giữ bản backup DB hiện có; nếu đã phát sinh dữ liệu mới, tạo thêm
backup theo [hướng dẫn vận hành](RAILWAY_OPERATIONS.md) trước khi nâng schema.

Railway → **App_Heathy_BE → Settings → Deploy → Pre-deploy Command** phải là:

```text
python -m alembic upgrade head
```

Đặt lệnh trước khi deploy commit mới. `deploy/railway-dashboard.json` chỉ là
bảng tham khảo, Railway không tự đọc file này. Backend vẫn dùng `DATABASE_URL`
trỏ tới **`apphealth_l18_import`**, giữ `SECRET_KEY` và volume `/data/food`.
Không sửa `PGUSER`, không đổi sang database cũ `apphealth` và không import lại dump.

Cập nhật repo backend trên máy học sinh, dừng nếu Git báo xung đột/lỗi:

```powershell
git -C 'D:\project-capstone\backend' status --short --branch
git -C 'D:\project-capstone\backend' switch codex/railway-demo-setup
git -C 'D:\project-capstone\backend' pull --ff-only origin codex/railway-demo-setup
git -C 'D:\project-capstone\backend' rev-parse HEAD
```

Railway build/deploy commit mới nhất của repo **App_Heathy_BE**. Nếu auto-deploy
đã bật thì theo dõi deployment vừa tạo; nếu tắt thì chọn deploy commit mới nhất.
Đối chiếu SHA, không chỉ redeploy một image cũ. Chờ Pre-deploy và deployment đạt.

Kiểm tra HTTP từ PowerShell:

```powershell
Invoke-RestMethod 'https://appheathybe-production.up.railway.app/health'
Invoke-RestMethod 'https://appheathybe-production.up.railway.app/ready'
Set-Location -LiteralPath 'D:\project-capstone\railway-check'
railway ssh --service App_Heathy_BE -i "$env:USERPROFILE\.ssh\railway_migrate_20261204"
```

Trong container API, chạy:

```bash
python -m alembic current
python -m alembic heads
python -m app.diagnostics
exit
```

Current và heads phải cùng **`20261208_0017`**; diagnostics phải kết nối đúng
**`apphealth_l18_import`**. Migration chỉ thêm cột nullable
`food_logs.custom_food_id` và khóa ngoại `ON DELETE SET NULL`; không đổi số liệu,
xóa log, seed lại món hoặc sửa các revision cũ. Không dùng `stamp head` để bỏ qua.
Nếu Pre-deploy lỗi, đọc log và xử lý lỗi đó trước khi tiếp tục; APK mới cần API mới.

## 2. Pull frontend, ký và cài APK 0.1.2

```powershell
git -C 'D:\project-capstone\frontend' status --short --branch
git -C 'D:\project-capstone\frontend' switch codex/railway-demo-setup
git -C 'D:\project-capstone\frontend' pull --ff-only origin codex/railway-demo-setup
```

Android Studio → mở `D:\project-capstone\frontend` → Sync Gradle. Giữ hai URL
`HEALTH_API_BASE_URL`, `HEALTH_API_RELEASE_BASE_URL` là
`https://appheathybe-production.up.railway.app/` và Web Client ID đang dùng.

**Build → Generate Signed App Bundle or APK → APK → chọn keystore cũ**
`D:\apphealth-signing\apphealth-release.jks`, alias `apphealth` → **release** →
build. Cài APK mới lên điện thoại bằng cùng chữ ký; không cần gỡ bản cũ.
Trong thông tin ứng dụng phải thấy **0.1.2**, versionCode **3**. Chỉ deploy
backend sẽ không thay giao diện trong APK đã cài.

## 3. Kiểm tra trên điện thoại

1. Mở nhật ký cũ có Apple hoặc món catalog có ảnh: ảnh phải xuất hiện, không cần
   ghi lại món. Trang chủ → các món gần đây cũng hiển thị ảnh.
2. Thêm một món catalog có ảnh vào nhật ký, thoát/mở lại app và đổi ngày quay lại:
   ảnh và số liệu phải đúng.
3. Tạo món cá nhân có ảnh, thêm vào nhật ký sau khi backend đã cập nhật. Đăng xuất/
   đăng nhập lại: ảnh vẫn đúng. Một tài khoản khác không đọc được ảnh log này.
4. Sửa gram/giờ ăn: dinh dưỡng cập nhật theo dữ liệu đã ghi, ảnh vẫn theo đúng món.
   Xóa món cá nhân: log và số liệu cũ vẫn còn, ảnh trở về icon khi nguồn đã bị xóa.

Ảnh lấy từ nguồn món hiện tại, không phải bản sao ảnh ở thời điểm ăn. Món catalog
ngừng hoạt động vẫn có ảnh trong nhật ký của chủ log nếu tệp còn tồn tại. Món
không có ảnh, nguồn đã xóa, ảnh đang lỗi mạng, log AI/thủ công và **log cá nhân cũ
không còn ID nguồn** giữ icon dự phòng. Không tự ghép tên hoặc sửa lịch sử để gắn
nhầm ảnh; món cá nhân ghi mới sẽ có liên kết. Ảnh chụp AI ban đầu chưa được lưu
thành ảnh món cá nhân bởi bản sửa này.

Android dùng chung bộ tải ảnh ở danh sách, nhật ký và Trang chủ, tối đa 3 request
ảnh đồng thời để dành kết nối cho dữ liệu khác. API mới
`GET /api/v1/food-logs/{id}/image` kiểm tra chủ log và chủ ảnh món cá nhân;
response nhật ký thêm trường `custom_food_id` tùy chọn. Không cần key hay dịch vụ mới.
