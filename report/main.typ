// ==============================================================================
// KHÓA LUẬN TỐT NGHIỆP ĐẠI HỌC - BẢNG ĐIỀU PHỐI CHÍNH (MAIN ENTRYPOINT)
// ==============================================================================

#import "template.typ": dhqg-thesis

#show: dhqg-thesis.with(
  title-vi: "THIẾT KẾ KIẾN TRÚC VÀ HIỆN THỰC HỆ THỐNG PHÒNG THỦ GIAN LẬN ĐA TẦNG VỚI ĐỘ BẢO ĐẢM TOÁN HỌC CONFORMAL TRONG CỔNG THANH TOÁN THỜI GIAN THỰC",
  title-en: "ARCHITECTING A MULTI-TIER REAL-TIME FRAUD DEFENSE SYSTEM WITH CONFORMAL STATISTICAL GUARANTEES FOR E-COMMERCE PAYMENT PLATFORMS",
  authors: (
    (name: "Vũ Tuấn Huy", id: "221A290054"),
    (name: "Hoàng Văn Tuấn", id: "211A010231"),
    (name: "Nguyễn Hoàng Trung", id: "221A290036"),
    (name: "Trần Gia Khang", id: ""),
  ),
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

// CHƯƠNG 4: HIỆN THỰC VÀ ĐÁNH GIÁ
#include "chapters/04_implementation_and_evaluation.typ"
#pagebreak()

// CHƯƠNG 5: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN
#include "chapters/05_conclusion.typ"
#pagebreak()

// TÀI LIỆU THAM KHẢO
#bibliography("references.bib", title: "TÀI LIỆU THAM KHẢO", style: "ieee")
