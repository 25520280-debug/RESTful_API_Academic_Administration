/* =====================================================================
   DỮ LIỆU MẪU - CSDL QUẢN LÝ GIÁO VỤ
   - Chạy SAU khi đã chạy QuanLyGiaoVu_API.sql, trên CSDL còn trống.
   - Chuỗi tiếng Việt có dấu và có tiền tố N.
   - Ngày dùng định dạng ISO (YYYY-MM-DD) cho cột kiểu date.
   - KETQUATHI.KQUA là cột tính toán nên không INSERT.
   - GHICHU, DIEMTB, XEPLOAI (HOCVIEN) để NULL: sẽ được tính ở câu II.2-II.4.
   - Thứ tự nạp tránh tham chiếu vòng: KHOA -> GIAOVIEN -> LOP -> HOCVIEN,
     sau đó UPDATE KHOA.TRGKHOA và LOP.TRGLOP.
   ===================================================================== */

USE QuanLyGiaoVu;
GO

SET XACT_ABORT ON;

IF EXISTS (SELECT 1 FROM KHOA)
    THROW 50000, N'CSDL đã có dữ liệu, không nạp lại dữ liệu mẫu.', 1;

BEGIN TRANSACTION;

/* ---------- KHOA (TRGKHOA cập nhật sau) ---------- */
INSERT INTO KHOA (MAKHOA, TENKHOA, NGTLAP) VALUES
('KHMT', N'Khoa học máy tính',      '2005-06-07'),
('HTTT', N'Hệ thống thông tin',     '2005-06-07'),
('CNPM', N'Công nghệ phần mềm',     '2005-06-07'),
('MTT',  N'Mạng và truyền thông',   '2005-10-20'),
('KTMT', N'Kỹ thuật máy tính',      '2005-12-20');

/* ---------- GIAOVIEN ---------- */
INSERT INTO GIAOVIEN (MAGV, HOTEN, HOCVI, HOCHAM, GIOITINH, NGSINH, NGVL, HESO, MUCLUONG, MAKHOA) VALUES
('GV01', N'Hồ Thanh Sơn',       N'PTS', N'GS',  N'Nam', '1950-05-02', '2004-01-11', 5.00, 2250000, 'KHMT'),
('GV02', N'Trần Tâm Thanh',     N'TS',  N'PGS', N'Nam', '1965-12-17', '2004-04-20', 4.50, 2025000, 'HTTT'),
('GV03', N'Đỗ Nghiêm Phụng',    N'TS',  N'GS',  N'Nữ',  '1950-08-01', '2004-09-23', 4.00, 1800000, 'CNPM'),
('GV04', N'Trần Nam Sơn',       N'TS',  N'PGS', N'Nam', '1961-02-22', '2005-01-12', 4.50, 2025000, 'KTMT'),
('GV05', N'Mai Thành Danh',     N'Ths', N'GV',  N'Nam', '1958-03-12', '2005-01-12', 3.00, 1350000, 'HTTT'),
('GV06', N'Trần Đoàn Hùng',     N'TS',  N'GV',  N'Nam', '1953-03-11', '2005-01-12', 4.50, 2025000, 'KHMT'),
('GV07', N'Nguyễn Minh Tiến',   N'Ths', N'GV',  N'Nam', '1971-11-23', '2005-03-01', 4.00, 1800000, 'KHMT'),
('GV08', N'Lê Thị Trân',        N'KS',  NULL,   N'Nữ',  '1974-03-26', '2005-03-01', 1.69,  760500, 'KHMT'),
('GV09', N'Nguyễn Tố Lan',      N'Ths', N'GV',  N'Nữ',  '1966-12-31', '2005-03-01', 4.00, 1800000, 'HTTT'),
('GV10', N'Lê Trần Anh Loan',   N'KS',  NULL,   N'Nữ',  '1972-07-17', '2005-03-01', 1.86,  837000, 'CNPM'),
('GV11', N'Hồ Thanh Tùng',      N'CN',  N'GV',  N'Nam', '1980-01-12', '2005-05-15', 2.67, 1201500, 'MTT'),
('GV12', N'Trần Vân Anh',       N'CN',  NULL,   N'Nữ',  '1981-03-29', '2005-05-15', 1.69,  760500, 'CNPM'),
('GV13', N'Nguyễn Linh Đan',    N'CN',  NULL,   N'Nữ',  '1980-05-23', '2005-05-15', 1.69,  760500, 'KTMT'),
('GV14', N'Trương Minh Châu',   N'Ths', N'GV',  N'Nữ',  '1976-11-30', '2005-05-15', 3.00, 1350000, 'MTT'),
('GV15', N'Lê Hà Thanh',        N'Ths', N'GV',  N'Nam', '1978-05-04', '2005-05-15', 3.00, 1350000, 'KHMT');

/* Trưởng khoa (theo đề; KTMT chưa có trưởng khoa) */
UPDATE KHOA SET TRGKHOA = 'GV01' WHERE MAKHOA = 'KHMT';
UPDATE KHOA SET TRGKHOA = 'GV02' WHERE MAKHOA = 'HTTT';
UPDATE KHOA SET TRGKHOA = 'GV04' WHERE MAKHOA = 'CNPM';
UPDATE KHOA SET TRGKHOA = 'GV03' WHERE MAKHOA = 'MTT';

/* ---------- LOP (TRGLOP cập nhật sau khi có HOCVIEN) ---------- */
INSERT INTO LOP (MALOP, TENLOP, SISO, MAGVCN) VALUES
('K11', N'Lớp 1 khóa 1', 11, 'GV07'),
('K12', N'Lớp 2 khóa 1', 12, 'GV09'),
('K13', N'Lớp 3 khóa 1', 12, 'GV14');

/* ---------- HOCVIEN ---------- */
INSERT INTO HOCVIEN (MAHV, HO, TEN, NGSINH, GIOITINH, NOISINH, MALOP) VALUES
('K1101', N'Nguyễn Văn',       N'A',     '1986-01-27', N'Nam', N'TpHCM',      'K11'),
('K1102', N'Trần Ngọc',        N'Hân',   '1986-03-14', N'Nữ',  N'Kiên Giang', 'K11'),
('K1103', N'Hà Duy',           N'Lập',   '1986-04-18', N'Nam', N'Nghệ An',    'K11'),
('K1104', N'Trần Ngọc',        N'Linh',  '1986-03-30', N'Nữ',  N'Tây Ninh',   'K11'),
('K1105', N'Trần Minh',        N'Long',  '1986-02-27', N'Nam', N'TpHCM',      'K11'),
('K1106', N'Lê Nhật',          N'Minh',  '1986-01-24', N'Nam', N'TpHCM',      'K11'),
('K1107', N'Nguyễn Như',       N'Nhựt',  '1986-01-27', N'Nam', N'Hà Nội',     'K11'),
('K1108', N'Nguyễn Mạnh',      N'Tâm',   '1986-02-27', N'Nam', N'Kiên Giang', 'K11'),
('K1109', N'Phan Thị Thanh',   N'Tâm',   '1986-01-27', N'Nữ',  N'Vĩnh Long',  'K11'),
('K1110', N'Lê Hoài',          N'Thương','1986-02-05', N'Nữ',  N'Cần Thơ',    'K11'),
('K1111', N'Lê Hà',            N'Vinh',  '1986-12-25', N'Nam', N'Vĩnh Long',  'K11'),
('K1201', N'Nguyễn Văn',       N'B',     '1986-02-11', N'Nam', N'TpHCM',      'K12'),
('K1202', N'Nguyễn Thị Kim',   N'Duyên', '1986-01-18', N'Nữ',  N'TpHCM',      'K12'),
('K1203', N'Trần Thị Kim',     N'Duyên', '1986-09-17', N'Nữ',  N'TpHCM',      'K12'),
('K1204', N'Trương Mỹ',        N'Hạnh',  '1986-05-19', N'Nữ',  N'Đồng Nai',   'K12'),
('K1205', N'Nguyễn Thanh',     N'Nam',   '1986-04-17', N'Nam', N'TpHCM',      'K12'),
('K1206', N'Nguyễn Thị Trúc',  N'Thanh', '1986-03-04', N'Nữ',  N'Kiên Giang', 'K12'),
('K1207', N'Trần Thị Bích',    N'Thủy',  '1986-02-08', N'Nữ',  N'Nghệ An',    'K12'),
('K1208', N'Huỳnh Thị Kim',    N'Triều', '1986-04-08', N'Nữ',  N'Tây Ninh',   'K12'),
('K1209', N'Phạm Thanh',       N'Triều', '1986-02-23', N'Nam', N'TpHCM',      'K12'),
('K1210', N'Ngô Thanh',        N'Tuấn',  '1986-02-14', N'Nam', N'TpHCM',      'K12'),
('K1211', N'Đỗ Thị',           N'Xuân',  '1986-03-09', N'Nữ',  N'Hà Nội',     'K12'),
('K1212', N'Lê Thị Phi',       N'Yến',   '1986-03-12', N'Nữ',  N'TpHCM',      'K12'),
('K1301', N'Nguyễn Thị Kim',   N'Cúc',   '1986-06-09', N'Nữ',  N'Kiên Giang', 'K13'),
('K1302', N'Trương Thị Mỹ',    N'Hiền',  '1986-03-18', N'Nữ',  N'Nghệ An',    'K13'),
('K1303', N'Lê Đức',           N'Hiền',  '1986-03-21', N'Nam', N'Tây Ninh',   'K13'),
('K1304', N'Lê Quang',         N'Hiển',  '1986-04-18', N'Nam', N'TpHCM',      'K13'),
('K1305', N'Lê Thị',           N'Hương', '1986-03-27', N'Nữ',  N'TpHCM',      'K13'),
('K1306', N'Nguyễn Thái',      N'Hữu',   '1986-03-30', N'Nam', N'Hà Nội',     'K13'),
('K1307', N'Trần Minh',        N'Mẫn',   '1986-05-28', N'Nam', N'TpHCM',      'K13'),
('K1308', N'Nguyễn Hiếu',      N'Nghĩa', '1986-04-08', N'Nam', N'Kiên Giang', 'K13'),
('K1309', N'Nguyễn Trung',     N'Nghĩa', '1987-01-18', N'Nam', N'Nghệ An',    'K13'),
('K1310', N'Trần Thị Hồng',    N'Thắm',  '1986-04-22', N'Nữ',  N'Tây Ninh',   'K13'),
('K1311', N'Trần Minh',        N'Thức',  '1986-04-04', N'Nam', N'TpHCM',      'K13'),
('K1312', N'Nguyễn Thị Kim',   N'Yến',   '1986-09-07', N'Nữ',  N'TpHCM',      'K13');

/* Lớp trưởng (phải là học viên của chính lớp đó) */
UPDATE LOP SET TRGLOP = 'K1108' WHERE MALOP = 'K11';
UPDATE LOP SET TRGLOP = 'K1205' WHERE MALOP = 'K12';
UPDATE LOP SET TRGLOP = 'K1305' WHERE MALOP = 'K13';

/* ---------- MONHOC ---------- */
INSERT INTO MONHOC (MAMH, TENMH, TCLT, TCTH, MAKHOA) VALUES
('THDC',      N'Tin học đại cương',                    4, 1, 'KHMT'),
('CTRR',      N'Cấu trúc rời rạc',                     5, 2, 'KHMT'),
('CSDL',      N'Cơ sở dữ liệu',                        3, 1, 'HTTT'),
('CTDLGT',    N'Cấu trúc dữ liệu và giải thuật',       3, 1, 'KHMT'),
('PTTKTT',    N'Phân tích thiết kế thuật toán',        3, 0, 'KHMT'),
('DHMT',      N'Đồ họa máy tính',                      3, 1, 'KHMT'),
('KTMT',      N'Kiến trúc máy tính',                   3, 0, 'KTMT'),
('TKCSDL',    N'Thiết kế cơ sở dữ liệu',               3, 1, 'HTTT'),
('PTTKHTTT',  N'Phân tích thiết kế hệ thống thông tin',4, 1, 'HTTT'),
('HDH',       N'Hệ điều hành',                         4, 1, 'KTMT'),
('NMCNPM',    N'Nhập môn công nghệ phần mềm',          3, 0, 'CNPM'),
('LTCFW',     N'Lập trình C for win',                  3, 1, 'CNPM'),
('LTHDT',     N'Lập trình hướng đối tượng',            3, 1, 'CNPM');

/* ---------- DIEUKIEN ---------- */
INSERT INTO DIEUKIEN (MAMH, MAMH_TRUOC) VALUES
('CSDL',     'CTRR'),
('CSDL',     'CTDLGT'),
('CTDLGT',   'THDC'),
('PTTKTT',   'THDC'),
('PTTKTT',   'CTDLGT'),
('DHMT',     'THDC'),
('LTHDT',    'THDC'),
('PTTKHTTT', 'CSDL');

/* ---------- GIANGDAY ---------- */
INSERT INTO GIANGDAY (MALOP, MAMH, MAGV, HOCKY, NAM, TUNGAY, DENNGAY) VALUES
('K11', 'THDC',   'GV07', 1, 2006, '2006-01-02', '2006-05-12'),
('K12', 'THDC',   'GV06', 1, 2006, '2006-01-02', '2006-05-12'),
('K13', 'THDC',   'GV15', 1, 2006, '2006-01-02', '2006-05-12'),
('K11', 'CTRR',   'GV02', 1, 2006, '2006-01-09', '2006-05-17'),
('K12', 'CTRR',   'GV02', 1, 2006, '2006-01-09', '2006-05-17'),
('K13', 'CTRR',   'GV08', 1, 2006, '2006-01-09', '2006-05-17'),
('K11', 'CSDL',   'GV05', 2, 2006, '2006-06-01', '2006-07-15'),
('K12', 'CSDL',   'GV09', 2, 2006, '2006-06-01', '2006-07-15'),
('K13', 'CTDLGT', 'GV15', 2, 2006, '2006-06-01', '2006-07-15'),
('K13', 'CSDL',   'GV05', 3, 2006, '2006-08-01', '2006-12-15'),
('K13', 'DHMT',   'GV07', 3, 2006, '2006-08-01', '2006-12-15'),
('K11', 'CTDLGT', 'GV15', 3, 2006, '2006-08-01', '2006-12-15'),
('K12', 'CTDLGT', 'GV15', 3, 2006, '2006-08-01', '2006-12-15'),
('K11', 'HDH',    'GV04', 1, 2007, '2007-01-02', '2007-02-18'),
('K12', 'HDH',    'GV04', 1, 2007, '2007-01-02', '2007-03-20'),
('K11', 'DHMT',   'GV07', 1, 2007, '2007-02-18', '2007-03-20');

/* ---------- KETQUATHI (KQUA tự tính từ DIEM) ---------- */
INSERT INTO KETQUATHI (MAHV, MAMH, LANTHI, NGTHI, DIEM) VALUES
('K1101', 'CSDL',   1, '2006-07-20', 10.00),
('K1101', 'CTDLGT', 1, '2006-12-28',  9.00),
('K1101', 'THDC',   1, '2006-05-20',  9.00),
('K1101', 'CTRR',   1, '2006-05-13',  9.50),
('K1102', 'CSDL',   1, '2006-07-20',  4.00),
('K1102', 'CSDL',   2, '2006-07-27',  4.25),
('K1102', 'CSDL',   3, '2006-08-10',  4.50),
('K1102', 'CTDLGT', 1, '2006-12-28',  4.50),
('K1102', 'CTDLGT', 2, '2007-01-05',  4.00),
('K1102', 'CTDLGT', 3, '2007-01-15',  6.00),
('K1102', 'THDC',   1, '2006-05-20',  5.00),
('K1102', 'CTRR',   1, '2006-05-13',  7.00),
('K1103', 'CSDL',   1, '2006-07-20',  3.50),
('K1103', 'CSDL',   2, '2006-07-27',  8.25),
('K1103', 'CTDLGT', 1, '2006-12-28',  7.00),
('K1103', 'THDC',   1, '2006-05-20',  8.00),
('K1103', 'CTRR',   1, '2006-05-13',  6.50),
('K1104', 'CSDL',   1, '2006-07-20',  3.75),
('K1104', 'CTDLGT', 1, '2006-12-28',  4.00),
('K1104', 'THDC',   1, '2006-05-20',  4.00),
('K1104', 'CTRR',   1, '2006-05-13',  4.00),
('K1104', 'CTRR',   2, '2006-05-20',  3.50),
('K1104', 'CTRR',   3, '2006-06-30',  4.00),
('K1201', 'CSDL',   1, '2006-07-20',  6.00),
('K1201', 'CTDLGT', 1, '2006-12-28',  5.00),
('K1201', 'THDC',   1, '2006-05-20',  8.50),
('K1201', 'CTRR',   1, '2006-05-13',  9.00),
('K1202', 'CSDL',   1, '2006-07-20',  8.00),
('K1202', 'CTDLGT', 1, '2006-12-28',  4.00),
('K1202', 'CTDLGT', 2, '2007-01-05',  5.00),
('K1202', 'THDC',   1, '2006-05-20',  4.00),
('K1202', 'THDC',   2, '2006-05-27',  4.00),
('K1202', 'CTRR',   1, '2006-05-13',  3.00),
('K1202', 'CTRR',   2, '2006-05-20',  4.00),
('K1202', 'CTRR',   3, '2006-06-30',  6.25),
('K1203', 'CSDL',   1, '2006-07-20',  9.25),
('K1203', 'CTDLGT', 1, '2006-12-28',  9.50),
('K1203', 'THDC',   1, '2006-05-20', 10.00),
('K1203', 'CTRR',   1, '2006-05-13', 10.00),
('K1204', 'CSDL',   1, '2006-07-20',  8.50),
('K1204', 'CTDLGT', 1, '2006-12-28',  6.75),
('K1204', 'THDC',   1, '2006-05-20',  4.00),
('K1204', 'CTRR',   1, '2006-05-13',  6.00),
('K1301', 'CSDL',   1, '2006-12-20',  4.25),
('K1301', 'CTDLGT', 1, '2006-07-25',  8.00),
('K1301', 'THDC',   1, '2006-05-20',  7.75),
('K1301', 'CTRR',   1, '2006-05-13',  8.00),
('K1302', 'CSDL',   1, '2006-12-20',  6.75),
('K1302', 'CTDLGT', 1, '2006-07-25',  5.00),
('K1302', 'THDC',   1, '2006-05-20',  8.00),
('K1302', 'CTRR',   1, '2006-05-13',  8.50),
('K1303', 'CSDL',   1, '2006-12-20',  4.00),
('K1303', 'CTDLGT', 1, '2006-07-25',  4.50),
('K1303', 'CTDLGT', 2, '2006-08-07',  4.00),
('K1303', 'CTDLGT', 3, '2006-08-15',  4.25),
('K1303', 'THDC',   1, '2006-05-20',  4.50),
('K1303', 'CTRR',   1, '2006-05-13',  3.25),
('K1303', 'CTRR',   2, '2006-05-20',  5.00),
('K1304', 'CSDL',   1, '2006-12-20',  7.75),
('K1304', 'CTDLGT', 1, '2006-07-25',  9.75),
('K1304', 'THDC',   1, '2006-05-20',  5.50),
('K1304', 'CTRR',   1, '2006-05-13',  5.00),
('K1305', 'CSDL',   1, '2006-12-20',  9.25),
('K1305', 'CTDLGT', 1, '2006-07-25', 10.00),
('K1305', 'THDC',   1, '2006-05-20',  8.00),
('K1305', 'CTRR',   1, '2006-05-13', 10.00);

COMMIT TRANSACTION;

/* Kiểm tra nhanh số dòng: KHOA 5, GIAOVIEN 15, LOP 3, HOCVIEN 35,
   MONHOC 13, DIEUKIEN 8, GIANGDAY 16, KETQUATHI 66 */
SELECT 'KHOA' AS Bang, COUNT(*) AS SoDong FROM KHOA
UNION ALL SELECT 'GIAOVIEN', COUNT(*) FROM GIAOVIEN
UNION ALL SELECT 'LOP',      COUNT(*) FROM LOP
UNION ALL SELECT 'HOCVIEN',  COUNT(*) FROM HOCVIEN
UNION ALL SELECT 'MONHOC',   COUNT(*) FROM MONHOC
UNION ALL SELECT 'DIEUKIEN', COUNT(*) FROM DIEUKIEN
UNION ALL SELECT 'GIANGDAY', COUNT(*) FROM GIANGDAY
UNION ALL SELECT 'KETQUATHI',COUNT(*) FROM KETQUATHI;
