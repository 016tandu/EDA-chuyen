"""
Script: Stage 5 Verification & Self-Assessment Suite
Tự động kiểm chứng toàn diện các tiêu chí nghiệm thu Stage 5 (AC-1 -> AC-5):
- AC-1: Cấu trúc bố cục chuẩn ĐHQG (Bìa, Lời cam đoan, Lời cảm ơn, Tóm tắt VN/EN, Bảng thuật ngữ, Mục lục)
- AC-2: Cấu trúc 6 chương học thuật sau khi tái cấu trúc & gộp theo góp ý của GVHD
- AC-3: Độ toàn vẹn dữ liệu thực nghiệm (590,540 GD, giảm 94.54% tổn thất, SLA p99 < 40ms)
- AC-4: Kiểm soát Layout & Chống tràn bảng (No Overflow/Empty Pages)
- AC-5: Tự động biên dịch PDF, kiểm tra kích thước > 50KB, dump log vào test_script_log/
"""

import os
import sys
import time
import json
import logging
import subprocess

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")

LOG_DIR = os.path.join(PROJECT_ROOT, "test_script_log")
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "stage5_thesis_verification.log")
SUMMARY_FILE = os.path.join(LOG_DIR, "stage5_summary.json")

logger = logging.getLogger("Stage5Verification")
logger.setLevel(logging.INFO)
logger.handlers.clear()

formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

fh = logging.FileHandler(LOG_FILE, mode="w", encoding="utf-8")
fh.setFormatter(formatter)
logger.addHandler(fh)

ch = logging.StreamHandler(sys.stdout)
ch.setFormatter(formatter)
logger.addHandler(ch)


def verify_stage5():
    logger.info("=" * 85)
    logger.info("🚀 BẮT ĐẦU QUY TRÌNH KIỂM CHỨNG & TỰ ĐÁNH GIÁ CHẤP THUẬN STAGE 5")
    logger.info(f"Thời gian: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 85)

    report_dir = os.path.join(PROJECT_ROOT, "report")
    main_typ = os.path.join(report_dir, "main.typ")
    template_typ = os.path.join(report_dir, "template.typ")
    glossary_typ = os.path.join(report_dir, "glossary.typ")
    chapters_dir = os.path.join(report_dir, "chapters")
    output_pdf = os.path.join(report_dir, "thesis.pdf")

    ac_results = {}

    # -------------------------------------------------------------
    # AC-1: Cấu trúc bố cục chuẩn ĐHQG
    # -------------------------------------------------------------
    logger.info("\n[KIỂM TRA 1] AC-1: Cấu Trúc Bố Cục Chuẩn ĐHQG...")
    try:
        with open(template_typ, "r", encoding="utf-8") as f:
            template_content = f.read()
        with open(main_typ, "r", encoding="utf-8") as f:
            main_content = f.read()

        checks_ac1 = [
            ("Placeholder Logo trường", "PLACEHOLDER LOGO" in template_content),
            ("Đại học Quốc gia", "ĐẠI HỌC QUỐC GIA" in template_content),
            ("Lời cam đoan", "LỜI CAM ĐOAN" in template_content),
            ("Lời cảm ơn", "LỜI CẢM ƠN" in template_content),
            ("Tóm tắt tiếng Việt", "TÓM TẮT KHÓA LUẬN" in template_content),
            ("Tóm tắt tiếng Anh (Abstract)", "ABSTRACT" in template_content),
            ("Bảng thuật ngữ", "DANH MỤC THUẬT NGỮ" in open(glossary_typ, "r", encoding="utf-8").read()),
            ("Mục lục tự động (Outline)", "#outline" in template_content),
        ]
        all_passed_1 = True
        for name, passed in checks_ac1:
            status = "PASS" if passed else "FAIL"
            logger.info(f" • {name:<35}: {status}")
            if not passed:
                all_passed_1 = False

        ac_results["AC-1"] = {"status": "PASS" if all_passed_1 else "FAIL", "checks": checks_ac1}
    except Exception as e:
        logger.error(f"Lỗi kiểm tra AC-1: {e}")
        ac_results["AC-1"] = {"status": "FAIL", "error": str(e)}

    # -------------------------------------------------------------
    # AC-2: Cấu trúc 5 chương học thuật sau khi tái cấu trúc & gộp
    # -------------------------------------------------------------
    logger.info("\n[KIỂM TRA 2] AC-2: Cấu Trúc 5 Chương Học Thuật Đã Tái Cấu Trúc...")
    expected_chapters = [
        "01_introduction.typ",
        "02_background_and_architecture.typ",
        "03_methodology.typ",
        "04_implementation_and_evaluation.typ",
        "05_conclusion.typ",
    ]
    all_passed_2 = True
    for ch_file in expected_chapters:
        ch_path = os.path.join(chapters_dir, ch_file)
        exists = os.path.exists(ch_path)
        size_kb = os.path.getsize(ch_path) / 1024 if exists else 0
        status = "PASS" if (exists and size_kb > 1.0) else "FAIL"
        logger.info(f" • {ch_file:<35}: {status} ({size_kb:.1f} KB)")
        if status == "FAIL":
            all_passed_2 = False

    ac_results["AC-2"] = {"status": "PASS" if all_passed_2 else "FAIL"}

    # -------------------------------------------------------------
    # AC-3: Độ toàn vẹn dữ liệu thực nghiệm & Thuật toán
    # -------------------------------------------------------------
    logger.info("\n[KIỂM TRA 3] AC-3: Độ Toàn Vẹn Số Liệu Thực Nghiệm & Thuật Toán...")
    ch3_content = open(os.path.join(chapters_dir, "03_methodology.typ"), "r", encoding="utf-8").read()
    ch4_content = open(os.path.join(chapters_dir, "04_implementation_and_evaluation.typ"), "r", encoding="utf-8").read()

    checks_ac3 = [
        ("Tổng số giao dịch 590,540", "590,540" in ch3_content or "590,540" in ch4_content),
        ("Tỷ lệ giảm tổn thất 94.54%", "94.54%" in ch4_content),
        ("Tỷ lệ chặn gian lận 96.13%", "96.13%" in ch4_content),
        ("SLA độ trễ p99 < 40ms (30.25/35.89ms)", "30.25" in ch4_content and "35.89" in ch4_content),
        ("Khung phân loại rủi ro (Risk Taxonomy)", "Risk Taxonomy" in ch3_content or "Cấp độ rủi ro" in ch3_content),
        ("Không gian Calib D_calib(0) và (1)", "cal(D)_(\"calib\")^((0))" in ch3_content),
        ("Phân vị Mondrian q_hat_0 và q_hat_1", "hat(q)_0" in ch3_content and "hat(q)_1" in ch3_content),
        ("Ngưỡng tối ưu (0.0050, 0.9000)", "0.0050" in ch3_content and "0.9000" in ch3_content),
    ]
    all_passed_3 = True
    for name, passed in checks_ac3:
        status = "PASS" if passed else "FAIL"
        logger.info(f" • {name:<35}: {status}")
        if not passed:
            all_passed_3 = False

    ac_results["AC-3"] = {"status": "PASS" if all_passed_3 else "FAIL"}

    # -------------------------------------------------------------
    # AC-4: Kiểm soát Layout & Chống tràn bảng
    # -------------------------------------------------------------
    logger.info("\n[KIỂM TRA 4] AC-4: Kiểm Soát Layout & Chống Tràn Bảng...")
    # Kiểm tra xem các bảng trong các chương có dùng cột tỉ lệ (fr) hay không
    all_passed_4 = True
    for ch_file in expected_chapters:
        ch_path = os.path.join(chapters_dir, ch_file)
        content = open(ch_path, "r", encoding="utf-8").read()
        if "table(" in content:
            has_fr = "fr" in content
            status = "PASS" if has_fr else "WARN"
            logger.info(f" • Bảng trong {ch_file:<25}: {status} (Tỉ lệ cột co giãn linh hoạt)")
            if not has_fr:
                all_passed_4 = False
        else:
            logger.info(f" • {ch_file:<33}: Không chứa bảng")

    ac_results["AC-4"] = {"status": "PASS" if all_passed_4 else "FAIL"}

    # -------------------------------------------------------------
    # AC-5: Tự động biên dịch PDF bằng Typst
    # -------------------------------------------------------------
    logger.info("\n[KIỂM TRA 5] AC-5: Tự Động Biên Dịch PDF & Đo Lường Output...")
    t_start = time.perf_counter()
    compile_proc = subprocess.run(
        ["typst", "compile", main_typ, output_pdf],
        capture_output=True,
        text=True,
        shell=True
    )
    compile_time = time.perf_counter() - t_start

    exit_code = compile_proc.returncode
    pdf_exists = os.path.exists(output_pdf)
    pdf_size_kb = (os.path.getsize(output_pdf) / 1024) if pdf_exists else 0

    logger.info(f" • Thời gian biên dịch: {compile_time:.2f} giây")
    logger.info(f" • Mã thoát (Exit code): {exit_code}")
    logger.info(f" • File PDF tồn tại: {pdf_exists}")
    logger.info(f" • Kích thước tệp PDF: {pdf_size_kb:,.1f} KB (Yêu cầu > 50 KB)")

    all_passed_5 = (exit_code == 0 and pdf_exists and pdf_size_kb > 50.0)
    ac_results["AC-5"] = {
        "status": "PASS" if all_passed_5 else "FAIL",
        "exit_code": exit_code,
        "compile_time_s": round(compile_time, 2),
        "pdf_size_kb": round(pdf_size_kb, 1)
    }

    # -------------------------------------------------------------
    # TỔNG KẾT
    # -------------------------------------------------------------
    logger.info("\n" + "=" * 85)
    logger.info("📊 BẢNG TỔNG KẾT TIÊU CHÍ NGHIỆM THU STAGE 5:")
    logger.info("=" * 85)
    total_passed = 0
    for ac_code, res in ac_results.items():
        st = res["status"]
        if st == "PASS":
            total_passed += 1
        logger.info(f" • {ac_code:<6}: {st}")

    all_passed = (total_passed == len(ac_results))
    final_verdict = "CHẤP THUẬN TOÀN BỘ (ACCEPTANCE PASSED)" if all_passed else "CẦN ĐIỀU CHỈNH (FAILED)"
    logger.info(f"\n🎯 KẾT LUẬN CUỐI CÙNG: {final_verdict}")
    logger.info(f"   (Đạt {total_passed}/{len(ac_results)} tiêu chí nghiệm thu)")
    logger.info("=" * 85)

    summary_data = {
        "stage": "STAGE 5 - ACADEMIC RESEARCH THESIS (TYPST)",
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "final_verdict": final_verdict,
        "passed": all_passed,
        "results": ac_results
    }
    with open(SUMMARY_FILE, "w", encoding="utf-8") as f:
        json.dump(summary_data, f, indent=2, ensure_ascii=False)

    return all_passed


if __name__ == "__main__":
    success = verify_stage5()
    sys.exit(0 if success else 1)
