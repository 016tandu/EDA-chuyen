// ==============================================================================
// KHÓA LUẬN TỐT NGHIỆP ĐẠI HỌC - BẢNG ĐIỀU PHỐI CHÍNH (MAIN ENTRYPOINT)
// ==============================================================================

#import "template.typ": dhqg-thesis

#show: dhqg-thesis.with(
  title-vi: "KHUNG ĐỊNH CHUẨN BẤT ĐỊNH CONFORMAL TỐI ƯU CHI PHÍ CHO HỆ THỐNG PHÂN LOẠI RỦI RO GIAN LẬN THỜI GIAN THỰC TRONG CỔNG THANH TOÁN THƯƠNG MẠI ĐIỆN TỬ",
  title-en: "AN ADAPTIVE COST-SENSITIVE CONFORMAL CALIBRATION FRAMEWORK FOR REAL-TIME FRAUD TRIAGE IN E-COMMERCE PAYMENT GATEWAYS",
  author: "VŨ TUẤN HUY",
  student-id: "221A290054",
  advisor: "ThS. Đặng Văn Lực",
  faculty: "KHOA HỆ THỐNG THÔNG TIN",
  major: "HỆ THỐNG THÔNG TIN",
  city: "TP. HỒ CHÍ MINH",
  year: "2026",
)

// BẢNG THUẬT NGỮ VÀ CHỮ VIẾT TẮT
#include "glossary.typ"
#pagebreak()

// CHƯƠNG 1: GIỚI THIỆU & TỔNG QUAN
#include "chapters/01_introduction.typ"
#pagebreak()

// CHƯƠNG 2: CƠ SỞ LÝ THUYẾT & KIẾN TRÚC HỆ THỐNG NỀN TẢNG
#include "chapters/02_background_and_architecture.typ"
#pagebreak()

// CHƯƠNG 3: KHUNG PHÂN LOẠI RỦI RO & PHƯƠNG PHÁP LUẬN ĐỀ XUẤT
#include "chapters/03_methodology.typ"
#pagebreak()

// CHƯƠNG 4: THỰC NGHIỆM, ĐÁNH GIÁ & PHÂN TÍCH KẾT QUẢ
#include "chapters/04_experiments_and_evaluation.typ"
#pagebreak()

// CHƯƠNG 5: THẢO LUẬN, ĐÁNH GIÁ ĐỘ TIN CẬY & HƯỚNG MỞ RỘNG
#include "chapters/05_discussion_and_limitations.typ"
#pagebreak()

// CHƯƠNG 6: KẾT LUẬN & HƯỚNG PHÁT TRIỂN
#include "chapters/06_conclusion.typ"
#pagebreak()

// TÀI LIỆU THAM KHẢO
#bibliography("references.bib", title: "TÀI LIỆU THAM KHẢO", style: "ieee")
