# AcademicAdministration

RESTful API quản lý giáo vụ cho đồ án IE221. Ứng dụng dùng FastAPI, Pydantic,
SQLAlchemy, PyODBC và Microsoft SQL Server; cấu trúc xử lý chính là
Router → Service → Repository.

## Yêu cầu

- Python tương thích với các phiên bản thư viện trong `requirements.txt`.
- Microsoft SQL Server và ODBC Driver for SQL Server.
- `sqlcmd` nếu nạp cơ sở dữ liệu bằng dòng lệnh.

## Cài đặt

Mở PowerShell tại thư mục `AcademicAdministration`:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Nếu PowerShell chặn kích hoạt môi trường ảo, có thể gọi trực tiếp
`.\.venv\Scripts\python.exe` thay cho `python`.

## Cấu hình

Ứng dụng đọc cấu hình từ biến môi trường hoặc tệp `.env` cục bộ trong thư mục
dự án. Không đưa `.env` lên Git và không ghi giá trị bí mật vào tài liệu.

| Biến | Mô tả |
|---|---|
| `DB_SERVER` | Tên máy chủ hoặc instance SQL Server; bắt buộc. |
| `DB_NAME` | Tên cơ sở dữ liệu ứng dụng. |
| `DB_DRIVER` | Tên ODBC Driver. |
| `DB_TRUSTED_CONNECTION` | Chọn xác thực Windows hay xác thực SQL Server. |
| `DB_TRUST_SERVER_CERT` | Cấu hình tin cậy chứng chỉ máy chủ. |
| `DB_USER` | Tài khoản SQL Server khi không dùng xác thực Windows. |
| `DB_PASSWORD` | Mật khẩu SQL Server khi không dùng xác thực Windows. |
| `SECRET_KEY` | Khóa ký JWT; bắt buộc và phải được giữ bí mật. |

Khi dùng xác thực SQL Server, cung cấp `DB_USER` và `DB_PASSWORD` qua môi
trường an toàn của máy chạy ứng dụng. Không truyền mật khẩu trực tiếp trong
lệnh lưu vào lịch sử terminal.

## Nạp cơ sở dữ liệu

Hai script nguồn nằm ở `..\DATABASE\QuanLyGiaoVu_API.sql` và
`..\DATABASE\QuanLyGiaoVu_DuLieuMau.sql`. Script thứ nhất tạo tám bảng nghiệp
vụ và các ràng buộc; script thứ hai nạp dữ liệu mẫu. Nạp lần đầu vào cơ sở dữ
liệu trống. Không chạy script dữ liệu mẫu lặp lại trên cùng một cơ sở dữ liệu.

Ví dụ sau tạo các bản sao tạm để dùng cơ sở dữ liệu kiểm thử riêng. Script gốc
không bị sửa. Thay thế tên cơ sở dữ liệu trong bản sao bằng
`QuanLyGiaoVu_Test`:

```powershell
$testSqlDir = Join-Path $env:TEMP 'QuanLyGiaoVu_Test_SQL'
New-Item -ItemType Directory -Force $testSqlDir | Out-Null

$ddl = Get-Content -Raw -Encoding UTF8 ..\DATABASE\QuanLyGiaoVu_API.sql
$seed = Get-Content -Raw -Encoding UTF8 ..\DATABASE\QuanLyGiaoVu_DuLieuMau.sql
$ddl.Replace('QuanLyGiaoVu', 'QuanLyGiaoVu_Test') |
    Set-Content -Encoding UTF8 (Join-Path $testSqlDir 'QuanLyGiaoVu_API.sql')
$seed.Replace('QuanLyGiaoVu', 'QuanLyGiaoVu_Test') |
    Set-Content -Encoding UTF8 (Join-Path $testSqlDir 'QuanLyGiaoVu_DuLieuMau.sql')

$server = Read-Host 'SQL Server instance'
sqlcmd -S $server -E -I -b -i (Join-Path $testSqlDir 'QuanLyGiaoVu_API.sql')
sqlcmd -S $server -E -I -b -i (Join-Path $testSqlDir 'QuanLyGiaoVu_DuLieuMau.sql')
```

`-I` bật `QUOTED_IDENTIFIER`; `-b` trả lỗi nếu script SQL thất bại. Ví dụ dùng
xác thực Windows (`-E`). Nếu dùng tài khoản SQL Server, thay `-E` bằng `-U`
và nhập thông tin xác thực theo chính sách nội bộ; không thêm mật khẩu vào
lệnh. Chỉ áp dụng các script lên database kiểm thử được phép tạo và chưa có dữ
liệu.

## Tạo tài khoản Admin

Sau khi cấu hình kết nối tới database cần dùng:

```powershell
python init_admin.py
```

Chương trình yêu cầu tên đăng nhập, mật khẩu và xác nhận mật khẩu; mật khẩu
được nhập ẩn. Chương trình chỉ tạo Admin đầu tiên khi database chưa có Admin.
Tài khoản đăng ký qua `/auth/register` là GiaoVu chưa kích hoạt; Admin kích
hoạt tài khoản qua API quản lý tài khoản.

## Chạy API

Đặt các biến môi trường cần thiết hoặc cấu hình `.env` cục bộ, rồi chạy tại
thư mục dự án:

```powershell
uvicorn app.main:app --reload
```

Swagger UI: `http://127.0.0.1:8000/docs`. Khi nạp ứng dụng, SQLAlchemy gọi
`Base.metadata.create_all` cho bảng tài khoản `TAIKHOAN`; tám bảng nghiệp vụ
được tạo bởi script SQL.

## Chức năng và phân quyền

API cung cấp các nhóm endpoint: xác thực, quản lý tài khoản, học viên, lớp,
khoa, giáo viên, môn học, môn học điều kiện, phân công giảng dạy, kết quả thi
và thống kê. Danh sách operation hiện tại được phản ánh trong OpenAPI.

- **Admin:** được cấp tất cả quyền trong chính sách ứng dụng.
- **GiaoVu:** được đọc, tạo và cập nhật dữ liệu nghiệp vụ, xem thống kê; không
  được xóa dữ liệu hoặc quản lý tài khoản.
- Chưa có vai trò HOCVIEN.

Kết quả thi được kiểm tra bằng các lớp quy tắc riêng: điểm trong khoảng 0–10
với tối đa hai chữ số thập phân; tối đa ba lần thi liên tiếp; môn đã học xong
trước ngày thi; lần thi trước dưới 5 mới được thi lại; ngày thi sau muộn hơn
lần trước; chỉ cập nhật hoặc xóa lần thi cuối. Sau khi thay đổi kết quả, API
tính lại `DIEMTB`, `XEPLOAI` và `GHICHU` trong cùng transaction. `KQUA` là cột
tính toán của SQL Server và không được gửi khi ghi.

## Unit test

Từ thư mục dự án, chạy:

```powershell
python -m pytest tests/unit_tests -q
```

Unit test dùng mock và không cần kết nối SQL Server. Kết quả chạy gần nhất
trong bản kiểm thử cô lập không có `.env`: **97 passed**, một cảnh báo
deprecation từ `starlette.testclient`.

Các kiểm tra database-free của runner tích hợp:

```powershell
python -m pytest tests/integration_tests/test_live_api_checks.py -q
```

## Kiểm thử tích hợp trên database test

1. Nạp hai bản sao script lên database riêng `QuanLyGiaoVu_Test` như hướng dẫn
   ở trên; không dùng database đang có dữ liệu thật.
2. Cấu hình ứng dụng trỏ tới `QuanLyGiaoVu_Test`, tạo Admin và khởi động API.
3. Mở một PowerShell tương tác khác, đặt `DB_NAME` thành
   `QuanLyGiaoVu_Test`. Cung cấp các biến kết nối cần thiết hoặc nhập thông tin
   khi runner yêu cầu.
4. Chạy từ thư mục dự án:

   ```powershell
   python tests/integration_tests/run_live_api_checks.py
   ```

Runner yêu cầu nhập username Admin và đọc mật khẩu bằng prompt ẩn. Trước khi
thực hiện thao tác ghi, runner kết nối trực tiếp và xác nhận
`SELECT DB_NAME()` trả về đúng `QuanLyGiaoVu_Test`. Runner kiểm tra route bằng
Admin và GiaoVu, sau đó xác minh các trường `DIEMTB`, `XEPLOAI`, `GHICHU` sau
khi thêm, sửa và xóa kết quả thi. Dữ liệu điểm thử được xóa theo thứ tự lần
thi mới nhất trước; tài khoản GiaoVu kiểm thử được vô hiệu hóa. Mật khẩu và
token không được ghi vào báo cáo hay Postman collection.

Kết quả tích hợp gần nhất trong
`tests/integration_tests/live_api_test_report.txt` (23/12/2026):
**141 PASS, 0 FAIL, 0 CHƯA GỌI**. Đây là kết quả chạy trên SQL Server kiểm
thử `QuanLyGiaoVu_Test`, không phải một lần chạy từ mock.

## Hạn chế đã biết

- Chưa có vai trò HOCVIEN.
- Chưa xử lý ghi đồng thời giữa nhiều yêu cầu cập nhật.
- Ràng buộc nghiệp vụ được kiểm tra ở API; ghi trực tiếp bằng SQL không đi
  qua các bước kiểm tra của API và có thể bỏ qua chúng.

