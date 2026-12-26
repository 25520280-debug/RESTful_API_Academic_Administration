# AcademicAdministration

RESTful API quản lý giáo vụ, triển khai bằng FastAPI, Pydantic, SQLAlchemy,
PyODBC và Microsoft SQL Server theo luồng Router → Service → Repository.

## Phạm vi

Phiên bản tối giản có 7 bảng: `KHOA`, `GIAOVIEN`, `LOP`, `HOCVIEN`,
`MONHOC`, `KETQUATHI` và `TAIKHOAN`. API giữ xác thực/tài khoản cùng sáu
nhóm dữ liệu nghiệp vụ: khoa, giáo viên, lớp, học viên, môn học và kết quả
thi. Các API môn học tiên quyết, phân công giảng dạy và thống kê đã được bỏ.

Một kết quả thi được định danh duy nhất bởi `(MAHV, MAMH)`; điểm nằm trong
khoảng 0–10. Sau khi thêm, sửa hoặc xóa điểm, API tính lại điểm trung bình
cộng của các môn có kết quả, làm tròn hai chữ số, và xếp loại:

| Điểm trung bình | Mã xếp loại |
|---|---|
| Từ 9.0 | `XS` |
| Từ 8.0 đến dưới 9.0 | `G` |
| Từ 6.5 đến dưới 8.0 | `K` |
| Từ 5.0 đến dưới 6.5 | `TB` |
| Dưới 5.0 | `Y` |

Học viên chưa có điểm nhận `DIEMTB`/`XEPLOAI` là `null`. `KQUA` được SQL
Server tính từ điểm. Sĩ số lớp được truy vấn từ số học viên đang thuộc lớp;
client không thể ghi `SISO`. Lớp trưởng phải là học viên của lớp đó, và
trưởng khoa phải là giáo viên thuộc khoa. Các quan hệ này để trống khi tạo
mới rồi gán sau khi tạo đủ bản ghi.

`MUCLUONG` là số nguyên theo đồng Việt Nam (VND); ví dụ `15000000` tương
đương 15.000.000 VND. Không truyền dấu phân cách hoặc ký hiệu tiền tệ.

Quy tắc RB11 vẫn được giữ theo yêu cầu trước đó: học viên phải đủ 18 tuổi
tại ngày tạo/cập nhật; ngày sinh nhật thứ 18 được tính chính xác.

## Yêu cầu và cài đặt

- Python tương thích với các phiên bản trong `requirements.txt`.
- Microsoft SQL Server và ODBC Driver for SQL Server.
- `sqlcmd` để nạp script bằng dòng lệnh (hoặc SSMS).

Tại thư mục dự án trong PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Tạo database mới

Chỉ chạy hai script sau trên một database trống:

1. `.\DATABASE\QuanLyGiaoVu_API.sql`
2. `.\DATABASE\QuanLyGiaoVu_DuLieuMau.sql`

DDL tạo 7 bảng và các ràng buộc; seed nạp dữ liệu mẫu gồm một điểm cho mỗi
cặp học viên/môn học. Scripts này là schema mới và không phải migration:
không chạy chúng lên database cũ hoặc database đang có dữ liệu cần giữ.

Để chạy tích hợp an toàn, tạo database riêng tên `QuanLyGiaoVu_Test` và nạp
hai script trên đó. Không dùng database thật.

## Cấu hình và chạy

Ứng dụng đọc biến môi trường hoặc `.env` cục bộ. Không commit `.env` hoặc ghi
secret vào tài liệu.

| Biến | Mô tả |
|---|---|
| `DB_SERVER` | SQL Server/instance. |
| `DB_NAME` | Tên database. |
| `DB_DRIVER` | ODBC driver. |
| `DB_TRUSTED_CONNECTION` | Dùng xác thực Windows hay SQL Server. |
| `DB_TRUST_SERVER_CERT` | Cấu hình chứng chỉ máy chủ. |
| `DB_USER`, `DB_PASSWORD` | Chỉ dùng khi chọn xác thực SQL Server. |
| `SECRET_KEY` | Khóa ký JWT, giữ bí mật. |

Tạo Admin đầu tiên trong database đã cấu hình:

```powershell
python init_admin.py
```

Đăng ký tài khoản qua `POST /auth/register` tạo tài khoản `GiaoVu` chưa kích
hoạt. Admin kích hoạt tài khoản trước khi đăng nhập. Chạy API:

```powershell
uvicorn app.main:app --reload
```

Swagger UI: `http://127.0.0.1:8000/docs`.

## Xác thực và quyền

JWT và bcrypt được giữ lại. Người chưa đăng nhập chỉ gọi được đăng ký/đăng
nhập.

- **Admin:** quản lý tài khoản, dữ liệu nghiệp vụ và xóa dữ liệu.
- **GiaoVu:** đọc, thêm và cập nhật dữ liệu nghiệp vụ; không được quản lý/xóa
  tài khoản hoặc xóa dữ liệu nghiệp vụ.
- Không thể tự đăng ký với vai trò Admin; vai trò mới là GiaoVu chưa kích
  hoạt.
- Không thể vô hiệu hóa hoặc xóa Admin hoạt động cuối cùng.

## Kiểm thử

Unit test dùng mock và không kết nối SQL Server:

```powershell
python -m pytest tests/unit_tests -q
```

Postman collection gồm các endpoint hiện hỗ trợ tại
`tests/api_tests/AcademicAdministration.postman_collection.json`. Gửi request
đăng nhập để lưu JWT vào collection, sau đó dùng Swagger UI tại
`http://127.0.0.1:8000/docs` hoặc Postman để kiểm tra API thủ công. Unit test
đối chiếu collection với hợp đồng OpenAPI; không chạy integration test trên
SQL Server.
