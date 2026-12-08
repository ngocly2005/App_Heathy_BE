# Kiểm chứng backend

## 2026-12-08 — Ảnh món ăn trong nhật ký

- **133 tests đạt**, 2 deprecation warnings thư viện test. Toàn bộ pytest chạy
  bằng Python 3.12, database SQLite bộ nhớ và provider giả, không dùng DB/key thật.
- Kiểm tra log catalog đã có trước khi tải ảnh, ảnh sau khi đổi tên/ngừng hoạt
  động, log từ bữa đã lưu; nhật ký giữ tên và dinh dưỡng tại thời điểm ghi.
- Món cá nhân lưu `custom_food_id` qua POST, list, dashboard, lịch sử và sửa gram.
  Catalog và món cá nhân cùng ID vẫn dùng đúng ảnh. Log của người khác, nguồn cá
  nhân của người khác, nguồn thiếu/xóa và snapshot chỉ trùng tên đều không lộ ảnh.
- Revision mới `20261208_0017`: kiểm tra upgrade/downgrade trên SQLite tạm, giữ
  hàng cũ và `ON DELETE SET NULL`; biên dịch DDL PostgreSQL offline, chỉ thêm
  cột nullable/foreign key. Graph có đúng một head. Không upgrade DB thật.
- OpenAPI bổ sung ảnh theo log và trường `custom_food_id` tùy chọn. Hướng dẫn
  yêu cầu Pre-deploy Alembic trước API mới và cài APK 0.1.2 sau backend.
- Chưa deploy/đọc ảnh trên Railway hoặc kiểm thử UI điện thoại sau bản sửa này.
  Dữ liệu lịch sử không bị ghép ảnh theo tên hay backfill liên kết suy đoán.

## 2026-12-07 — 503 khi tải ảnh và đối chiếu tạo món Admin

- **126 tests đạt**, 2 deprecation warnings thư viện test, DB/provider cô lập.
- Tái hiện bằng HTTP parser H11 thật của Uvicorn, transport trong bộ nhớ: 24 kết
  nối cùng đợt tải ảnh/POST bị giới hạn 8 chặn, mức mặc định mới 32 cho qua.
  Test không mở socket hoặc server thật. Đây là kiểm tra cổng nhận HTTP, không
  phải benchmark CPU/RAM Railway hay xác nhận thao tác trực tiếp của học sinh.
- Thêm `API_CONCURRENCY_LIMIT=32`, giá trị hợp lệ 8..128, thay mức hardcode 8;
  kiểm tra env override 64 và từ chối cấu hình không giới hạn/sai giá trị.
  Giữ một worker, limiter auth/AI và các kiểm tra volume/migration hiện có.
- Test Admin POST `/api/v1/admin/foods` trả 201, đọc lại `foods` qua DB session
  mới, sau đó list/search/read/update/deactivate vẫn nhất quán với catalog.
- Lệnh diagnostics in thêm `api_concurrency_limit` để đối chiếu container mới.
- Log người dùng gửi chỉ có GET ảnh/custom-foods, chưa có POST Admin; hướng dẫn
  mục 10 runbook yêu cầu kiểm tra request đúng thời điểm bấm Lưu và DB import.
- Chỉ đổi backend; không cần build lại APK, không thêm migration hoặc thay data.
  Chưa chạy lại thao tác Admin trên điện thoại/Railway thật sau bản sửa này.

## 2026-12-07 — Năm luồng trên Railway và APK

- **120 tests đạt**, 2 deprecation warnings thư viện test. Chạy toàn bộ `pytest -q`
  bằng Python 3.12 trong venv kiểm thử; SQLite bộ nhớ và provider mock, không dùng
  DB/key thật, không gửi email/Google/Groq thật.
- 17 trường hợp mới kiểm tra phân loại HTTP provider/timeout/kết nối, JSON lỗi/
  câu trả lời bị cắt, không lộ canary key/body/context, không tự retry AI POST;
  lỗi chat/photo qua lịch sử vẫn có giải thích an toàn và giữ response/analysis null.
- Test đăng ký → tạo món riêng → vận động thủ công → đọc bằng DB session mới
  xác nhận commit vào `users`, `user_foods`, `activity_logs`, không thêm vào danh mục.
- Thêm `python -m app.diagnostics`: đọc DB/cấu hình/commit/count, kiểm thử chỉ đọc
  và không in secret. `--probe-ai` là lựa chọn gọi 2 request tổng hợp trên server;
  chưa chạy cờ này với provider thật tại máy nguồn.
- Prompt chat yêu cầu tiếng Việt cho mọi trường hiển thị kể cả lịch sử tiếng Anh;
  giữ prompt ảnh tiếng Việt đã sửa 04/12. Không thay dữ liệu lịch sử đã lưu.
- OpenAPI cập nhật error_message tùy chọn và readiness đã có trong code.
  Không thêm migration; head vẫn `20261119_0016`.
- Kiểm tra chỉ đọc domain thật: `/health` và `/ready` HTTP 200 ngày 07/12/2026.
  Chưa có kết nối tới cấu hình runtime/tài khoản provider hoặc thiết bị học sinh;
  cần nghiệm thu OAuth release, giao mail, model và CRUD cloud theo runbook mới.
- 9 khối PowerShell trong hai tài liệu sửa lỗi được parse cú pháp, không thực thi
  các lệnh deploy/SSH/build APK của học sinh trên máy nguồn.

## 2026-12-04 — Kết quả phân tích ảnh bằng tiếng Việt

- Sửa prompt backend cho `/api/v1/ai/photo/analyze`: yêu cầu tiếng Việt có dấu
  cho `notes`, tên món trong `items` và `disclaimer`; giữ tên thương hiệu khi cần.
  Câu yêu cầu gửi kèm ảnh cũng dùng tiếng Việt. Giữ nguyên schema JSON, đơn vị,
  giới hạn 20 món và bước người dùng xác nhận trước khi lưu nhật ký.
- **31 tests đạt** với `tests/test_integration.py` và
  `tests/test_chat_meal_followups.py`; DB SQLite trong bộ nhớ, provider được mock,
  không gọi Groq hoặc dùng DB/key thật. Có 2 cảnh báo deprecation thư viện test.
- Chỉ đổi backend, không cần migration hoặc xuất lại APK. Railway phải build/deploy
  commit mới từ branch `codex/railway-demo-setup`, không redeploy lại image cũ.
- Chưa kiểm chứng ngôn ngữ đầu ra với model Groq thật sau thay đổi. Sau deploy,
  phân tích một ảnh mới và kiểm tra cả ghi chú, tên món, lưu ý cùng số liệu.
  Các kết quả/lịch sử đã lưu tiếng Anh không được dịch lại bởi thay đổi prompt.

## 2026-12-02 — Chuẩn bị Railway, giai đoạn A

- **103 tests đạt**, SQLite trong bộ nhớ, Google/Groq/Resend/SMTP giả; 2 cảnh báo
  deprecation từ thư viện test. Biến test được cô lập trước collection, không dùng
  database/key thật. Requirements trong venv kiểm tra thỏa constraints hiện tại.
- Kiểm tra URL Railway cho psycopg 3 và percent-encoding qua ConfigParser Alembic;
  secret/CORS/media production; readiness khi DB lỗi; giới hạn auth/AI theo process;
  maintenance; gửi mã Resend HTTPS và SMTP; lỗi/timeout không lộ body/key/mã.
- Test launcher dùng PORT và một worker với uvicorn.run được mock, thư mục media
  tạm, chặn thiếu/sai metadata volume Railway; không mở server hoặc kết nối DB thật.
- `alembic heads`: một head `20261119_0016`; không sửa migration hoặc thêm revision.
  Chưa chạy toàn chuỗi migration trên PostgreSQL thật; phải làm ở máy học sinh.
- Kiểm tra cú pháp Python/JSON, local Markdown links, secret/file scan và PowerShell
  script/snippets. Docker không có trên máy nên **chưa build/chạy Linux container**.
- Chuẩn bị Dockerfile và bảng Dashboard. Railway Config as Code cũ deprecated nên
  không ship railway.toml/json; Dashboard là nguồn cấu hình cho luồng demo này.
- Chưa đăng nhập/tạo Railway resource; chưa thử volume/cloud/OAuth/email/AI thật.
  Các runbook và checklist là bước tiếp theo trên máy học sinh, không phải bằng
  chứng rằng deployment đã thành công.

## 2026-12-01 — Calo tự động theo cân nặng mong muốn

- **71 HTTP tests đạt** trên SQLite bộ nhớ với provider giả. Thêm 9 trường hợp
  giảm/giữ/tăng cân (kể cả chênh 0,01 kg), calo/macro tùy chỉnh và trở lại tự động,
  cập nhật/xóa số đo mới nhất, dữ liệu mục tiêu cũ và giới hạn calo của API.
- Đối chiếu mục tiêu và calo còn lại giữa nutrition-settings, profile, dashboard
  và history; không đọc nhầm mục tiêu của tài khoản khác. TDEE giữ nghĩa duy trì.
  Hai cảnh báo deprecation từ thư viện test vẫn còn.
- Không thêm/sửa migration, không upgrade PostgreSQL và không gọi provider thật.

## 2026-11-17 — Món cá nhân, ảnh local và nhật ký tập luyện

- **59 HTTP tests đạt** trên SQLite bộ nhớ. Kiểm tra CRUD món cá nhân, chặn
  truy cập chéo tài khoản, ghi nhật ký theo snapshot, tạo/sửa/thêm nhanh bữa
  từ món đã chọn; ảnh sai định dạng bị từ chối, ảnh được thay và xóa trên ổ đĩa.
- Kiểm tra quyền: ảnh món cá nhân chỉ chủ tài khoản xem/sửa; ảnh catalog chỉ
  Admin tải lên; nhật ký vận động phân trang, sửa/xóa đúng người dùng.
- `alembic heads` trả một head `20261117_0013`; đã sinh SQL PostgreSQL offline
  cho toàn chuỗi. Chưa chạy migration trên PostgreSQL thật và chưa thử ổ đĩa BE
  trong môi trường triển khai. Giáo viên sao lưu DB và chạy upgrade theo README.
- 2 cảnh báo deprecation từ thư viện test; không có test lỗi.

## 2026-11-13 — Giữ phiên khi liên kết Google không hợp lệ

- 27 tests thành công. Khi Bearer app hợp lệ nhưng Google proof gửi để liên kết
  không hợp lệ, BE trả 400 thay vì 401 để client không tự xoay/xóa phiên email.
  Trường hợp chưa đăng nhập và Google login ban đầu vẫn trả 401 đúng ngữ nghĩa.
- Kiểm tra tài khoản hiện tại vẫn truy cập /auth/me và chưa bị liên kết sai.
  Chỉ thay BE và kiểm thử; không đổi schema/migration hoặc code FE đã được build.

## 2026-11-13 — Rà soát 32 task, email/mật khẩu song song Google

- Android: 75 JVM tests thành công, APK và lintDebug thành công, không có Error/Fatal.
- BE: 26 HTTP tests thành công, gồm 7 kiểm tra mới về đăng ký, login, đổi mật khẩu,
  liên kết Google, dữ liệu cùng user ID, role Admin và tài khoản bị khóa. Database
  SQLite trong bộ nhớ, Google/Groq được mock; không dùng DB/provider thật.
- Web: 12 tests thành công (5 mới về hai phương thức login, role và thu hồi token
  khi không lưu được phiên), TypeScript và production build thành công. Còn cảnh
  báo bundle lớn có sẵn.
- OpenAPI: 37 paths/55 operations. Đối chiếu route Retrofit Auth/App/Admin không
  có endpoint thiếu ở BE. Một head 20261113_0012; sinh SQL upgrade/downgrade offline
  cho đúng một revision mới, guard downgrade chạy trước thao tác xóa cột. DDL của
  15 bảng biên dịch được cho PostgreSQL; chưa chạy migration thật.
- Giữ Google, thêm email/password Argon2; chỉ liên kết sau xác thực, không tự gộp
  email trùng. Không lưu mật khẩu ở Android/web, không trả hash hoặc input mật
  khẩu trong lỗi validation. API/current-user/refresh chấp nhận cả hai phương thức.
- Đã kiểm tra bảng đối chiếu 32 mã BL, đường vào UI, lịch dự kiến trong sprint và
  giới hạn kiểm thử. Không đổi ngày Git thành ngày kế hoạch.
- Lượt test BE đầu có assertion dùng từ “short” trùng mã lỗi “too_short”; đã đổi
  mẫu test và xác nhận response không chứa input mật khẩu. Bộ tách task có lỗi
  thứ tự khai báo một schema cha; đã sửa exporter và kiểm tra lại từng mốc.
- Chưa kiểm thử email/Google trên emulator, camera, Groq, CORS thực tế hay DB
  PostgreSQL của học sinh. Giáo viên tự cài requirements và upgrade sau khi pull.

## 2026-11-08 — Chat đầy đủ và Admin Android/web dùng chung

- 19 tests thành công (7 mới): SQLite trong bộ nhớ, Google/Groq mock; còn 2
  deprecation warnings của thư viện test. Không gọi provider hoặc DB thật.
- Chat giữ nguyên đầy đủ các bữa ăn dài/nhiều mục, đọc bản ghi legacy không có
  `follow_up_questions`, lưu payload mới, phân trang/ownership và không tự ghi món.
- Ngữ cảnh câu hỏi tiếp chứa cả các bữa gợi ý của lịch sử cũ; giới hạn riêng của
  câu hỏi tiếp không cắt nội dung bữa ăn. OpenAPI offline đã được cập nhật.
- Cấp/thu hồi Admin trực tiếp trong DB áp dụng ngay với access JWT còn hiệu lực:
  các API Admin bị chặn khi mất role; role/status không do Android hoặc web tự quyết.
- Kiểm tra payload đổi trạng thái không thể cấp role, không khóa Admin, cùng
  danh mục CRUD/read/list/deactivate và dữ liệu công khai giữ nhất quán.
- API Admin sẵn có dùng chung cho cả Android và React Admin. Không thêm migration.

## 2026-11-07 — Đối chiếu UI và BE

- 12 HTTP regression tests thành công, gồm 3 tests mới; SQLite bộ nhớ,
  mock Google/Groq, không kết nối DB/provider thật.
- Xác nhận sửa/xóa số đo quá khứ đúng ngày và đúng user, giữ số đo mới nhất
  trên hồ sơ; chặn xóa bản ghi cuối khi đã có hồ sơ và chặn ngày tương lai.
- Xác nhận lọc khoảng tháng bao gồm ngày đầu/cuối và ngày nhuận.
- Xác nhận thêm món cập nhật tổng đã ăn/calo còn lại khi calo vận động
  vẫn lớn hơn calo đã ăn; dữ liệu ngày khác giữ nguyên.
- Các API hiện có đáp ứng lần sửa UI này, chỉ thêm tests BE. Không thêm
  migration, không chạy Alembic upgrade; giữ nguyên bộ triển khai BE theo sprint.
- Còn 2 deprecation warnings của thư viện tests, không có lỗi tests.

## 2026-11-05

- 9 HTTP regression tests thành công; SQLite bộ nhớ, mock Google/Groq.
- Cài được `requirements.txt` trong venv mới; `pip check` thành công.
- Kiểm tra Google exchange/refresh/reuse/logout, quyền và ownership, disabled user,
  profile/targets, snapshots, hoạt động/nước, saved meals, cân nặng, diary/calendar,
  AI analyze/confirm/history và ngày UTC+7.
- Từ chối gram/MET nhỏ hơn độ chính xác cột, tránh lỗi ghi thành 0.
- Một head `20261105_0011`; SQL offline cho migration mới. OpenAPI có 33 paths.

Chưa chạy live PostgreSQL migration, Docker, bootstrap Admin, OAuth hoặc Groq
thật. Cần cấu hình giáo viên để kiểm tra provider/model/quota. Thư viện tests có
deprecation warnings, không làm tests thất bại.

API/migration mới chỉ ở BE chính. `trien_khai_git_be` giữ nguyên; không chép
migration này vào chuỗi chia sprint `git_*`.
