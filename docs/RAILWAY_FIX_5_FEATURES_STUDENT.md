# Sửa và nghiệm thu 5 tính năng trên Railway + APK — 07/12/2026

**Cập nhật 08/12:** nếu dùng source mới nhất, làm [bản sửa ảnh nhật ký](DIARY_FOOD_IMAGES_20261208.md)
trước: Pre-deploy phải chạy migration `20261208_0017`, APK mới là **0.1.2**.

Tài liệu tiếp nối hệ thống **đã deploy**, không cài backend từ đầu. Thực hiện trên
**máy học sinh**. Repo có sẵn tại `D:\project-capstone\backend` và
`D:\project-capstone\frontend`. Project Railway `proactive-delight`, environment
`production`, API `App_Heathy_BE`, PostgreSQL `apphealth-db`.

API: `https://appheathybe-production.up.railway.app/`.
Database có dữ liệu cần dùng: **`apphealth_l18_import`** — ký tự sau `_` là chữ L thường.
Giữ DB Docker local `apphealth_l18` và DB Railway cũ làm phương án dự phòng.

## 1. Cập nhật code và deploy đúng commit backend

Đầu tiên kiểm tra thay đổi chưa lưu trong hai repo, tại PowerShell:

```powershell
$studentFolder = 'D:\project-capstone'
git -C "$studentFolder\backend" status --short --branch
git -C "$studentFolder\frontend" status --short --branch
```

Nếu có file `M`, `A`, `D` hoặc `??`, lưu/cất thay đổi của mình trước khi pull;
không dùng `reset --hard`, không xóa `.env`, `local.properties` hoặc keystore.
Khi working tree sạch, thực hiện từng nhóm, dừng nếu Git báo lỗi:

```powershell
git -C "$studentFolder\backend" fetch origin
git -C "$studentFolder\backend" switch codex/railway-demo-setup
git -C "$studentFolder\backend" pull --ff-only origin codex/railway-demo-setup
git -C "$studentFolder\backend" rev-parse HEAD
```

```powershell
git -C "$studentFolder\frontend" fetch origin
git -C "$studentFolder\frontend" switch codex/railway-demo-setup
git -C "$studentFolder\frontend" pull --ff-only origin codex/railway-demo-setup
git -C "$studentFolder\frontend" rev-parse HEAD
```

Railway → **App_Heathy_BE → Settings → Source**: repo `App_Heathy_BE`, branch
`codex/railway-demo-setup`. Kiểm tra deployment mới dùng đúng SHA của branch.
Nếu bật tự deploy, push vào branch sẽ kích hoạt deployment; nếu không, chọn
deploy commit mới nhất từ source. Redeploy một deployment cũ không phải bằng chứng
đã lấy code mới. Đợi thành công trước khi chạy lệnh chẩn đoán bên dưới.

Giữ `DATABASE_URL`, `SECRET_KEY`, các volume và cấu hình production đang hoạt động.
Đợt sửa 5 tính năng ngày 07/12 không thêm migration. Source ngày 08/12 trở đi có
head `20261208_0017`; đặt Pre-deploy `python -m alembic upgrade head` trước deploy.

Kiểm tra nhanh từ PowerShell, không thêm `:8080` vào URL công khai:

```powershell
Invoke-RestMethod 'https://appheathybe-production.up.railway.app/health'
Invoke-RestMethod 'https://appheathybe-production.up.railway.app/ready'
```

Hai URL trả OK chỉ chứng minh API/DB có thể phản hồi, chưa chứng minh đúng database,
Google, email và AI hoạt động.

## 2. Xác nhận API thực sự kết nối đúng database

Trong PowerShell máy học sinh:

```powershell
Set-Location -LiteralPath 'D:\project-capstone\railway-check'
railway status
railway ssh --service App_Heathy_BE -i "$env:USERPROFILE\.ssh\railway_migrate_20261204"
```

Nếu chưa link đúng project/environment, chạy `railway link` tại thư mục này rồi
chọn `proactive-delight` → `production` → `App_Heathy_BE`. SSH key trên là key
đã tạo trong quá trình chuyển DB; nếu đã đổi key, dùng đường dẫn key hiện tại.

Khi prompt trở thành Linux `/app#`, chạy **trong container API**:

```bash
python -m app.diagnostics
python -m alembic current
python -m alembic heads
```

Lệnh `app.diagnostics` chỉ đọc cấu hình/DB, không gọi AI nếu không có `--probe-ai`,
không in mật khẩu, JWT secret, provider key, reset code hoặc nội dung tài khoản.
Kiểm tra:

| Trường | Kết quả cần có |
|---|---|
| `service` | `App_Heathy_BE` nếu Railway cung cấp biến này |
| `commit` | SHA deployment mới nếu biến Railway có sẵn; đối chiếu thêm dashboard |
| `maintenance_mode` | `false` |
| `database.connected` | `true` |
| `database.current_database` | **`apphealth_l18_import`** |
| `database.migration` | chứa `20261208_0017` khi dùng source mới nhất |
| `database.missing_tables` | `[]` |
| `media.directory_exists`, `media.writable` | `true` |
| `ai.key_present` | `true` nếu dùng AI |
| `mail.configured` | `true` nếu dùng quên mật khẩu; chưa chứng minh email giao thành công |

Số lượng user/món có thể tăng sau khi bạn dùng app; không ép về số liệu cũ.
Khi vừa import đã kiểm tra được 5 user và 105 món danh mục; đây chỉ là mốc đối chiếu.

Nếu API trỏ nhầm DB, sửa **Variables của App_Heathy_BE**, không phải service DB:

Các bản ghi mới tạo có thể đang nằm ở database mà API đang trỏ tới. Ghi lại tên DB
trong báo cáo và giữ nguyên DB đó trước khi sửa kết nối. Đổi URL sang DB import
không tự chuyển các bản ghi đã phát sinh ở DB khác; cần đối chiếu/backup riêng nếu
muốn hợp nhất sau này, vì ID người dùng giữa hai DB có thể khác nhau.

```text
DATABASE_URL=postgresql://${{apphealth-db.PGUSER}}:${{apphealth-db.PGPASSWORD}}@${{apphealth-db.PGHOST}}:${{apphealth-db.PGPORT}}/apphealth_l18_import
```

Đây là giá trị dùng reference Railway, không gõ mật khẩu vào URL rồi chia sẻ.
Nếu đang reference `apphealth-db.DATABASE_URL` và URL đó đã trỏ đúng DB thì giữ nguyên.
Apply/Deploy thay đổi, SSH lại và chạy lại báo cáo. Không đổi `POSTGRES_USER`,
`POSTGRES_PASSWORD`, `PGDATA` hoặc xóa volume để xử lý chuyện chọn nhầm database.
Không chạy `stamp`, downgrade hoặc import lại chỉ vì một bảng đang trống.

Gõ `exit` để về PowerShell trước khi chạy lệnh Windows.

## 3. Đăng nhập Google: đối chiếu Web ID + chữ ký APK release

Chọn được tài khoản rồi quay về đứng yên chưa đủ để kết luận lỗi backend. Code cũ
im lặng khi Google trả `GetCredentialCancellationException`; code mới hiện thông báo
và ghi log giai đoạn, không ghi ID token hay email. Cấu hình OAuth vẫn cần làm thật.

1. Mở [Google Cloud Console](https://console.cloud.google.com/), chọn project chứa
   OAuth client đang dùng. Vào **Google Auth Platform → Clients** (giao diện cũ:
   APIs & Services → Credentials).
2. Giữ/tạo **OAuth client loại Web application**. Copy **Client ID** public của Web
   client vào `GOOGLE_WEB_CLIENT_ID` tại **App_Heathy_BE → Variables**.
   Không copy Client secret, Android Client ID hoặc SSH fingerprint vào trường này.
3. Trên máy học sinh, mở `D:\project-capstone\frontend\local.properties`, giữ
   `sdk.dir`, đặt `GOOGLE_WEB_CLIENT_ID` **trùng chính xác Web Client ID ở server**.
   File này không được Git theo dõi nên pull repo không tự mang giá trị sang máy khác.
4. Đọc SHA-1 của **keystore release đã ký APK**, từ PowerShell:

```powershell
& 'C:\Program Files\Android\Android Studio\jbr\bin\keytool.exe' -list -v -keystore 'D:\apphealth-signing\apphealth-release.jks' -alias apphealth
```

Nhập mật khẩu keystore khi được hỏi; giữ dòng **SHA1**. Đây là chữ ký ứng dụng,
khác với SHA256 của SSH key hoặc SHA256 hash file APK.

5. Trong cùng Google Cloud project, giữ/tạo **OAuth client loại Android** có:
   package name **`com.app_health.app`**, SHA-1 release vừa đọc. Debug dùng chữ ký
   khác; cấu hình debug chạy được không chứng minh release đã đăng ký.
6. Hoàn tất Branding/Audience theo yêu cầu Console. Nếu project giới hạn người dùng
   thử nghiệm, thêm đúng email demo vào danh sách cho phép. Điện thoại phải có
   Internet và Google Play services hoạt động.
7. Apply/Deploy Web Client ID trên API nếu có đổi. Build/cài APK mới theo mục 7
   sau khi đổi `local.properties`; đổi Client ID trong file không sửa được APK cũ.
8. Nếu email từng đăng ký mật khẩu và chưa liên kết Google: đăng nhập bằng mật khẩu
   → Tài khoản → Bảo mật tài khoản → Liên kết Google cùng email. API chủ ý trả 409
   cho đăng nhập Google chưa liên kết, tránh gộp nhầm danh tính. Không xóa user để né lỗi.

Nếu vẫn lỗi sau khi cài APK 0.1.1: Android Studio Logcat lọc
`package:com.app_health.app tag:HealthGoogle`, bấm Google một lần rồi xem:

| Log | Hướng kiểm tra |
|---|---|
| `stage=account_picker` | Credential Manager, package/SHA-1, Web ID, Google Play services; có thể chưa gọi API |
| `stage=backend_exchange http_status=401` | Web ID APK/server khác nhau, ID token không được chấp nhận |
| `stage=backend_exchange http_status=409` | dùng mật khẩu rồi liên kết Google như trên |
| `stage=backend_exchange http_status=503` | cấu hình Web ID hoặc kết nối xác minh Google tại server |
| `stage=load_identity` | token exchange đã qua; kiểm tra bước `/auth/me`, phiên và DB |
| `sign_in_completed version=0.1.1` | hoàn tất flow Google ở client; kiểm tra user/role hiển thị |

Nguồn: [Google — Client authentication/SHA-1](https://developers.google.com/android/guides/client-auth),
[Android — Credential Manager và xác minh token tại server](https://developer.android.com/identity/sign-in/credential-manager-siwg-implementation).

## 4. Quên mật khẩu: cấu hình email thật trên Railway

Backend đã có gửi mã qua SMTP và Resend HTTPS. Tuy nhiên **Railway Free/Trial/Hobby
chặn SMTP**; SMTP chạy local không tự hoạt động trên những gói này.
[Chính sách outbound email của Railway](https://docs.railway.com/networking/outbound-networking).

Với môi trường demo hiện tại, thực hiện:

1. Đăng nhập [Resend](https://resend.com/), tạo API key gửi email.
2. Nếu demo bằng chính email chủ tài khoản Resend, có thể dùng sender thử
   `onboarding@resend.dev`. Sender này chỉ gửi thử đến email của chính tài khoản
   Resend. Muốn gửi cho email khác, xác minh domain sở hữu trong Resend và dùng
   địa chỉ From thuộc domain đó; chờ trạng thái verified.
   [Giới hạn sender thử của Resend](https://resend.com/docs/knowledge-base/403-error-resend-dev-domain).
3. **App_Heathy_BE → Variables**, đặt các giá trị sau (không đặt ở `apphealth-db`):

| Biến | Giá trị |
|---|---|
| `MAIL_PROVIDER` | `resend` |
| `RESEND_API_KEY` | key thật được copy trực tiếp từ Resend, không gửi vào chat/Git |
| `MAIL_FROM_EMAIL` | `onboarding@resend.dev` cho thử đúng email chủ; hoặc sender domain đã verified |

4. Apply/Deploy. Chạy `python -m app.diagnostics` trong API: mail provider là
   `resend`, configured là `true`. Biến SMTP còn lại không được dùng khi chọn Resend;
   không cần thay SMTP local trên laptop.
5. Trên APK: dùng email **có tài khoản mật khẩu** trong DB cloud → Quên mật khẩu
   → yêu cầu mã một lần → kiểm tra Inbox/Spam. Tài khoản chỉ có Google chưa thêm
   mật khẩu sẽ không được gửi mã ở flow này.
6. Xem Resend email logs để biết accepted/delivered/bounced/rejected. Log API có
   `Password reset email accepted by provider` chỉ nghĩa provider đã nhận yêu cầu;
   không đảm bảo đã vào Inbox. `delivery failed` kèm upstream 403 thường cần kiểm
   tra sender/quyền key/người nhận thử; 429 cần kiểm tra hạn mức.
7. Mã gồm 8 chữ số, có hạn theo cấu hình (mặc định 15 phút), dùng một lần.
   Nếu xin mã mới thì mã cũ hết hiệu lực; đợi cooldown mặc định 60 giây khi xin lại.
8. Đặt mật khẩu mới → đăng nhập bằng mật khẩu mới; thử lại mã cũ phải thất bại.

HTTP 202 ở bước yêu cầu mã là phản hồi có điều kiện để không tiết lộ email nào
có tài khoản, **không phải bằng chứng đã gửi mail thành công**. Không đưa reset code
vào log hoặc gửi ảnh chụp mã cho người khác.

## 5. Chat tư vấn bữa ăn: cấu hình và kiểm tra Groq

Ảnh báo HTTP 502 cho biết request lỗi nhưng không xác định duy nhất do key, model,
hạn mức hay JSON. Code mới bỏ `reasoning_format` ép lên mọi model; tách lỗi an toàn
và giữ nguyên nhân trong lịch sử để APK không thay bằng thông báo chung.

1. Mở **App_Heathy_BE → Variables**. Copy key **Groq** đang chạy được local sang
   `GROQ_API_KEY`. Không copy toàn bộ `.env`; giữ DB và JWT secret production riêng.
   `GEMINI_API_KEY` không được adapter AI hiện tại sử dụng; Gemini key không thay cho Groq key.
2. Kiểm tra `GROQ_MODEL` và `GROQ_VISION_MODEL` là model thực sự có trong tài khoản
   Groq, được phép dùng và hỗ trợ JSON; vision phải hỗ trợ ảnh.
   Tại ngày đối chiếu 07/12/2026, tài liệu Groq liệt kê `qwen/qwen3.8-27b` hỗ trợ
   text, ảnh và JSON mode. Có thể đặt cả hai biến bằng model này nếu tài khoản có quyền.
   Không thay model đang tốt chỉ để đổi tên; kiểm tra catalog/quyền/hạn mức trước.
   [Model](https://console.groq.com/docs/models) · [Vision](https://console.groq.com/docs/vision).
3. Apply/Deploy. Trong container **API**, chủ động chạy:

```bash
python -m app.diagnostics --probe-ai
```

Lệnh có cờ này thực hiện **hai request AI tổng hợp** (chat ngắn + ảnh trắng), dùng
hạn mức provider, không dùng câu hỏi/hồ sơ/ảnh của người dùng và không ghi app DB.
Mỗi probe trả `ok: true` khi adapter nhận đúng JSON schema. Không in nội dung model.

| `kind` khi probe lỗi | Cách xử lý |
|---|---|
| `not_configured` | thiếu/rỗng `GROQ_API_KEY` trong API |
| `authentication` | key hết hiệu lực/sai provider hoặc không có quyền; kiểm tra Groq Console |
| `model_unavailable` | model sai tên, ngừng cung cấp hoặc tài khoản không được truy cập |
| `rate_limited` | hạn mức/quota hoặc gửi quá nhanh; xem Usage/limits của Groq, chờ rồi thử |
| `request_rejected` | kiểm tra model hỗ trợ ảnh/JSON và kích thước payload; xem metadata `upstream_status_code` |
| `timeout`, `connection`, `provider_unavailable` | kết nối từ server/provider; thử lại sau, không liên tục bấm gửi |
| `invalid_response`, `empty_response`, `truncated_response` | model không trả kết quả đúng schema hoặc bị cắt; thử prompt ngắn/ít món, kiểm tra model trong Playground |

Log không in raw provider response vì có thể chứa dữ liệu riêng tư/key. Có thể
đối chiếu [mã lỗi Groq](https://console.groq.com/docs/errors) và request logs trong
tài khoản provider; không gửi raw headers/token/ảnh base64 vào chat hỗ trợ.

4. Khi probe qua: đăng nhập APK → hoàn tất hồ sơ thể chất → hỏi một câu ngắn.
   Sau đó thử hỏi tiếp về bữa vừa gợi ý. Prompt chat đã yêu cầu **tiếng Việt có dấu**
   cho answer, suggestions, follow-up và disclaimer, kể cả lịch sử cũ bằng tiếng Anh.
   Bản trả lời cũ trong DB không tự dịch; phải gửi câu hỏi mới sau deploy.
5. AI app có giới hạn mặc định 5 request/phút/người dùng. Khi bị 429 của app, đợi
   một phút. Không tăng worker hoặc tự retry POST để né hạn mức/tạo request trùng.

`/health` thành công vẫn có thể chat lỗi: health không gọi provider.

## 6. Chụp/chọn ảnh và lưu bữa ăn

Ảnh đính kèm cho thấy đã đưa ảnh vào app được; lỗi nằm ở bước phân tích hoặc nhận
kết quả. Vẫn kiểm tra quyền Camera khi thử camera thật trên APK mới.

1. Hoàn tất cấu hình/probe cả **chat và photo** tại mục 5. Chat qua chưa chứng minh
   vision qua vì `GROQ_VISION_MODEL` có thể khác.
2. Trên APK 0.1.1, chụp/chọn một ảnh rõ một món → Phân tích ảnh. Khi provider lỗi,
   xem thông báo mới trong kết quả và log `Groq request failed`/`response rejected`
   của đúng deployment API. Với ảnh lỗi cũ, phân tích lại để có metadata mới.
3. Kiểm tra tên món, mô tả, lưu ý bằng tiếng Việt; sửa số liệu nếu cần.
   Lần sửa prompt phân tích ảnh trước đã có trong code, không cần đổi lại.
4. Chọn bữa ăn/ngày → nhấn **Lưu vào nhật ký**. Phân tích ảnh không tự tạo món danh
   mục hoặc tự ghi nhật ký; chỉ bấm phân tích thì có bản ghi `ai_interactions`.
5. Sau xác nhận, xem `food_logs` của đúng user/ngày; quay ra nhật ký và tải lại.

Database dump không chứa file ảnh JPEG trên ổ đĩa. Nếu món import có tên ảnh nhưng
ảnh mất, cần sao chép các file media tương ứng sang volume API `/data/food` theo
hướng dẫn backup/restore. Không đổ file ảnh vào volume PostgreSQL.

## 7. Build và cài APK cập nhật — chỉ redeploy backend là chưa đủ

Thay đổi giao diện/Google/error handling nằm trong FE, bản này là **0.1.1,
versionCode 2**. APK 0.1.0 đang cài không tự lấy code Kotlin từ Git/Railway.

1. Mở Android Studio project `D:\project-capstone\frontend`, Gradle JDK **21**.
2. Trong `local.properties`, giữ SDK path và Web Client ID đúng, hai URL:

```properties
HEALTH_API_BASE_URL=https://appheathybe-production.up.railway.app/
HEALTH_API_RELEASE_BASE_URL=https://appheathybe-production.up.railway.app/
```

3. Sync Gradle. Build → Generate Signed App Bundle or APK → **APK** → dùng
   **keystore đã có** `D:\apphealth-signing\apphealth-release.jks`, alias `apphealth`,
   nhập mật khẩu tại wizard → chọn **release** → Create/Finish.
   Không tạo key mới mỗi lần build; cần cùng key để cập nhật app đã cài và khớp OAuth.
4. Khi build thành công, dùng **Locate** lấy đúng APK vừa tạo. Nếu cần tìm bằng
   PowerShell:

```powershell
Get-ChildItem -Path 'D:\project-capstone\frontend\app\release\*.apk','D:\project-capstone\frontend\app\build\outputs\apk\release\*.apk' -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending |
    Select-Object FullName, Length, LastWriteTime
```

5. Kiểm tra chữ ký file APK thực tế (không cần nhập mật khẩu keystore):

```powershell
$apkPath = Read-Host 'Dán đường dẫn đầy đủ tới APK vừa được Locate'
if (-not (Test-Path -LiteralPath $apkPath -PathType Leaf)) { throw 'Không tìm thấy APK' }
$signerTool = Get-ChildItem -LiteralPath "$env:LOCALAPPDATA\Android\Sdk\build-tools" -Directory |
    ForEach-Object { Join-Path $_.FullName 'apksigner.bat' } |
    Where-Object { Test-Path -LiteralPath $_ } |
    Select-Object -First 1
if (-not $signerTool) { throw 'Chưa tìm được Android SDK Build Tools/apksigner' }
& $signerTool verify --verbose --print-certs $apkPath
if ($LASTEXITCODE -ne 0) { throw 'Xác minh chữ ký APK thất bại' }
Get-FileHash -LiteralPath $apkPath -Algorithm SHA256
```

Đối chiếu **certificate SHA-1 digest** với Android OAuth client; SHA256 hash file
chỉ dùng phân biệt file build/copy, không phải SHA-1 cấu hình Google.

6. Copy APK mới sang Download trên điện thoại, mở để **cập nhật** app hiện có.
   Kiểm tra App info/version là **0.1.1**. Nếu vẫn 0.1.0, chưa cài được bản mới.
   Khi trình cài yêu cầu quét bảo vệ, đọc kết quả quét của thiết bị trước khi tiếp tục.
7. Đăng xuất/đăng nhập lại bằng user cloud. Không đổi `SECRET_KEY` nữa chỉ để thử
   lỗi AI/Google; đổi key sẽ làm các phiên JWT cũ không còn hợp lệ.

Không cần deploy FE Android lên Railway hay đưa key provider vào APK. Khi chỉ đổi
cấu hình provider tại server thì deploy API đủ; khi đổi Kotlin/URL/Web ID đã đóng
gói trong app thì phải build và cài APK mới như lần này.

## 8. Kiểm tra đăng ký, tạo món và vận động có lưu thật

Trong code hiện tại cả ba API đều commit DB. Test mới đã ghi bằng request API rồi
đọc lại qua SQLAlchemy session khác. Chưa thể dùng kết quả đó để khẳng định APK
đang cài gọi đúng deployment, nên vẫn cần bước đối chiếu thật này.

| Thao tác trong app | Bảng cần xem |
|---|---|
| Đăng ký email mới | `users` (đăng nhập lại tài khoản cũ không tạo thêm dòng) |
| Tạo món cá nhân | `user_foods`, không phải danh mục `foods` |
| Thêm món vào nhật ký/xác nhận ảnh | `food_logs` |
| Thêm vận động chọn sẵn hoặc thủ công | `activity_logs`, không phải `activity_types` |
| Admin tạo món/vận động danh mục | `foods` / `activity_types` |
| Hỏi AI / phân tích ảnh | `ai_interactions`; không tự lưu món vào nhật ký |

1. Đảm bảo mục 2 đã hiện `current_database=apphealth_l18_import`.
2. Railway → apphealth-db → Database → Data: dùng DB này, mở đúng bảng và refresh.
   Đây không phải ô nhập SQL chung; không nhập `SELECT ...` vào ô filter bảng.
3. Hoặc kiểm tra từ SSH DB, tại PowerShell:

```powershell
Set-Location -LiteralPath 'D:\project-capstone\railway-check'
railway ssh --service apphealth-db -i "$env:USERPROFILE\.ssh\railway_migrate_20261204"
```

Trong shell Linux DB, chạy câu lệnh **chỉ đọc**:

```bash
psql -X -U "$POSTGRES_USER" -d apphealth_l18_import -v ON_ERROR_STOP=1 -P pager=off -c "
SELECT current_database();
SELECT 'users' AS table_name, COUNT(*) AS rows FROM public.users
UNION ALL SELECT 'user_foods', COUNT(*) FROM public.user_foods
UNION ALL SELECT 'food_logs', COUNT(*) FROM public.food_logs
UNION ALL SELECT 'activity_logs', COUNT(*) FROM public.activity_logs;
SELECT id, full_name FROM public.users ORDER BY id DESC LIMIT 10;
SELECT id, user_id, name FROM public.user_foods ORDER BY id DESC LIMIT 10;
SELECT id, user_id, log_date, activity_name, duration_minutes FROM public.activity_logs ORDER BY id DESC LIMIT 10;
"
```

4. Ghi số lượng trước. Trên điện thoại tạo một user email chưa dùng, hoàn tất hồ
   sơ; tạo món tên dễ tìm như `Kiem tra cloud 0712`, thêm vận động. Chờ API phản
   hồi; nếu app báo lỗi/chưa rõ kết quả, đọc thông báo và tải lại, không coi là đã lưu.
5. Chạy SQL lại: user/món/vận động phải có ID mới, `user_id` cùng người vừa tạo.
   Đóng/mở app, đăng nhập lại; món/nhật ký phải đọc được. Có thể dùng 4G để chứng
   minh không dựa vào backend laptop.
6. Nếu không có dòng mới: đối chiếu **APK 0.1.1/URL build**, report API mục 2,
   thời điểm và status request trong log Railway, bảng/ngày/user đang xem. Mã 201
   là tạo thành công; 401 cần đăng nhập lại; 409 là trùng/xung đột; 422 là dữ liệu
   không hợp lệ; 5xx cần xem log server. Khi báo lỗi, gửi status/thời điểm/ID test,
   không gửi Bearer token hay mật khẩu.

Docker local và Railway là hai DB độc lập sau khi copy. Dữ liệu phát sinh trên
điện thoại dùng cloud không tự xuất hiện trong Docker, và ngược lại. Giữ local để
chạy dự phòng được; không cần sửa `DATABASE_URL` local thành cloud. APK trỏ Railway
cũng không tự chuyển sang laptop nếu server gặp lỗi.

## 9. Điều kiện chốt nghiệm thu

- [ ] Backend deployment đúng SHA branch, health/ready OK; report dùng DB import.
- [ ] APK đúng 0.1.1, đúng domain, đúng certificate SHA-1/Web ID.
- [ ] Google hoàn tất hoặc luồng email cũ đã liên kết Google; thử đăng nhập lại.
- [ ] Quên mật khẩu nhận mã qua email thật, đổi mật khẩu và đăng nhập mới thành công.
- [ ] Chat mới trả lời tiếng Việt, câu hỏi tiếp giữ được ngữ cảnh.
- [ ] Ảnh mới phân tích được, kết quả tiếng Việt; xác nhận xong có `food_logs`.
- [ ] Đăng ký/món cá nhân/vận động có dòng mới trong đúng các bảng cloud sau refresh.
- [ ] Thử trên 4G khi backend local đã tắt để kiểm chứng đường đi cloud.

Test tự động ở máy nguồn dùng SQLite cô lập và provider mock; không thay thế các
ô nghiệm thu thật trên. Không ai cần lấy mật khẩu/key của bạn để đọc báo cáo an toàn.

## 10. Tải ảnh báo Exceeded concurrency limit và tạo món Admin

Log `Exceeded concurrency limit` cùng HTTP 503 ở `/foods/{id}/image` là giới hạn
Uvicorn, xảy ra trước khi request đi vào API nghiệp vụ. Mức 8 trước đây quá thấp
cho nhiều kết nối ảnh/keep-alive. Bản sửa đọc `API_CONCURRENCY_LIMIT`, mặc định 32,
giới hạn giá trị 8..128; giữ một worker và các giới hạn auth/AI hiện có.

1. Deploy **commit backend mới nhất** của branch `codex/railway-demo-setup`.
2. Trong Variables của **App_Heathy_BE**, có thể đặt `API_CONCURRENCY_LIMIT=32`
   rồi Apply/Deploy. Nếu không đặt, code mới mặc định 32. Chỉ thêm biến vào image
   cũ không sửa được giá trị 8 đang hardcode. Không cần build lại APK cho bản sửa này.
3. Chạy `python -m app.diagnostics` trong API để xác nhận `api_concurrency_limit=32`
   và `database.current_database=apphealth_l18_import`.
4. Mở lại màn hình/tải lại dữ liệu. Nếu app đang chờ đối chiếu thao tác cũ,
   bấm Tải lại và kiểm tra món đã có chưa trước khi gửi lại, tránh tạo trùng.
5. Vào **Admin → Quản lý món ăn**, tạo một món có tên dễ tìm, duy nhất. Quan sát
   runtime log đúng thời điểm bấm Lưu:

| Request/status | Ý nghĩa và hướng kiểm tra |
|---|---|
| `POST /api/v1/admin/foods` → 201 | API đã commit món vào `foods`; refresh SQL và kiểm tra đúng DB |
| 401 / 403 | phiên hoặc quyền Admin hiện tại; kiểm tra user đăng nhập và role trong DB import |
| 409 | trùng tên; tìm món đã tồn tại trước khi thử lại |
| 422 | dữ liệu gửi không hợp lệ; xem thông báo form |
| 503 + `Exceeded concurrency limit` | còn chạm giới hạn Uvicorn; kiểm tra đã deploy code mới, RAM/CPU và số kết nối |
| Không có POST | chưa xác nhận request tạo món tới server; kiểm tra form/nút Lưu, request kiểm tra quyền `/auth/me`, Logcat |

Trong SQL Editor của kết nối Railway, chạy:

```sql
SELECT current_database();
SELECT id, name, is_active
FROM public.foods
ORDER BY id DESC
LIMIT 20;
```

Món tạo trong Admin nằm ở `foods`; `user_foods` là món cá nhân ở màn Món ăn của tôi.
Các dòng `GET /foods/.../image` hoặc `GET /custom-foods` không chứng minh đã ghi món.
Log SSH đóng session là thông tin của phiên SSH, không phải kết quả transaction tạo món.

Nếu vẫn còn lỗi, giữ lại thời điểm bấm Lưu, status của POST, tên món test và
thông báo trên màn Admin. Không gửi token/connection URL/password trong ảnh log.
