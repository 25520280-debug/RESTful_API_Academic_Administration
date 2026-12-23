from pydantic import BaseModel, Field


class StatisticsOverview(BaseModel):
	""" Thong tin tong quan so luong cac doi tuong chinh. """

	students	:	int	=	Field(description="Tong so hoc vien")
	classes		:	int	=	Field(description="Tong so lop hoc")
	teachers	:	int	=	Field(description="Tong so giao vien")
	subjects	:	int	=	Field(description="Tong so mon hoc")


class StudentsByClassItem(BaseModel):
	""" Thong tin hoc vien thong ke theo tung lop. """

	MALOP	:	str	=	Field(
		description="Ma lop hoc"
	)
	TENLOP	:	str	=	Field(
		description="Ten lop hoc"
	)
	SISO	:	int	=	Field(
		description="So luong hoc vien thuc te trong lop"
	)


class ExamResultStatistics(BaseModel):
	""" Tong hop ket qua thi va diem trung binh chung. """

	total_results	:	int	=	Field(
		description="Tong so ket qua thi"
	)
	passed	:	int	=	Field(
		description="So ket qua dat"
	)
	failed	:	int	=	Field(
		description="So ket qua khong dat"
	)
	average_score	:	float | None	=	Field(
		default=None,
		description="Diem trung binh tong hop"
	)


class AverageScoreItem(BaseModel):
	""" Diem trung binh va tong ket qua cua mot mon hoc. """

	MAMH	:	str	=	Field(
		description="Ma mon hoc"
	)
	TENMH	:	str	=	Field(
		description="Ten mon hoc"
	)
	average_score	:	float | None	=	Field(
		default=None,
		description="Diem trung binh cua mon hoc"
	)
	total_results	:	int	=	Field(
		description="Tong so ket qua thi cua mon hoc"
	)

