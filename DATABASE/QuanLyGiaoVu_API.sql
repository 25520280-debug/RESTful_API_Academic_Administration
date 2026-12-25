/* =====================================================================
   CSDL QUẢN LÝ GIÁO VỤ - Phiên bản dùng cho RESTful API (SQL Server)
   Thay đổi so với bản gốc:
     1. Mọi cột chữ tiếng Việt dùng nvarchar và giá trị có dấu (Nữ, Đạt, Không đạt).
        Khi INSERT thủ công bằng SQL phải có tiền tố N, VD: N'Nguyễn Văn A', N'Nữ'.
        (Cột mã như MAHV, MAKHOA và mã viết tắt XEPLOAI giữ nguyên varchar/char.)
     2. smalldatetime -> date cho các cột chỉ có ngày; money -> decimal
     3. KQUA là cột tính toán (computed) -> không bao giờ lệch với DIEM
     4. Kiểm tra tuổi chính xác theo ngày (không chỉ so sánh năm)
     5. ON DELETE SET NULL cho các tham chiếu tùy chọn tới GIAOVIEN
   Không thêm cột mới ngoài đề bài. Không có trigger, view, chỉ mục phụ.
   Dữ liệu mẫu nằm ở file QuanLyGiaoVu_DuLieuMau.sql.
   ===================================================================== */

-- Bỏ comment 2 dòng dưới nếu muốn tạo lại CSDL từ đầu (MẤT DỮ LIỆU!)
-- IF DB_ID('QuanLyGiaoVu') IS NOT NULL BEGIN ALTER DATABASE QuanLyGiaoVu SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE QuanLyGiaoVu; END
-- GO

IF DB_ID('QuanLyGiaoVu') IS NULL
    CREATE DATABASE QuanLyGiaoVu;
GO
USE QuanLyGiaoVu;
GO

/* =====================================================================
   PHẦN 1. TẠO BẢNG + KHÓA CHÍNH
   ===================================================================== */

CREATE TABLE KHOA (
    MAKHOA     varchar(4)    NOT NULL,
    TENKHOA    nvarchar(40)  NOT NULL,
    NGTLAP     date          NULL,
    TRGKHOA    char(4)       NULL,              -- mã giáo viên là trưởng khoa
    CONSTRAINT PK_KHOA PRIMARY KEY (MAKHOA)
);

CREATE TABLE GIAOVIEN (
    MAGV       char(4)       NOT NULL,
    HOTEN      nvarchar(40)  NOT NULL,
    HOCVI      nvarchar(10)  NULL,
    HOCHAM     nvarchar(10)  NULL,              -- cho phép NULL (chưa có học hàm)
    GIOITINH   nvarchar(3)   NULL,
    NGSINH     date          NULL,
    NGVL       date          NULL,
    HESO       numeric(4,2)  NULL,
    MUCLUONG   decimal(18,2) NULL,
    MAKHOA     varchar(4)    NULL,
    CONSTRAINT PK_GIAOVIEN PRIMARY KEY (MAGV)
);

CREATE TABLE LOP (
    MALOP      char(3)       NOT NULL,
    TENLOP     nvarchar(40)  NOT NULL,
    TRGLOP     char(5)       NULL,              -- mã học viên là lớp trưởng
    SISO       tinyint       NULL,              -- sỉ số lớp
    MAGVCN     char(4)       NULL,              -- giáo viên chủ nhiệm
    CONSTRAINT PK_LOP PRIMARY KEY (MALOP)
);

CREATE TABLE HOCVIEN (
    MAHV       char(5)       NOT NULL,
    HO         nvarchar(40)  NOT NULL,
    TEN        nvarchar(10)  NOT NULL,
    NGSINH     date          NULL,
    GIOITINH   nvarchar(3)   NULL,
    NOISINH    nvarchar(40)  NULL,
    MALOP      char(3)       NOT NULL,
    GHICHU     nvarchar(50)  NULL,              -- 3 cột này theo câu I.1 của đề
    DIEMTB     numeric(4,2)  NULL,
    XEPLOAI    varchar(5)    NULL,
    CONSTRAINT PK_HOCVIEN PRIMARY KEY (MAHV)
);

CREATE TABLE MONHOC (
    MAMH       varchar(10)   NOT NULL,
    TENMH      nvarchar(40)  NOT NULL,
    TCLT       tinyint       NULL,
    TCTH       tinyint       NULL,
    MAKHOA     varchar(4)    NULL,
    CONSTRAINT PK_MONHOC PRIMARY KEY (MAMH)
);

CREATE TABLE DIEUKIEN (
    MAMH        varchar(10)  NOT NULL,
    MAMH_TRUOC  varchar(10)  NOT NULL,
    CONSTRAINT PK_DIEUKIEN PRIMARY KEY (MAMH, MAMH_TRUOC)
);

CREATE TABLE GIANGDAY (
    MALOP      char(3)       NOT NULL,
    MAMH       varchar(10)   NOT NULL,
    MAGV       char(4)       NULL,
    HOCKY      tinyint       NULL,
    NAM        smallint      NULL,
    TUNGAY     date          NULL,
    DENNGAY    date          NULL,
    CONSTRAINT PK_GIANGDAY PRIMARY KEY (MALOP, MAMH)
);

CREATE TABLE KETQUATHI (
    MAHV       char(5)       NOT NULL,
    MAMH       varchar(10)   NOT NULL,
    LANTHI     tinyint       NOT NULL,
    NGTHI      date          NULL,
    DIEM       numeric(4,2)  NULL,              -- 2 chữ số lẻ, VD: 6.22
    -- KQUA tự tính từ DIEM: client không cần (và không thể) gửi lên
    KQUA       AS (CASE WHEN DIEM IS NULL THEN NULL
                        WHEN DIEM >= 5    THEN N'Đạt'
                        ELSE N'Không đạt' END) PERSISTED,
    CONSTRAINT PK_KETQUATHI PRIMARY KEY (MAHV, MAMH, LANTHI)
);
GO

/* =====================================================================
   PHẦN 2. KHÓA NGOẠI
   ===================================================================== */

-- GIAOVIEN -> KHOA
ALTER TABLE GIAOVIEN ADD CONSTRAINT FK_GIAOVIEN_KHOA
    FOREIGN KEY (MAKHOA) REFERENCES KHOA(MAKHOA);

-- KHOA -> GIAOVIEN (trưởng khoa): xóa giáo viên thì trưởng khoa tự về NULL
ALTER TABLE KHOA ADD CONSTRAINT FK_KHOA_TRGKHOA
    FOREIGN KEY (TRGKHOA) REFERENCES GIAOVIEN(MAGV) ON DELETE SET NULL;

-- LOP -> GIAOVIEN (chủ nhiệm): xóa giáo viên thì chủ nhiệm tự về NULL
ALTER TABLE LOP ADD CONSTRAINT FK_LOP_MAGVCN
    FOREIGN KEY (MAGVCN) REFERENCES GIAOVIEN(MAGV) ON DELETE SET NULL;

-- HOCVIEN -> LOP
ALTER TABLE HOCVIEN ADD CONSTRAINT FK_HOCVIEN_LOP
    FOREIGN KEY (MALOP) REFERENCES LOP(MALOP);

/* RB 9: lớp trưởng phải là học viên của lớp đó (khóa ngoại kép, không cần trigger).
   Không dùng được SET NULL ở đây vì MALOP là khóa chính của LOP:
   muốn xóa học viên đang là lớp trưởng, API phải đặt LOP.TRGLOP = NULL trước. */
ALTER TABLE HOCVIEN ADD CONSTRAINT UQ_HOCVIEN_MAHV_MALOP UNIQUE (MAHV, MALOP);
ALTER TABLE LOP ADD CONSTRAINT FK_LOP_TRGLOP
    FOREIGN KEY (TRGLOP, MALOP) REFERENCES HOCVIEN(MAHV, MALOP);

-- MONHOC -> KHOA
ALTER TABLE MONHOC ADD CONSTRAINT FK_MONHOC_KHOA
    FOREIGN KEY (MAKHOA) REFERENCES KHOA(MAKHOA);

-- DIEUKIEN -> MONHOC
ALTER TABLE DIEUKIEN ADD CONSTRAINT FK_DIEUKIEN_MAMH
    FOREIGN KEY (MAMH) REFERENCES MONHOC(MAMH);
ALTER TABLE DIEUKIEN ADD CONSTRAINT FK_DIEUKIEN_MAMH_TRUOC
    FOREIGN KEY (MAMH_TRUOC) REFERENCES MONHOC(MAMH);

-- GIANGDAY -> LOP, MONHOC, GIAOVIEN
ALTER TABLE GIANGDAY ADD CONSTRAINT FK_GIANGDAY_LOP
    FOREIGN KEY (MALOP) REFERENCES LOP(MALOP);
ALTER TABLE GIANGDAY ADD CONSTRAINT FK_GIANGDAY_MONHOC
    FOREIGN KEY (MAMH) REFERENCES MONHOC(MAMH);
ALTER TABLE GIANGDAY ADD CONSTRAINT FK_GIANGDAY_GIAOVIEN
    FOREIGN KEY (MAGV) REFERENCES GIAOVIEN(MAGV);

-- KETQUATHI -> HOCVIEN, MONHOC
ALTER TABLE KETQUATHI ADD CONSTRAINT FK_KETQUATHI_HOCVIEN
    FOREIGN KEY (MAHV) REFERENCES HOCVIEN(MAHV);
ALTER TABLE KETQUATHI ADD CONSTRAINT FK_KETQUATHI_MONHOC
    FOREIGN KEY (MAMH) REFERENCES MONHOC(MAMH);
GO

/* =====================================================================
   PHẦN 3. RÀNG BUỘC NGHIỆP VỤ (CHECK) - số thứ tự theo đề bài
   ===================================================================== */

-- RB 2: MAHV gồm 5 ký tự: 3 ký tự đầu là mã lớp, 2 ký tự cuối là số thứ tự
ALTER TABLE HOCVIEN ADD CONSTRAINT CK_HOCVIEN_MAHV
    CHECK (MAHV LIKE '___[0-9][0-9]' AND LEFT(MAHV, 3) = MALOP);

-- RB 3: giới tính chỉ là N'Nam' hoặc N'Nữ'
ALTER TABLE HOCVIEN ADD CONSTRAINT CK_HOCVIEN_GIOITINH
    CHECK (GIOITINH IN (N'Nam', N'Nữ'));
ALTER TABLE GIAOVIEN ADD CONSTRAINT CK_GIAOVIEN_GIOITINH
    CHECK (GIOITINH IN (N'Nam', N'Nữ'));

-- RB 4: điểm từ 0 đến 10 (numeric(4,2) lưu tối đa 2 số lẻ)
ALTER TABLE KETQUATHI ADD CONSTRAINT CK_KETQUATHI_DIEM
    CHECK (DIEM BETWEEN 0 AND 10);

-- RB 5: đã xử lý bằng cột tính toán KQUA (Đạt nếu >= 5, Không đạt nếu < 5)

-- RB 6: thi một môn tối đa 3 lần
ALTER TABLE KETQUATHI ADD CONSTRAINT CK_KETQUATHI_LANTHI
    CHECK (LANTHI BETWEEN 1 AND 3);

-- RB 7: học kỳ từ 1 đến 3
ALTER TABLE GIANGDAY ADD CONSTRAINT CK_GIANGDAY_HOCKY
    CHECK (HOCKY BETWEEN 1 AND 3);

-- RB 8: học vị chỉ có thể là CN, KS, Ths, TS, PTS
ALTER TABLE GIAOVIEN ADD CONSTRAINT CK_GIAOVIEN_HOCVI
    CHECK (HOCVI IN (N'CN', N'KS', N'Ths', N'TS', N'PTS'));

-- RB 11: học viên ít nhất 18 tuổi (tính chính xác theo ngày, tại thời điểm ghi)
ALTER TABLE HOCVIEN ADD CONSTRAINT CK_HOCVIEN_TUOI
    CHECK (NGSINH <= DATEADD(YEAR, -18, CAST(GETDATE() AS date)));

-- RB 12: ngày bắt đầu giảng dạy < ngày kết thúc
ALTER TABLE GIANGDAY ADD CONSTRAINT CK_GIANGDAY_NGAY
    CHECK (TUNGAY < DENNGAY);

-- RB 13: giáo viên vào làm ít nhất 22 tuổi (chính xác theo ngày)
ALTER TABLE GIAOVIEN ADD CONSTRAINT CK_GIAOVIEN_NGVL
    CHECK (NGVL >= DATEADD(YEAR, 22, NGSINH));

-- RB 14: chênh lệch tín chỉ lý thuyết và thực hành không quá 3
ALTER TABLE MONHOC ADD CONSTRAINT CK_MONHOC_TINCHI
    CHECK (ABS(CAST(TCLT AS int) - CAST(TCTH AS int)) <= 3);

-- RB 18 (một phần): MAMH khác MAMH_TRUOC trong cùng một bộ
ALTER TABLE DIEUKIEN ADD CONSTRAINT CK_DIEUKIEN_KHAC
    CHECK (MAMH <> MAMH_TRUOC);

-- Ràng buộc miền giá trị cho các cột bổ sung
ALTER TABLE HOCVIEN ADD CONSTRAINT CK_HOCVIEN_DIEMTB
    CHECK (DIEMTB BETWEEN 0 AND 10);
ALTER TABLE HOCVIEN ADD CONSTRAINT CK_HOCVIEN_XEPLOAI
    CHECK (XEPLOAI IN ('XS', 'G', 'K', 'TB', 'Y'));
ALTER TABLE GIAOVIEN ADD CONSTRAINT CK_GIAOVIEN_LUONG
    CHECK (HESO > 0 AND MUCLUONG >= 0);
GO

/* =====================================================================
   GHI CHÚ - các ràng buộc API phải tự kiểm tra (trong service + transaction):
   - RB 10: trưởng khoa phải là GV thuộc khoa và có học vị TS/PTS
   - RB 15: chỉ được thi khi lớp đã học xong môn
   - RB 16: mỗi học kỳ một lớp học tối đa 3 môn
   - RB 17: sỉ số = số học viên thực tế của lớp
   - RB 18 (phần còn lại): không tồn tại đồng thời (A,B) và (B,A)
   - RB 19: GV cùng học vị, học hàm, hệ số thì cùng mức lương
   - RB 20, 21: điều kiện thi lại và thứ tự ngày thi giữa các lần
   - RB 22: thứ tự môn học trước/sau khi phân công giảng dạy
   - RB 23: GV chỉ dạy môn thuộc khoa mình
   ===================================================================== */
