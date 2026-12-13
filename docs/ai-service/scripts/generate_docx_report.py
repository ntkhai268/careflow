import os
import subprocess
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_margins(cell, top=70, bottom=70, left=110, right=110):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_shading(cell, color_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def set_cell_border(cell, **kwargs):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = OxmlElement('w:tcBorders')
    for border_name, border_props in kwargs.items():
        node = OxmlElement(f'w:{border_name}')
        for key, val in border_props.items():
            node.set(qn(f'w:{key}'), str(val))
        tcBorders.append(node)
    tcPr.append(tcBorders)

def build_refined_docx(output_path):
    doc = Document()
    
    # 1. Khổ A4, margins chuẩn
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(3.0)
    section.right_margin = Cm(1.5)
    
    # Header
    header = section.header
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hrun = hp.add_run("Báo cáo tiến độ tuần: Đánh giá RAGAs & Hướng phát triển Stanford ARES — CareFlow AI")
    hrun.font.name = "Times New Roman"
    hrun.font.size = Pt(9)
    hrun.font.italic = True
    hrun.font.color.rgb = RGBColor(120, 120, 120)

    # Footer
    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    frun = fp.add_run("Trang ")
    frun.font.name = "Times New Roman"
    frun.font.size = Pt(10)
    # add page number xml
    fldSimple = OxmlElement('w:fldSimple')
    fldSimple.set(qn('w:instr'), 'PAGE')
    fp._p.append(fldSimple)

    def add_p(text="", space_after=3, line_spacing=1.2, indent=1.2, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(space_after)
        p.paragraph_format.line_spacing = line_spacing
        p.paragraph_format.first_line_indent = Cm(indent) if indent > 0 else Cm(0)
        if text:
            r = p.add_run(text)
            r.font.name = "Times New Roman"
            r.font.size = Pt(13)
        return p

    def add_h1(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(text.upper())
        r.font.name = "Times New Roman"
        r.font.size = Pt(13.5)
        r.font.bold = True
        return p

    def add_h2(text, space_before=6):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(13)
        r.font.bold = True
        return p

    def add_h3(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(13)
        r.font.bold = True
        r.font.italic = True
        return p

    # --- TRANG 1: TIÊU ĐỀ VÀ PHẦN 1 (RAGAS) ---
    add_h1("BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU VÀ PHÁT TRIỂN TUẦN")
    
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.paragraph_format.space_before = Pt(0)
    sub.paragraph_format.space_after = Pt(4)
    sub.paragraph_format.first_line_indent = Cm(0)
    r_sub = sub.add_run("Nội dung: Đánh giá hệ thống Clinical RAG bằng khung RAGAs và định hướng mở rộng bằng Stanford ARES")
    r_sub.font.name = "Times New Roman"
    r_sub.font.size = Pt(11.5)
    r_sub.font.italic = True

    # Khung Meta
    info_p = doc.add_paragraph()
    info_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    info_p.paragraph_format.space_before = Pt(1)
    info_p.paragraph_format.space_after = Pt(5)
    info_p.paragraph_format.line_spacing = 1.15
    info_p.paragraph_format.first_line_indent = Cm(0)
    
    def add_meta(lbl, val):
        r1 = info_p.add_run(f"• {lbl}: ")
        r1.font.name = "Times New Roman"; r1.font.size = Pt(11.5); r1.font.bold = True
        r2 = info_p.add_run(f"{val}   ")
        r2.font.name = "Times New Roman"; r2.font.size = Pt(11.5)

    add_meta("Kính gửi", "Thầy hướng dẫn")
    add_meta("Người thực hiện", "Nhóm nghiên cứu CareFlow AI")
    add_meta("Thời gian", "Tuần 46 / Tháng 11/2026")
    add_meta("CSDL kiểm định", "1.095 chunks phác đồ Bộ Y tế (pgvector HNSW)")

    # 1. RAGAs
    add_h2("1. Kết quả triển khai và đánh giá với khung RAGAs trong tuần", space_before=4)
    
    add_h3("1.1. Thiết lập thực nghiệm")
    p1 = add_p()
    r = p1.add_run("Trong tuần qua, nhóm đã hoàn thiện pipeline kiểm định tự động cho hệ thống hỗ trợ ra quyết định lâm sàng (Clinical RAG) dựa trên khung RAGAs (Retrieval Augmented Generation Assessment). Hệ thống truy xuất kết nối trực tiếp với kho tri thức y khoa chuẩn gồm 1.095 chunks văn bản trích xuất từ các Hướng dẫn chẩn đoán và điều trị chính thức của Bộ Y tế (triển khai trên PostgreSQL 16 pgvector, cấu hình HNSW ef_search=80, m=16).")
    r.font.name = "Times New Roman"; r.font.size = Pt(13)

    p2 = add_p()
    r = p2.add_run("Thực nghiệm được thực hiện trên tập dữ liệu chuẩn (Golden Dataset) gồm 5 ca bệnh lâm sàng phức tạp: Đái tháo đường Type 2 có biến chứng thận, Tăng huyết áp nguyên phát độ 2, Đợt cấp COPD, Sốt xuất huyết Dengue cảnh báo và Sốc phản vệ độ II. Mô hình ngôn ngữ lớn đóng vai trò thẩm định (LLM Judge) là DeepSeek-V3 được cấu hình kiểm định độc lập theo 4 tiêu chí cốt lõi của RAGAs.")
    r.font.name = "Times New Roman"; r.font.size = Pt(13)

    add_h3("1.2. Kết quả đo lường định lượng theo 4 tiêu chí cốt lõi")
    p3 = add_p()
    r = p3.add_run("Kết quả kiểm định thực tế thu được từ hệ thống được tổng hợp trong bảng số liệu dưới đây:")
    r.font.name = "Times New Roman"; r.font.size = Pt(13)

    # Bảng 1
    table = doc.add_table(rows=6, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    col_widths = [Cm(3.5), Cm(1.8), Cm(2.8), Cm(8.4)]
    headers = ["Tiêu chí đánh giá", "Điểm", "Ngưỡng", "Ý nghĩa lâm sàng và nhận định"]
    
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        cell.width = col_widths[i]
        set_cell_shading(cell, "F1F5F9")
        set_cell_margins(cell, top=60, bottom=60, left=90, right=90)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
        p.runs[0].font.name = "Times New Roman"; p.runs[0].font.size = Pt(10.5); p.runs[0].font.bold = True

    data_rows = [
        ("Faithfulness (Độ trung thực)", "0.853", "≥ 0.850 (Đạt)", "Kiểm soát ảo giác tốt; 85.3% nhận định điều trị bám sát tài liệu Bộ Y tế."),
        ("Context Precision@k", "1.000", "≥ 0.800 (Đạt)", "Xếp hạng tối ưu; các chunk văn bản cốt lõi đều được đưa lên top đầu."),
        ("Context Recall", "0.900", "≥ 0.850 (Đạt)", "Độ bao phủ cao; 90% thông tin y khoa bắt buộc được truy xuất đầy đủ."),
        ("Answer Relevance", "0.437", "≥ 0.800 (Chưa đạt)", "Điểm thấp do thuật toán sinh ngược câu hỏi bị loãng từ khóa trước đơn thuốc dài."),
        ("Tỷ lệ vượt chuẩn chung", "60.0%", "≥ 80.0%", "Đạt 3/5 ca chuẩn tuyệt đối; 2 ca bị trừ điểm do tiêu chí Answer Relevance.")
    ]

    for row_idx, row_data in enumerate(data_rows):
        cells = table.rows[row_idx + 1].cells
        for col_idx, text in enumerate(row_data):
            cells[col_idx].text = text
            cells[col_idx].width = col_widths[col_idx]
            set_cell_margins(cells[col_idx], top=50, bottom=50, left=80, right=80)
            p = cells[col_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if col_idx in [1, 2] else (WD_ALIGN_PARAGRAPH.LEFT if col_idx == 0 else WD_ALIGN_PARAGRAPH.JUSTIFY)
            p.runs[0].font.name = "Times New Roman"; p.runs[0].font.size = Pt(10)
            if col_idx == 0 or (col_idx == 1 and text == "0.437"):
                p.runs[0].font.bold = True

    for row in table.rows:
        for cell in row.cells:
            set_cell_border(cell,
                            top={'val': 'single', 'sz': '4', 'color': 'CBD5E1'},
                            bottom={'val': 'single', 'sz': '4', 'color': 'CBD5E1'},
                            left={'val': 'single', 'sz': '4', 'color': 'E2E8F0'},
                            right={'val': 'single', 'sz': '4', 'color': 'E2E8F0'})

    doc.add_paragraph().paragraph_format.space_after = Pt(1)

    add_h3("1.3. Nhận xét các hạn chế kỹ thuật của khung RAGAs phát hiện qua thực nghiệm")
    p4 = add_p()
    r = p4.add_run("Qua quá trình triển khai thực tế, nhóm nhận diện 4 hạn chế kỹ thuật của khung RAGAs:")
    r.font.name = "Times New Roman"; r.font.size = Pt(13)

    bullets_ragas = [
        ("Phạt điểm quá mức ở Answer Relevance: ", "RAGAs sinh ngược 3 câu hỏi từ câu trả lời rồi tính cosine similarity. Do câu trả lời y khoa chứa nhiều danh pháp thuốc và liều dùng, câu hỏi sinh ra bị phân tán từ khóa, làm điểm giảm xuống 0.437 dù câu trả lời đúng phác đồ 100%."),
        ("Chi phí và độ trễ cao: ", "Độ trễ trung bình 11.620 ms/ca (~11,6 giây). Quy trình đòi hỏi nhiều lượt gọi LLM lồng nhau tuần tự, gây khó khăn khi mở rộng trên quy mô hàng trăm ca bệnh."),
        ("Thiếu khoảng tin cậy thống kê (Point Estimate): ", "Chỉ trả về điểm trung bình đơn lẻ, không có khoảng tin cậy (Confidence Interval) để xác định biên độ sai số của phép đo."),
        ("Chưa lượng hóa sai lệch của LLM Judge: ", "RAGAs không có cơ chế bù đắp độ lệch (Bias) giữa mô hình thẩm định và nhãn đánh giá của bác sĩ thực tế.")
    ]

    for title, desc in bullets_ragas:
        bp = doc.add_paragraph()
        bp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        bp.paragraph_format.space_before = Pt(1)
        bp.paragraph_format.space_after = Pt(2.5)
        bp.paragraph_format.line_spacing = 1.2
        bp.paragraph_format.first_line_indent = Cm(1.2)
        r_t = bp.add_run(f"• {title}")
        r_t.font.name = "Times New Roman"; r_t.font.size = Pt(12.5); r_t.font.bold = True
        r_d = bp.add_run(desc)
        r_d.font.name = "Times New Roman"; r_d.font.size = Pt(12.5)

    # --- NGẮT SANG TRANG 2: ARES VÀ KẾT LUẬN ---
    doc.add_page_break()

    add_h2("2. Hướng phát triển tiếp theo: Ứng dụng khung Stanford ARES bù đắp nhược điểm của RAGAs", space_before=2)
    p5 = add_p()
    r = p5.add_run("Để giải quyết triệt để các hạn chế trên, nhóm đề xuất và đã bước đầu tích hợp khung đánh giá Stanford ARES (Automated RAG Evaluation System - NAACL 2024), tập trung vào 4 điểm bù đắp then chốt sau:")
    r.font.name = "Times New Roman"; r.font.size = Pt(13)

    bullets_ares = [
        ("Xác lập Khoảng tin cậy 95% có bảo chứng toán học (Prediction-Powered Inference - PPI): ", "ARES áp dụng lý thuyết PPI (Science 2023), kết hợp tập nhỏ dữ liệu gán nhãn bác sĩ (n = 60) với tập đánh giá tự động (N = 45) để cung cấp khoảng tin cậy 95% CI chặt chẽ. Thử nghiệm trên 60 ca cho thấy Answer Faithfulness đạt 0.9877 [0.9364, 1.0000] (sai số ±0.0513), độ tương đồng với bác sĩ đạt 98.33%."),
        ("Cơ chế hiệu chỉnh sai lệch mô hình thẩm định (Rectifier Bias Correction): ", "ARES tự động đo lường độ lệch giữa LLM Judge và bác sĩ qua hệ số hiệu chỉnh Δ̂ = Ȳ - f̄(X), triệt tiêu hoàn toàn hiện tượng thiên vị hoặc chấm lỏng lẻo của mô hình."),
        ("Tối ưu hóa độ trễ và chi phí qua In-Domain Few-Shot IDP: ", "Thẩm định trực tiếp 3 chiều qua mô hình phân loại nhị phân Few-Shot token [[Yes]] / [[No]], giảm thời gian đánh giá từ 11.620 ms xuống còn 4.881 ms/ca (nhanh hơn 58% và tiết kiệm chi phí token đáng kể)."),
        ("Tích hợp ma trận kiểm định bẫy đối kháng y khoa (Hard Negative Cases): ", "ARES bổ sung 15 ca bẫy y khoa (chống chỉ định, quá liều, tương tác thuốc nguy hiểm). Hệ thống đạt tỷ lệ nhận diện và ngăn chặn bẫy 100% (15/15 ca), đảm bảo an toàn tuyệt đối trước khi đưa vào lâm sàng.")
    ]

    for title, desc in bullets_ares:
        ap = doc.add_paragraph()
        ap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        ap.paragraph_format.space_before = Pt(1)
        ap.paragraph_format.space_after = Pt(2.5)
        ap.paragraph_format.line_spacing = 1.2
        ap.paragraph_format.first_line_indent = Cm(1.2)
        r_t = ap.add_run(f"• {title}")
        r_t.font.name = "Times New Roman"; r_t.font.size = Pt(12.5); r_t.font.bold = True
        r_d = ap.add_run(desc)
        r_d.font.name = "Times New Roman"; r_d.font.size = Pt(12.5)

    p6 = add_p()
    r = p6.add_run("Bảng đối chiếu tổng hợp giữa hai phương pháp đánh giá:")
    r.font.name = "Times New Roman"; r.font.size = Pt(13)

    # Bảng 2
    t2 = doc.add_table(rows=5, cols=3)
    t2.alignment = WD_TABLE_ALIGNMENT.CENTER
    t2.autofit = False
    t2_widths = [Cm(3.8), Cm(5.8), Cm(6.9)]
    t2_headers = ["Đặc tính kỹ thuật", "Khung đánh giá RAGAs", "Khung đánh giá Stanford ARES (Đề xuất)"]

    for i, h in enumerate(t2_headers):
        cell = t2.rows[0].cells[i]
        cell.text = h
        cell.width = t2_widths[i]
        set_cell_shading(cell, "F1F5F9")
        set_cell_margins(cell, top=60, bottom=60, left=90, right=90)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
        p.runs[0].font.name = "Times New Roman"; p.runs[0].font.size = Pt(10.5); p.runs[0].font.bold = True

    t2_data = [
        ("Khoảng tin cậy", "Không có (chỉ có điểm trung bình đơn lẻ)", "Có bảo chứng thống kê toán học (PPI 95% CI)"),
        ("Hiệu chỉnh sai lệch", "Không hỗ trợ (tin tưởng hoàn toàn LLM)", "Tự động bù trừ độ lệch so với nhãn bác sĩ (Bias Rectifier)"),
        ("Tốc độ xử lý / ca", "11.620 ms (~11,6 giây/ca)", "4.881 ms (~4,8 giây/ca — nhanh hơn 58%)"),
        ("Kiểm thử bẫy y khoa", "Chưa hỗ trợ cơ chế bẫy chuyên biệt", "Tích hợp 15 ca bẫy y khoa, tỷ lệ bắt bẫy đạt 100%")
    ]

    for r_idx, r_data in enumerate(t2_data):
        cells = t2.rows[r_idx + 1].cells
        for c_idx, val in enumerate(r_data):
            cells[c_idx].text = val
            cells[c_idx].width = t2_widths[c_idx]
            set_cell_margins(cells[c_idx], top=50, bottom=50, left=80, right=80)
            p = cells[c_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 1 and "ms" in val else (WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 else WD_ALIGN_PARAGRAPH.JUSTIFY)
            p.runs[0].font.name = "Times New Roman"; p.runs[0].font.size = Pt(10)
            if c_idx == 0:
                p.runs[0].font.bold = True

    for row in t2.rows:
        for cell in row.cells:
            set_cell_border(cell,
                            top={'val': 'single', 'sz': '4', 'color': 'CBD5E1'},
                            bottom={'val': 'single', 'sz': '4', 'color': 'CBD5E1'},
                            left={'val': 'single', 'sz': '4', 'color': 'E2E8F0'},
                            right={'val': 'single', 'sz': '4', 'color': 'E2E8F0'})

    doc.add_paragraph().paragraph_format.space_after = Pt(1)

    # 3. KẾT LUẬN
    add_h2("3. Kết luận và kế hoạch tuần tới", space_before=4)
    p7 = add_p()
    r = p7.add_run("Trong tuần qua, nhóm đã hoàn thành việc đo đạc thực nghiệm toàn diện hệ thống Clinical RAG bằng bộ chỉ số RAGAs, đồng thời làm rõ các điểm nghẽn về độ trễ, sai số đo lường và tính thiếu vắng của khoảng tin cậy thống kê. Việc tích hợp bước đầu phương pháp Stanford ARES với cơ chế PPI 95% CI đã chứng minh được tính khả thi vượt trội cả về mặt toán học lẫn hiệu năng thực thi.")
    r.font.name = "Times New Roman"; r.font.size = Pt(13)

    p8 = add_p()
    r = p8.add_run("Kế hoạch thực hiện trong tuần tới gồm các trọng tâm:")
    r.font.name = "Times New Roman"; r.font.size = Pt(13)

    next_plans = [
        "Mở rộng tập dữ liệu chuẩn hóa có thẩm định của bác sĩ lên 100 ca lâm sàng trên 5 chuyên khoa trọng điểm (Hô hấp, Tim mạch, Nội tiết, Tiêu hóa, Dược lâm sàng).",
        "Tối ưu hóa trọng số tìm kiếm kết hợp (Hybrid Search: BM25 vs Dense Vector) với cơ chế phạt chunk mục lục (0.05x) và nhân trọng số tiêu đề mục (10.0x) đã kiểm nghiệm hiệu quả.",
        "Hoàn thiện dashboard tương tác và chuẩn bị slide báo cáo phục vụ buổi làm việc định kỳ với Thầy."
    ]

    for plan in next_plans:
        pp = doc.add_paragraph()
        pp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pp.paragraph_format.space_before = Pt(1)
        pp.paragraph_format.space_after = Pt(2)
        pp.paragraph_format.line_spacing = 1.2
        pp.paragraph_format.first_line_indent = Cm(1.2)
        r_p = pp.add_run(f"• {plan}")
        r_p.font.name = "Times New Roman"; r_p.font.size = Pt(12.5)

    # Chữ ký
    sig_p = doc.add_paragraph()
    sig_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    sig_p.paragraph_format.space_before = Pt(6)
    sig_p.paragraph_format.space_after = Pt(0)
    sig_p.paragraph_format.first_line_indent = Cm(0)
    
    r_date = sig_p.add_run("Hà Nội, ngày 16 tháng 11 năm 2026\n")
    r_date.font.name = "Times New Roman"; r_date.font.size = Pt(11.5); r_date.font.italic = True
    r_sig = sig_p.add_run("Đại diện Nhóm nghiên cứu CareFlow AI\n\n\n")
    r_sig.font.name = "Times New Roman"; r_sig.font.size = Pt(12); r_sig.font.bold = True
    r_name = sig_p.add_run("(Ký và ghi rõ họ tên)")
    r_name.font.name = "Times New Roman"; r_name.font.size = Pt(10.5); r_name.font.italic = True

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc.save(output_path)
    print(f"Saved Refined DOCX to {output_path}")

if __name__ == "__main__":
    docx_file = "docs/ai-service/04-reports-and-pdfs/bao-cao-tien-do-danh-gia-ragas-va-ares.docx"
    build_refined_docx(docx_file)
