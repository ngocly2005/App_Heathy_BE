# AppHealth — triển khai Railway trên máy học sinh

Luồng chính: **GitHub → Railway Dashboard → PostgreSQL 17 + API + volume ảnh → APK**.
Tài liệu chuẩn bị ngày 02/12/2026. **Giai đoạn A chỉ chuẩn bị source; chưa tạo hoặc kiểm tra deployment Railway.** Mọi bước cloud dưới đây dành cho **giai đoạn B trên máy học sinh** sau khi chủ tài khoản đồng ý gói và ngân sách.

Source BE và FE ở hai repo Git riêng. Android không truy cập PostgreSQL trực tiếp. Khi hoàn tất, tắt cả hai laptop mà APK vẫn dùng được qua Internet. Không cần mở backend, PostgreSQL, Docker, tunnel hoặc cổng router trên máy học sinh.

## 1. Kế hoạch, tài khoản và chi phí

| Hạng mục | Nơi chạy | Chuẩn bị |
|---|---|---|
| `apphealth-db` | Railway, `postgres:17-alpine` | Volume dữ liệu riêng; private network |
| `apphealth-api` | Railway, Dockerfile repo BE | Volume `/data/food`; domain HTTPS |
| `apphealth-admin` nếu cần | Railway, Dockerfile trong repo FE `/admin-web` | Domain HTTPS; không cần volume |
| APK | Điện thoại Android 8 trở lên | Build/ký trên máy học sinh |
| Email reset | Resend HTTPS hoặc SMTP ở gói cho phép | Tài khoản, sender/domain hợp lệ |
| AI | Groq | API key và quyền model chat/vision |

Trước khi tạo tài nguyên: xác định chủ tài khoản Railway, workspace, gói, hạn credit, ngân sách tối đa/tháng, có cần web Admin hay chỉ Admin Android, email được cấp Admin. Chủ tài khoản nhập secret trực tiếp; không gửi key/mật khẩu vào chat hoặc Git.

Giá tham khảo ngày soạn: Free có credit usage nhỏ; Trial có hạn; Hobby tối thiểu **5 USD/tháng**, có 5 USD usage bao gồm, vượt thì trả theo dùng. API + DB + ảnh dự trù **10–20 USD/tháng** với tải demo nhỏ, web/AI/backup có thể thêm tiền. Đây không phải trần bảo đảm. Chủ tài khoản kiểm tra [pricing](https://railway.com/pricing) và [billing](https://docs.railway.com/pricing/understanding-your-bill) khi triển khai.

Free hiện chỉ có một volume/project, trong khi thiết kế cần hai volume; không chọn Free rồi giả định lưu được cả DB và ảnh. Kiểm tra quyền volume của Trial/Hobby trước khi tạo. Xem [volume limits](https://docs.railway.com/volumes/reference).

Ở Workspace → Usage/Billing đặt email alert và hard limit theo ngân sách đã duyệt. Chạm hard limit có thể tắt workload, kể cả đang demo. Xem [cost control](https://docs.railway.com/pricing/cost-control). Không bật Railway Agent, replica hay region bổ sung ngoài nhu cầu.

Ước tính sau khi nhận source: cấu hình API/DB 1–2 giờ, email/Google 1–2 giờ nếu có quyền tài khoản, Android/web 1–2 giờ, nghiệm thu/restore 1–2 giờ. Dành 1–2 ngày gồm xử lý quyền truy cập, domain và môi trường máy. Chưa có bằng chứng migration toàn chuỗi chạy trên PostgreSQL thật; phải kiểm tra ở bước 8.

**Chuyển bước:** chỉ sang bước 2 khi đã rõ tài khoản/gói/ngân sách. Nếu thiếu sender/Google/Groq vẫn chuẩn bị được API nhưng các tính năng đó chưa được nghiệm thu.

## 2. Chuẩn bị Windows và clone đúng branch

**Ở PowerShell máy học sinh.** Git bắt buộc; Railway CLI dùng cho thao tác remote. Android Studio + SDK 36 + JDK 21 để build APK. Python 3.12/Node 22.12+ hoặc 24 chỉ cần nếu tự kiểm tra local; Docker/PostgreSQL local **không bắt buộc** vì Railway build/chạy cloud.

```powershell
git --version
Get-Command railway, java, node, npm -ErrorAction SilentlyContinue
$studentFolder = Read-Host 'Nhập đường dẫn thư mục bạn muốn chứa hai repo'
New-Item -ItemType Directory -Path $studentFolder -Force | Out-Null
Set-Location -LiteralPath $studentFolder
git clone --branch codex/railway-demo-setup https://github.com/ngocly2005/App_Heathy_BE.git
git clone --branch codex/railway-demo-setup https://github.com/ngocly2005/Heathy_Team.git
git -C App_Heathy_BE status --short --branch
git -C App_Heathy_BE rev-parse HEAD
git -C Heathy_Team rev-parse HEAD
```

Đối chiếu SHA trong báo cáo bàn giao. Nếu đã có repo: xem `git status`, giữ thay đổi cá nhân, `git fetch origin`, rồi chuyển đúng branch nếu working tree cho phép; **không reset hard**. `git pull main` không lấy branch chuẩn bị này. Nếu branch đã có cập nhật mới, ghi lại cả SHA đã nghiệm thu và SHA mới trước khi nâng.

Nếu chưa có Railway CLI, cài theo [hướng dẫn CLI](https://docs.railway.com/cli); trên máy đã có Node có thể dùng `npm install -g @railway/cli`. Mở terminal mới rồi `railway --version`. Không cần cài CLI trên máy nguồn. Có thể chạy script đọc-only:

```powershell
Set-Location -LiteralPath (Join-Path $studentFolder 'App_Heathy_BE')
.\scripts\Test-RailwayPrerequisites.ps1 -IncludeAndroid
```

Chỉ thêm `-IncludeWeb` khi muốn kiểm tra web local. SSH dùng OpenSSH Client của Windows; nếu thiếu, bật/cài tính năng OpenSSH Client trên máy học sinh theo Windows Optional Features. Nếu PowerShell chặn script, đọc nội dung và kiểm tra từng lệnh thủ công; không cần nới ExecutionPolicy toàn máy. Lỗi clone quyền GitHub: đăng nhập đúng người có quyền repo; không gửi token lên chat. **Kết quả:** hai repo đúng branch, công cụ cần thiết có phiên bản. Sang bước 3.

## 3. Tạo project và giữ một nguồn cấu hình

**Railway Dashboard máy học sinh:** đăng nhập tài khoản đã thống nhất, liên kết GitHub App với đúng hai repo. Chọn quyền Selected repositories nếu phù hợp. Tìm project `apphealth-demo` trước; nếu chưa có mới New Project → Empty Project. Chọn environment `production`, cùng region Singapore cho API/DB nếu tài khoản hỗ trợ.

Luồng này dùng **Dashboard làm nơi có thẩm quyền cho deployment settings**. `Dockerfile` quyết định nội dung image/tiến trình; `deploy/railway-dashboard.json` là bảng đối chiếu nhập tay, **Railway không tự đọc file này**. Không cần `railway.toml/json` hoặc IaC cho bài demo.

Railway thông báo Config as Code cũ đã deprecated, service mới không opt-in và legacy cutoff 01/01/2027. Xem [IaC hiện hành](https://docs.railway.com/infrastructure-as-code). Nếu sau này dùng IaC thì chủ động chuyển toàn bộ nguồn cấu hình; không thêm file cũ để ghi đè Dashboard ngoài ý muốn.

Đừng nối GitHub source rồi để chạy bằng cấu hình mặc định. Với service mới, chuẩn bị/stage variables và volume trước deploy; nếu UI tự khởi động build ban đầu, Abort deployment đang chạy rồi hoàn tất cấu hình. Không Generate Domain trước khi cấu hình production đúng. **Kết quả:** đúng project/environment, chưa tạo bản sao trùng.

## 4. Tạo PostgreSQL 17 với volume riêng

**Dashboard, project đã chọn:** luồng tái lập dùng Empty Service tên `apphealth-db`, Source → Docker Image `postgres:17-alpine`. Đây là PostgreSQL tự vận hành trong service Railway, không phải cam kết HA hoặc managed DB có SLA.

Không đổi tag một DB 18 đã có dữ liệu thành 17. Nếu project có DB từ trước, kiểm tra phiên bản/revision và backup; cần kế hoạch riêng khi dữ liệu khác nguồn. Chỉ áp dụng cấu hình khởi tạo dưới đây cho DB demo mới.

Trong Variables nhập, với password sinh mới ngay tại máy học sinh bằng ví dụ dưới hoặc password generator đáng tin:

```powershell
# Chỉ chạy trên máy học sinh, không chia sẻ kết quả.
$bytes = New-Object byte[] 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($bytes)
$rng.Dispose()
$newSecret = -join ($bytes | ForEach-Object { $_.ToString('x2') })
Set-Clipboard -Value $newSecret
# Dán clipboard vào POSTGRES_PASSWORD trong Dashboard rồi xóa clipboard khi xong.
```

| Variable DB | Giá trị |
|---|---|
| `POSTGRES_USER` | `apphealth` |
| `POSTGRES_DB` | `apphealth` |
| `POSTGRES_PASSWORD` | Password ngẫu nhiên vừa sinh; không dùng `apphealth` |
| `PGDATA` | `/var/lib/postgresql/data/pgdata` |
| `PGHOST` | `${{RAILWAY_PRIVATE_DOMAIN}}` |
| `PGPORT` | `5432` |
| `PGUSER` | `${{POSTGRES_USER}}` |
| `PGPASSWORD` | `${{POSTGRES_PASSWORD}}` |
| `PGDATABASE` | `${{POSTGRES_DB}}` |
| `DATABASE_URL` | `postgresql://${{PGUSER}}:${{PGPASSWORD}}@${{PGHOST}}:${{PGPORT}}/${{PGDATABASE}}` |

Các chuỗi `${{...}}` là cú pháp reference của Railway, giữ nguyên khi nhập; dùng variable picker để kiểm tra đã resolve đúng. Password hex không cần tự URL-encode. Nếu dùng password có ký tự đặc biệt, phải dùng URL encoded đúng; helper backend không sửa một URL đã ghép sai.

Gắn volume tên `apphealth-db-data`, mount `/var/lib/postgresql/data`, dung lượng theo gói và lượng demo. Không gắn volume DB vào API. Không có HTTP healthcheck cho DB. Giữ không public domain/TCP proxy; PostgreSQL nghe trong private network. Start command để mặc định image.

Apply staged changes/Deploy. **Đạt:** log có database ready to accept connections. **Lỗi:** thiếu password → kiểm tra variables; permission denied → kiểm tra mount/UID; không khởi động với volume cũ → không xóa để ép chạy. Sau khởi tạo, đổi POSTGRES_PASSWORD env đơn thuần không tự đổi mật khẩu role đã lưu. Sang bước 5 sau khi DB sẵn sàng. Volume/compute bắt đầu tính usage theo gói.

## 5. Tạo API, volume ảnh và biến môi trường

**Dashboard:** tạo Empty Service `apphealth-api`, source repo `ngocly2005/App_Heathy_BE`, branch `codex/railway-demo-setup`. Root Directory `/` vì đây là repo BE riêng, không phải đường dẫn Windows hoặc `code_chinh/App_Heathy_BE`.

Gắn volume riêng `apphealth-food-media` vào `/data/food` trước lần chạy ứng dụng. Không mount `/app` vì sẽ che source, JSON seed và ảnh catalog. Volume cần được giữ khi dừng deployment.

| API variable | Cách nhập / lưu ý | Secret |
|---|---|---|
| `ENVIRONMENT` | `production` | Không |
| `DATABASE_URL` | `${{apphealth-db.DATABASE_URL}}`, reference đúng tên DB | Có |
| `SECRET_KEY` | Sinh chuỗi ngẫu nhiên mới, riêng với password DB, ít nhất 32 ký tự | Có |
| `FOOD_MEDIA_DIR` | `/data/food` | Không |
| `TIME_ZONE` | `Asia/Bangkok` | Không |
| `CORS_ORIGINS` | `[]` lúc chưa có web; sau đó mảng JSON origin web chính xác | Không |
| `DB_CONNECT_TIMEOUT_SECONDS` | `5` | Không |
| `MAIL_PROVIDER` | `resend` cho Hobby/Trial/Free | Không |
| `MAIL_FROM_EMAIL` | Địa chỉ sender đã được Resend cho phép | Không |
| `RESEND_API_KEY` | Từ tài khoản Resend của môi trường demo | Có |
| `GOOGLE_WEB_CLIENT_ID` | Web OAuth client ID dùng chung Android/web/BE nếu dùng Google | Không |
| `GROQ_API_KEY` | Key riêng có quota cho demo | Có |
| `GROQ_MODEL` | Model chat khả dụng trong tài khoản, kiểm tra docs/provider | Không |
| `GROQ_VISION_MODEL` | Model hỗ trợ ảnh khả dụng; không giả định mọi model chat đều có vision | Không |
| `MAX_IMAGE_SIZE_MB` | `8`; backend kiểm tra JPEG/PNG/WebP và giới hạn pixel | Không |
| `AUTH_REQUESTS_PER_MINUTE` | `30`, theo IP trong một process | Không |
| `AI_REQUESTS_PER_MINUTE` | `5`, theo user trong một process | Không |
| `API_CONCURRENCY_LIMIT` | `32` mặc định, khoảng `8..128`; giới hạn kết nối/tác vụ Uvicorn đồng thời | Không |
| `MAINTENANCE_MODE` | `false`; chỉ bật tạm khi backup/restore có kiểm soát | Không |
| `FORWARDED_ALLOW_IPS` | `*` chỉ khi HTTP service chỉ được expose qua Railway edge, không có TCP proxy khác | Không |
| `RAILWAY_DEPLOYMENT_DRAINING_SECONDS` | `45`, cho container tối đa 40 giây dừng êm trước khi Railway ép dừng | Không |

Các JWT issuer/audience, prefix `/api/v1`, hạn token giữ mặc định để FE tương thích. Không thay SECRET_KEY hằng ngày vì làm phiên hiện có không hợp lệ. Không đặt token/key vào VITE hoặc APK. Production từ chối secret mẫu, database mặc định, đường dẫn media tương đối, CORS wildcard hoặc origin HTTP. `CORS_ORIGINS` là JSON, không phải chuỗi phân cách dấu phẩy; origin web không có dấu `/` cuối.

MAINTENANCE_MODE=true trả 503 cho API nghiệp vụ nhưng giữ `/health` và `/ready`, giúp khóa truy cập khi sao lưu volume vẫn gắn với container đang chạy. Đặt lại false sau khi backup; đây không phải chế độ tiết kiệm compute.

Proxy headers được Uvicorn xử lý khi tin Railway edge. Chỉ cấu hình trust-all trong boundary Railway đã nêu để rate limit thấy IP thật; không dùng cấu hình này cho server tùy ý trên Internet. Limiter nằm trong RAM, reset khi restart, không phải quota tiền bền vững; giữ **một worker, một replica**, đặt ngân sách Groq riêng. `API_CONCURRENCY_LIMIT` mặc định 32 thay cho mức 8 cũ gây 503 khi tải nhiều ảnh. Uvicorn tính cả kết nối keep-alive; theo dõi RAM/CPU/latency khi nghiệm thu, không tăng giới hạn vô hạn hoặc tăng worker để né lỗi.

**Đạt:** reference resolved, hai volume tách biệt, chưa lộ secret. Nếu chưa có key/provider, để trống có chủ đích và ghi tính năng chưa nghiệm thu; không điền key mẫu để ứng dụng tưởng đã cấu hình.

## 6. Nhập deployment settings và deploy API

**Dashboard API → Settings**, đối chiếu `deploy/railway-dashboard.json`:

| Setting | Giá trị |
|---|---|
| Builder | Dockerfile, file `Dockerfile` ở root |
| Custom Build Command | Để trống, Dockerfile tự cài dependency |
| Custom Start Command | Để trống, CMD `python -m app.deploy` |
| Pre-deploy Command | `python -m alembic upgrade head` |
| Pre-deploy Timeout | `300` giây hoặc cao hơn nếu đã đo và cần |
| Healthcheck Path / Timeout | `/ready` / `120` giây |
| Restart | On Failure, tối đa 3 lần |
| Replicas / Region | 1 / cùng region DB |
| Resource limit tham khảo | API 1 GB RAM/1 vCPU, DB 512 MB RAM; phải phù hợp gói/ngân sách |

Resource limit là trần bảo vệ, không phải bảo đảm mức dùng hay hóa đơn. Theo dõi memory/OOM và latency khi thử ảnh lớn. `PORT` do Railway cấp; launcher đọc trực tiếp, không phụ thuộc shell mở rộng biến. Không đổi start command sang `uvicorn --reload`.

Deploy sau khi DB sẵn sàng. Pre-deploy chạy riêng trong private network, **không mount volume ảnh**; migration chỉ dùng file seed/assets có trong image. Migration lỗi thì dừng, không chạy `stamp head`. Docker image mặc định production; quên secret/DB riêng sẽ không boot bằng cấu hình development. Startup trên Railway kiểm tra system variable `RAILWAY_VOLUME_MOUNT_PATH` bao chứa media và thử quyền ghi, rồi chạy Uvicorn. Không tự đặt biến mount để giả có volume. Image dùng UID mặc định để ghi volume root-owned Railway; không cần privileged container hoặc mount ổ đĩa máy học sinh.

**Đạt:** build dùng Dockerfile, pre-deploy kết thúc 0, startup không báo lỗi volume, `/ready` đạt. **Lỗi:** No module app → kiểm tra root; Module psycopg2 missing → kiểm tra URL/driver; InterpolationSyntaxError → dùng code helper mới; could not translate host → service/environment/private reference; lỗi dependency → giữ log, không tự đổi hàng loạt phiên bản. Sang bước 7.

## 7. Domain HTTPS và kiểm tra không cần secret

**Dashboard API → Settings → Networking → Generate Domain**, chọn cổng HTTP mà launcher đang nghe. Nếu Railway hỏi target port, dùng PORT thực tế trong deployment; không dùng cổng DB 5432.

**PowerShell máy học sinh:**

```powershell
$apiOrigin = (Read-Host 'Dán origin HTTPS của API Railway, không thêm api/v1').TrimEnd('/')
$apiUri = [uri]$apiOrigin
if ($apiUri.Scheme -ne 'https' -or $apiUri.AbsolutePath -ne '/' -or $apiUri.UserInfo -or $apiUri.Query -or $apiUri.Fragment) { throw 'Cần HTTPS origin' }
Invoke-RestMethod -Uri "$apiOrigin/health"
Invoke-RestMethod -Uri "$apiOrigin/ready"
```

**Đạt:** cả hai trả status ok; environment là production. `/health` chỉ liveness, `/ready` thực hiện SELECT 1 với DB, không chứng minh schema/AI/email hoàn chỉnh. 502 lần đầu sau ngủ có thể là cold start; đợi và thử lại GET, không lặp POST. `/ready` 503 → xem DB/mạng/reference, không tăng timeout để che lỗi.

Ghi URL thật vào ghi chú bàn giao trên máy học sinh, sau đó sang bước 8.

## 8. Xác nhận migration và cấp Admin trong container

**PowerShell máy học sinh, repo BE:**

```powershell
railway login
railway link
railway status
```

Chọn đúng project `apphealth-demo`, environment production, service API. Đối chiếu tên và ID trên Dashboard trước mọi thay đổi. Không chia sẻ output chứa secrets; không chạy `railway variables` để dán toàn bộ lên chat.

```powershell
railway ssh --service apphealth-api
```

CLI hiện dùng OpenSSH và có thể hỏi đăng ký SSH key trong lần đầu. Chỉ đăng ký khóa của học sinh với đúng tài khoản Railway đã chọn; không lấy khóa riêng từ máy nguồn, không lưu khóa vào repo. Nếu CLI/SSH khác phiên bản tài liệu, đọc `railway ssh --help` và hướng dẫn chính thức trước khi tiếp tục.

**Bên trong shell Linux của API Railway**, không phải PowerShell:

```sh
python -m alembic current
python -m alembic heads
```

Đạt: một head `20261208_0017`, current đã ở head. Revision 0017 giữ liên kết món cá nhân để tải ảnh nhật ký; xem [bản sửa 08/12](DIARY_FOOD_IMAGES_20261208.md). Đây cũng là lần xác nhận thực tế toàn chuỗi trên PostgreSQL mới. Nếu thất bại từ pre-deploy: đọc tên revision/lỗi, đối chiếu README trước; không tạo user để vượt guard migration cũ. File `.PY` lịch sử không được đổi thành `.py`. Migration đã seed catalog và 100 món/ảnh; không chạy seed khác từ thư mục bài học.

Tạo tài khoản demo bằng app sau bước Android hoặc qua form web đăng ký nếu có; màn web Admin hiện chủ yếu đăng nhập, không giả định có đăng ký Admin. Sau khi user đã tồn tại, trong shell Linux:

```sh
printf 'Email tai khoan demo da dang ky: '
IFS= read -r demo_admin_email
python -m app.admin_setup --email "$demo_admin_email"
unset demo_admin_email
```

Lệnh chỉ cấp Admin cho tài khoản active đã tồn tại. Không có Admin/password mặc định. Reload hoặc đăng nhập lại app/web để xem quyền. `exit` để thoát shell. Chi tiết: [CLI ssh](https://docs.railway.com/cli/ssh).

`railway run` **chạy chương trình trên máy học sinh với biến inject**, không chuyển máy tính vào private network. Đừng dùng `railway run alembic upgrade head` rồi nghĩ hostname `.railway.internal` sẽ resolve trên Windows. Không cần mở DB public cho các bước SSH này.

## 9. Email, AI, web Admin và APK

**Resend Dashboard trên máy học sinh:** tạo API key phù hợp quyền gửi, xác minh sender/domain rồi nhập vào API Variables. `resend.dev` chỉ gửi thử tới email chủ tài khoản; gửi thầy/người khác cần domain đã xác minh. Sender sandbox không được giả là production-ready. Gói Railway Hobby/Trial/Free chặn SMTP; Resend được gọi qua HTTPS, giữ SMTP cho môi trường cho phép. Xem [Railway email](https://docs.railway.com/networking/outbound-networking) và [sender thử nghiệm](https://resend.com/docs/knowledge-base/403-error-resend-dev-domain).

Thử Quên mật khẩu với tài khoản có password: nhận mã thật 8 chữ số, nhập sai, hết hạn, dùng lại, reset thành công và đăng nhập bằng mật khẩu mới. Response 202 có chủ đích không tiết lộ tài khoản tồn tại; **202 không có nghĩa email đã tới**. Xem metadata lỗi ở log và dashboard Resend khi thư không tới, không log mã/nội dung provider.

**Groq Console:** kiểm tra quyền model/vision và quota. App gửi hồ sơ/ngữ cảnh sức khỏe tới provider, nên chỉ dùng dữ liệu demo hư cấu. Nhập key vào API, thử chat/ảnh thật và lỗi quota. Adapter hiện có timeout 30 giây, không tự retry provider. Không có key thì tính năng AI chưa nghiệm thu. [Groq models](https://console.groq.com/docs/models).

Android và web: đọc [hướng dẫn FE trên GitHub](https://github.com/ngocly2005/Heathy_Team/blob/codex/railway-demo-setup/docs/RAILWAY_ANDROID_ADMIN_SETUP.md) hoặc file cùng tên trong repo FE. Web là service thứ ba tính phí; nếu không cần, có thể dùng Admin Android và giữ `CORS_ORIGINS=[]`.

## 10. Nghiệm thu và vận hành

Thực hiện toàn bộ [checklist](RAILWAY_ACCEPTANCE.md), rồi đọc [bật/tắt, backup, restore](RAILWAY_OPERATIONS.md). Chỉ đánh dấu mục đã thử, giữ lại thời gian/commit và bằng chứng đã che secret. Cuối cùng tắt cả hai laptop, thử APK bằng 4G và mở Admin web; dữ liệu phải vẫn đọc/ghi được.

Không báo deploy hoàn tất chỉ vì `/health` trả 200. Các bước PostgreSQL, volume thật, Resend, Groq, Google và thiết bị chưa được chạy trong giai đoạn A.

## 11. Bảng chẩn đoán nhanh

| Triệu chứng | Kiểm tra / xử lý |
|---|---|
| Production không boot | SECRET_KEY, DATABASE_URL, FOOD_MEDIA_DIR tuyệt đối, CORS JSON HTTPS; không tắt validator |
| API 502 | Domain/target port, log startup, cold start, DB và health timeout |
| API 503 readiness | DB đang dừng, sai reference/environment, connection timeout |
| AI 502 | Model chat/vision, quota, timeout; provider được mock ở test nên vẫn phải thử thật |
| 429 | Rate auth/AI hoặc quota provider; chờ Retry-After, không tăng worker để né limiter |
| 401/403 | Token, user active, role tại BE; CORS không tự cấp quyền |
| Web CORS | Origin phải chính xác, không path/dấu slash cuối, JSON hợp lệ |
| Google invalid_client | Web OAuth client và JavaScript origin web; APK kiểm tra Android client/package/SHA-1 |
| Ảnh mất sau deploy | Mount thật `/data/food`, không ghi thư mục ephemeral; restore đúng cặp DB/ảnh |
| Quên mật khẩu không nhận thư | MAIL_PROVIDER, sender verified, Resend log, tài khoản có password, spam folder |
| DB migration revision lạ | Nhầm source/chuỗi, không stamp hoặc reset; dùng bản sao và backup để điều tra |
| Máy học sinh không resolve DB private | Đang chạy local; dùng SSH container, không railway run |
| Hóa đơn vẫn tăng khi API ngủ | DB/web/volume/subscription còn hoạt động; xem Operations và Usage |

Nguồn chính thức đối chiếu ngày 02/12/2026: [Dockerfile](https://docs.railway.com/builds/dockerfiles), [pre-deploy](https://docs.railway.com/deployments/pre-deploy-command), [private network](https://docs.railway.com/networking/private-networking), [volumes](https://docs.railway.com/volumes/reference), [IaC](https://docs.railway.com/infrastructure-as-code). Tên nút có thể đổi; đối chiếu tài liệu và UI thực tế khi làm.
