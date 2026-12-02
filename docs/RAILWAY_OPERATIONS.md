# Bật/tắt demo, backup và phục hồi

**Chỉ dành cho máy học sinh trong giai đoạn B. Các lệnh cloud chưa được chạy ở giai đoạn A.** Đọc [runbook](RAILWAY_DEPLOY_STUDENT.md) và đối chiếu project/environment/service trước mọi thay đổi.

## 1. Trước mỗi buổi demo

Ở Dashboard xác nhận gói, hạn credit, Usage, cảnh báo và hard limit. Kiểm tra DB có deployment chạy; API `/ready` trả ok; web `/healthz` trả ok nếu dùng. Thử một lượt đăng nhập, mở ảnh và một yêu cầu AI. Xác nhận email reset và Google trước buổi demo nếu cần trình bày. Chuẩn bị APK đã ký đúng phiên bản và hồ sơ demo có lịch sử vài ngày.

Làm trước 15–30 phút để xử lý cold start/quota. Không đổi code hoặc khóa ký trong buổi bảo vệ. Không dùng cron ping để né serverless.

## 2. Tiết kiệm bằng Serverless

Trong mỗi HTTP service → Settings → Deploy → Serverless, bật nếu gói/UI hỗ trợ. Dịch vụ tự ngủ khi không có outbound traffic đủ lâu và thức khi có request. DB connections, pool, telemetry hoặc request khác có thể giữ service thức; không coi việc đã bật checkbox là bằng chứng mọi tài nguyên đã ngừng tính tiền. Lần đầu có thể chậm hoặc 502; chỉ warm-up GET rồi thao tác ghi sau khi API sẵn sàng. Xem [Serverless](https://docs.railway.com/deployments/serverless).

Backend hiện dùng connection pool; nếu Metrics cho thấy không ngủ đúng nhu cầu, dùng thao tác dừng deployment rõ ràng ở mục 3 thay vì sửa logic nghiệp vụ hoặc giả định DB cũng ngủ theo API.

## 3. Dừng chủ động và bật lại

**Dừng:** chốt thao tác đang ghi → sao lưu nếu có dữ liệu cần giữ → Dashboard từng service → Deployments → menu deployment đang chạy → **Remove deployment**. Dừng web/API trước, DB sau. Đây là thao tác dừng deployment, **không phải Delete Service, Delete Project hoặc Delete Volume**. Giữ nguyên source, variables, domain và volume. Dừng DB khi API vẫn đang dùng sẽ làm API lỗi 503/500.

**Bật:** Dashboard service DB → tạo lại deployment từ cùng image/source, giữ đúng volume/PGDATA → đợi ready → redeploy API từ branch/SHA đã kiểm chứng → đợi migration và `/ready` → bật web. Menu Redeploy hoặc triển khai lại từ source hiện cấu hình được dùng khi deployment cũ không còn action tương ứng. Không đổi Source sang main bằng Command Palette mặc định nếu bản chuẩn bị ở branch khác.

CLI tùy chọn trên máy học sinh đã link đúng project: `railway status`, sau đó `railway redeploy --service apphealth-api`. Đọc xác nhận thay vì dùng `--yes`. `railway down` là remove deployment mới nhất, không phải thao tác vô hại để thử và không phải xóa toàn bộ phí. Luồng chính dùng Dashboard để dễ thấy đúng service/volume.

**Kiểm chứng:** sau mỗi lần bật kiểm tra current, `/ready`, một ảnh upload và một bản ghi nhật ký cũ. Không dùng script xóa volume để tiết kiệm phí. [Deployment actions](https://docs.railway.com/deployments/deployment-actions), [redeploy](https://docs.railway.com/cli/redeploy).

Compute đã dừng vẫn có thể còn phí volume, backup và mức tối thiểu gói. Hobby không trở thành 0 USD chỉ vì dừng mọi service. Dùng Usage để xác nhận; không hứa trần chi phí khi chưa biết mức sử dụng. [Billing](https://docs.railway.com/pricing/understanding-your-bill).

## 4. Backup nhất quán, không mở DB public

Luồng dưới dùng công cụ trong container và Railway volume file transfer, không cần PostgreSQL local. Chỉ dành cho dữ liệu demo được phép sao lưu. Nên bật volume backups theo gói, nhưng luôn có thêm bản sao ngoài project.

### 4.1. Chuẩn bị phiên backup

**PowerShell máy học sinh, repo BE đã link:**

```powershell
railway status
$backupRoot = Read-Host 'Thư mục NGOÀI repo để lưu backup riêng tư'
$backupFolder = Join-Path $backupRoot (Get-Date -Format 'yyyyMMdd-HHmmss')
New-Item -ItemType Directory -Path $backupFolder -Force | Out-Null
railway volume list
```

Đối chiếu tên/ID DB volume và API volume trên Dashboard. Đặt API variable `MAINTENANCE_MODE=true`, Apply/redeploy và chờ deployment mới healthy; xác nhận API nghiệp vụ trả 503 còn `/ready` trả 200. Dừng web nếu muốn, giữ API/DB chạy để CLI có thể truy cập volume qua service. Không cho ai thực hiện thao tác DB/ảnh qua SSH trong lúc này. DB và ảnh được backup khi không có ghi/xóa nên không lệch reference. API bảo trì vẫn tính compute.

### 4.2. Dump database

```powershell
railway ssh --service apphealth-db
```

**Trong shell Linux DB**, dùng pg_dump 17 đã có trong image PostgreSQL 17:

```sh
pg_dump --version
pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f /var/lib/postgresql/data/apphealth-backup.dump
pg_restore --list /var/lib/postgresql/data/apphealth-backup.dump
exit
```

Lệnh ghi file dump riêng bên ngoài thư mục PGDATA con; không chép thẳng file dữ liệu PostgreSQL đang chạy. Không truyền password trên command line. `pg_restore --list` phải đọc được danh sách, chưa phải phép thử restore.

**Trở lại PowerShell:**

```powershell
$dbVolume = Read-Host 'ID hoặc tên volume apphealth-db-data vừa đối chiếu'
railway volume files --volume $dbVolume download /apphealth-backup.dump (Join-Path $backupFolder 'apphealth.dump')
if ($LASTEXITCODE -ne 0) { throw 'Download dump failed' }
```

Đường dẫn volume file transfer tính từ root volume; root mount DB chứa `apphealth-backup.dump`. CLI hỗ trợ prompt chọn volume nếu chưa biết tên. Không redirection stdout nhị phân bằng `>` trong Windows PowerShell 5.1 vì có thể đổi mã và làm hỏng dump. [Volume CLI](https://docs.railway.com/cli/volume).

### 4.3. Tải ảnh và lưu metadata

API đang chạy ở maintenance mode với volume gắn sẵn. Trong PowerShell:

```powershell
$mediaVolume = Read-Host 'ID hoặc tên volume apphealth-food-media đã đối chiếu'
railway volume files --volume $mediaVolume download / (Join-Path $backupFolder 'food-media')
if ($LASTEXITCODE -ne 0) { throw 'Download media failed' }
Get-ChildItem -LiteralPath $backupFolder -File -Recurse | Get-FileHash -Algorithm SHA256 |
    Select-Object Path,Hash | Export-Csv -NoTypeInformation -Encoding UTF8 -LiteralPath (Join-Path $backupFolder 'sha256.csv')
```

Kiểm tra ảnh được tải, dump có kích thước hợp lý. Lưu branch/SHA, migration current, PostgreSQL major, thời điểm, tên project/environment/volume cùng backup. Không export biến môi trường/secret vào file metadata. Giữ keystore/secret trong kho riêng có quyền phù hợp, không nằm trong Git.

Đặt lại `MAINTENANCE_MODE=false`, Apply/redeploy rồi thử đọc/ghi theo checklist. Bản dump còn trên DB volume và bản sao ngoài project đều phải được bảo vệ; dọn bản dump cũ chỉ sau khi đã xác minh bản ngoài và được phép, không xóa thư mục PGDATA.

## 5. Diễn tập restore vào môi trường riêng

Việc tạo tài nguyên restore có thể phát sinh tiền: xác nhận ngân sách và đặt tên rõ `apphealth-restore-test`. Không chọn volume chính, không duplicate bằng cách dùng chung volume gốc.

1. Tạo DB **trống** PostgreSQL 17 với password mới và volume riêng theo runbook; đặt tên `apphealth-restore-db` trong môi trường/project riêng.
2. Trên máy học sinh link đúng project/environment restore; chạy `railway status`, đối chiếu IDs. Dừng nếu còn hiển thị môi trường chính.
3. Upload dump tới volume DB restore, không phải volume chính:

```powershell
$restoreVolume = Read-Host 'ID volume RESTORE mới, không phải volume demo chính'
$restoreDump = Read-Host 'Đường dẫn file apphealth.dump đã kiểm tra checksum'
railway volume files --volume $restoreVolume upload $restoreDump /restore.dump
if ($LASTEXITCODE -ne 0) { throw 'Upload restore dump failed' }
railway ssh --service apphealth-restore-db
```

4. Trong shell DB restore, xác nhận là DB mới và trống trước lệnh ghi. Không chạy `--clean` trên DB chính:

```sh
psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c 'select current_database(), version();'
psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c '\dt'
pg_restore --exit-on-error --no-owner --no-privileges -U "$POSTGRES_USER" -d "$POSTGRES_DB" /var/lib/postgresql/data/restore.dump
exit
```

5. Tạo API restore cùng SHA, trỏ DB restore, volume ảnh **mới** và secret test mới. Chưa deploy API trước restore DB để tránh pre-deploy tạo bảng trùng. Upload nội dung `food-media` vào root volume ảnh mới, kiểm tra tên file không bị thêm một lớp thư mục.
6. Deploy API restore; pre-deploy chỉ nâng revision còn thiếu. Kiểm tra `/ready`, migration, đăng nhập bằng tài khoản demo được phép, đọc nhật ký và ảnh.
7. Ghi kết quả restore thực tế. Xóa tài nguyên thử chỉ sau khi chủ tài khoản xác nhận đúng IDs và không còn cần; không đưa lệnh xóa tự động vào script.

Nếu major DB khác, cần chọn client pg_dump/pg_restore đúng và kế hoạch tương thích; không trỏ image PostgreSQL 17 vào data directory major khác.

## 6. Rollback code và kết thúc đồ án

Rollback image không rollback schema hoặc file media. Railway có thể khôi phục cả image và variables cũ khi rollback; kiểm tra lại secret, DB reference và volume trước khi dùng. Các thay đổi chuẩn bị deploy này không thêm schema revision, nhưng mọi cập nhật sau vẫn phải kiểm tra tương thích với DB hiện tại.

Khi kết thúc: backup và thử restore → lưu APK/keystore đúng chỗ → ghi SHA → chủ tài khoản xác nhận tài nguyên cần giữ/xóa → mới xử lý service/volume/project và subscription theo Dashboard. Xóa volume/DB làm mất dữ liệu; thao tác này không thuộc bước tắt demo hằng ngày. Kiểm tra Usage/Billing sau cùng thay vì chỉ nhìn service đã offline.
