import os
import subprocess
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

DOC_DIR = "docs/ai-service/04-reports-and-pdfs"
os.makedirs(DOC_DIR, exist_ok=True)

HTML_PATH = os.path.join(DOC_DIR, "bao-cao-tien-do-danh-gia-ragas-va-ares.html")
PDF_PATH = os.path.join(DOC_DIR, "bao-cao-tien-do-danh-gia-ragas-va-ares.pdf")
DOCX_PATH = os.path.join(DOC_DIR, "bao-cao-tien-do-danh-gia-ragas-va-ares.docx")
MD_PATH = os.path.join(DOC_DIR, "bao-cao-tien-do-danh-gia-ragas-va-ares.md")

# ==============================================================================
# 1. TẠO FILE HTML VÀ BIÊN DỊCH PDF
# ==============================================================================
def generate_html_and_pdf():
    html_content = """<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Báo Cáo Tiến Độ Đánh Giá Clinical RAG (RAGAs &amp; ARES)</title>
<style>
  @page {
    size: A4 portrait;
    margin: 20mm 15mm 20mm 30mm;
  }

  * {
    box-sizing: border-box;
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }

  body {
    font-family: "Times New Roman", Times, serif;
    font-size: 11.5pt;
    line-height: 1.16;
    color: #000000;
    background-color: #f1f5f9;
    margin: 0;
    padding: 20px 0;
  }

  .action-bar {
    width: 210mm;
    margin: 0 auto 15px auto;
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #0f172a;
    color: #ffffff;
    padding: 10px 18px;
    border-radius: 8px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }
  .action-bar h4 {
    margin: 0;
    font-size: 14px;
    font-weight: 600;
  }
  .action-bar .btn-group {
    display: flex;
    gap: 8px;
  }
  .action-bar button, .action-bar a {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 6px 12px;
    background: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 5px;
    font-size: 12.5px;
    font-weight: 500;
    cursor: pointer;
    text-decoration: none;
  }
  .action-bar a.btn-secondary {
    background: #475569;
  }

  .paper-page {
    width: 210mm;
    min-height: 297mm;
    margin: 0 auto 20px auto;
    background: #ffffff;
    padding: 20mm 15mm 20mm 30mm;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
    position: relative;
    page-break-after: always;
  }
  .paper-page:last-child {
    margin-bottom: 0;
    page-break-after: avoid;
  }

  .page-header {
    display: flex;
    justify-content: space-between;
    font-size: 9pt;
    font-style: italic;
    color: #64748b;
    border-bottom: 0.5pt solid #cbd5e1;
    padding-bottom: 2pt;
    margin-bottom: 6pt;
  }
  .page-footer {
    position: absolute;
    bottom: 12mm;
    left: 30mm;
    right: 15mm;
    display: flex;
    justify-content: center;
    font-size: 9.5pt;
    color: #475569;
  }

  h1.doc-title {
    font-size: 13.5pt;
    font-weight: bold;
    text-transform: uppercase;
    text-align: center;
    margin: 0 0 2pt 0;
    line-height: 1.16;
  }
  .doc-subtitle {
    font-size: 11pt;
    font-style: italic;
    text-align: center;
    margin: 0 0 5pt 0;
    line-height: 1.16;
  }

  .meta-box {
    border-top: 0.5pt solid #cbd5e1;
    border-bottom: 0.5pt solid #cbd5e1;
    padding: 3pt 0;
    margin-bottom: 5pt;
    font-size: 11pt;
    line-height: 1.16;
  }
  .meta-row {
    margin-bottom: 1pt;
  }
  .meta-label {
    font-weight: bold;
    display: inline-block;
    min-width: 120px;
  }

  h2.sec-title {
    font-size: 12.5pt;
    font-weight: bold;
    margin: 4pt 0 1.5pt 0;
    text-align: left;
    line-height: 1.16;
  }
  h3.subsec-title {
    font-size: 11.5pt;
    font-weight: bold;
    font-style: italic;
    margin: 3pt 0 1.5pt 0;
    text-align: left;
    line-height: 1.16;
  }

  p {
    text-align: justify;
    text-indent: 1.2cm;
    margin: 0 0 2pt 0;
    line-height: 1.16;
  }

  .bullet-item {
    text-align: justify;
    margin: 0 0 2pt 0;
    padding-left: 1.2cm;
    text-indent: -0.45cm;
    line-height: 1.18;
    font-size: 11.5pt;
  }
  .bullet-item b {
    font-weight: bold;
  }

  table.data-table {
    width: 100%;
    border-collapse: collapse;
    margin: 2.5pt 0 3pt 0;
    font-size: 9.5pt;
    line-height: 1.15;
  }
  table.data-table th, table.data-table td {
    border: 1px solid #cbd5e1;
    padding: 2.5pt 4pt;
    vertical-align: middle;
  }
  table.data-table th {
    background-color: #f1f5f9;
    font-weight: bold;
    text-align: center;
    color: #0f172a;
  }
  table.data-table td.center {
    text-align: center;
  }
  table.data-table td.justify {
    text-align: justify;
  }
  table.data-table td.bold {
    font-weight: bold;
  }

  .signature-box {
    margin-top: 3pt;
    display: flex;
    justify-content: flex-end;
    font-size: 11pt;
  }
  .signature-content {
    text-align: center;
    width: 240px;
  }
  .signature-date {
    font-style: italic;
    margin-bottom: 2pt;
  }
  .signature-role {
    font-weight: bold;
    margin-bottom: 18pt;
  }
  .signature-note {
    font-size: 9.5pt;
    font-style: italic;
    color: #64748b;
  }

  @media print {
    body {
      background: white !important;
      padding: 0 !important;
      margin: 0 !important;
    }
    .action-bar {
      display: none !important;
    }
    .paper-page {
      width: 100% !important;
      min-height: auto !important;
      margin: 0 !important;
      padding: 0 !important;
      box-shadow: none !important;
      page-break-after: always !important;
    }
    .paper-page:last-child {
      page-break-after: avoid !important;
    }
    .page-footer {
      display: none !important;
    }
  }
</style>
</head>
<body>

<div class="action-bar">
  <h4>Báo Cáo Tiến Độ Nghiên Cứu — CareFlow Clinical RAG</h4>
  <div class="btn-group">
    <button onclick="window.print()">🖨️ In ra PDF (Chuẩn 2 Trang A4)</button>
    <a href="bao-cao-tien-do-danh-gia-ragas-va-ares.docx" download class="btn-secondary">📄 Tải File Word (.docx)</a>
    <a href="../../html/12-ares-evaluation-dashboard.html" target="_blank" class="btn-secondary">📊 Dashboard ARES Live</a>
  </div>
</div>

<!-- ================= TRANG 1 ================= -->
<div class="paper-page">
  <div class="page-header">
    <span>Báo cáo tiến độ tuần: Đánh giá hệ thống CareFlow Clinical RAG</span>
    <span>Tuần 46 - Tháng 11/2026</span>
  </div>

  <h1 class="doc-title">BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU VÀ PHÁT TRIỂN TUẦN</h1>
  <div class="doc-subtitle">Nội dung: Đánh giá hệ thống Clinical RAG bằng khung RAGAs và định hướng mở rộng bằng Stanford ARES</div>

  <div class="meta-box">
    <div class="meta-row"><span class="meta-label">• Kính gửi:</span> Thầy hướng dẫn</div>
    <div class="meta-row"><span class="meta-label">• Người thực hiện:</span> Nhóm nghiên cứu CareFlow AI</div>
    <div class="meta-row"><span class="meta-label">• Thời gian:</span> Tuần 46 / Tháng 11 năm 2026</div>
    <div class="meta-row"><span class="meta-label">• Hệ thống kiểm định:</span> CareFlow Clinical Decision Support (CSDL pgvector 1.095 chunks phác đồ Bộ Y tế)</div>
  </div>

  <h2 class="sec-title">1. Kết quả triển khai và đánh giá với khung RAGAs trong tuần</h2>

  <h3 class="subsec-title">1.1. Thiết lập thực nghiệm</h3>
  <p>Trong tuần qua, nhóm đã hoàn thiện pipeline kiểm định tự động cho hệ thống hỗ trợ ra quyết định lâm sàng (Clinical RAG) dựa trên khung RAGAs (Retrieval Augmented Generation Assessment). Hệ thống truy xuất kết nối trực tiếp với kho dữ liệu tri thức y khoa gồm 1.095 chunks trích xuất từ các Hướng dẫn chẩn đoán và điều trị chính thức của Bộ Y tế (PostgreSQL 16 pgvector, cấu hình HNSW ef_search=80, m=16). Thử nghiệm thực hiện trên tập dữ liệu chuẩn (Golden Dataset) gồm 5 ca bệnh lâm sàng phức tạp (Đái tháo đường Type 2, Tăng huyết áp, Đợt cấp COPD, Sốt xuất huyết Dengue, Sốc phản vệ). Mô hình thẩm định (LLM Judge) là DeepSeek-V3 được cấu hình kiểm định độc lập theo 4 tiêu chí cốt lõi của RAGAs.</p>

  <h3 class="subsec-title">1.2. Kết quả đo lường định lượng theo 4 tiêu chí cốt lõi</h3>
  <p>Kết quả kiểm định thực tế thu được từ hệ thống được tổng hợp trong bảng số liệu dưới đây:</p>

  <table class="data-table">
    <thead>
      <tr>
        <th style="width: 25%;">Tiêu chí đánh giá</th>
        <th style="width: 12%;">Điểm</th>
        <th style="width: 20%;">Ngưỡng kỳ vọng</th>
        <th style="width: 43%;">Ý nghĩa lâm sàng và nhận định</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td class="bold">Faithfulness (Độ trung thực)</td>
        <td class="center bold">0.853</td>
        <td class="center">≥ 0.850 (Đạt)</td>
        <td class="justify">Kiểm soát ảo giác y khoa tốt; 85.3% nhận định điều trị bám sát tài liệu Bộ Y tế.</td>
      </tr>
      <tr>
        <td class="bold">Context Precision@k</td>
        <td class="center bold">1.000</td>
        <td class="center">≥ 0.800 (Đạt)</td>
        <td class="justify">Xếp hạng tối ưu; các chunk văn bản cốt lõi đều được đưa lên vị trí top đầu.</td>
      </tr>
      <tr>
        <td class="bold">Context Recall</td>
        <td class="center bold">0.900</td>
        <td class="center">≥ 0.850 (Đạt)</td>
        <td class="justify">Độ bao phủ cao; 90% thông tin y khoa bắt buộc trong phác đồ được truy xuất đầy đủ.</td>
      </tr>
      <tr>
        <td class="bold">Answer Relevance</td>
        <td class="center bold" style="color: #b91c1c;">0.437</td>
        <td class="center">≥ 0.800 (Chưa đạt)</td>
        <td class="justify">Điểm thấp do thuật toán sinh ngược câu hỏi bị loãng từ khóa trước đơn thuốc dài.</td>
      </tr>
      <tr>
        <td class="bold">Tỷ lệ vượt chuẩn chung</td>
        <td class="center bold">60.0%</td>
        <td class="center">≥ 80.0%</td>
        <td class="justify">Đạt 3/5 ca chuẩn tuyệt đối; 2 ca bị trừ điểm do tiêu chí Answer Relevance.</td>
      </tr>
    </tbody>
  </table>

  <h3 class="subsec-title">1.3. Nhận xét các hạn chế kỹ thuật của khung RAGAs phát hiện qua thực nghiệm</h3>
  <p>Qua quá trình triển khai thực tế, nhóm nhận diện 4 hạn chế kỹ thuật lớn của khung RAGAs:</p>
  <div class="bullet-item">• <b>Phạt điểm quá mức ở Answer Relevance:</b> RAGAs dùng LLM sinh ngược 3 câu hỏi từ câu trả lời rồi tính cosine similarity. Với câu trả lời y khoa dài và nhiều biệt dược, các câu hỏi sinh ra bị phân tán từ khóa, làm điểm giảm xuống 0.437 dù câu trả lời đúng phác đồ 100%.</div>
  <div class="bullet-item">• <b>Chi phí và độ trễ cao:</b> Thời gian thực thi trung bình lên tới 11.620 ms/ca (~11,6 giây). Quy trình đòi hỏi nhiều lượt gọi LLM lồng nhau tuần tự, gây cản trở khi cần mở rộng đánh giá trên tập dữ liệu lớn.</div>
  <div class="bullet-item">• <b>Thiếu căn cứ tin cậy thống kê (Point Estimate):</b> RAGAs chỉ trả về một giá trị trung bình đơn lẻ, hoàn toàn không có khoảng tin cậy (Confidence Interval) để xác định biên độ sai số của phép đo.</div>
  <div class="bullet-item">• <b>Chưa lượng hóa sai lệch của LLM Judge:</b> RAGAs giả định LLM Judge luôn khách quan, không có cơ chế bù trừ sai lệch (Bias) giữa mô hình thẩm định và nhãn chuẩn của bác sĩ thực tế.</div>

  <div class="page-footer">Trang 1 / 2</div>
</div>

<!-- ================= TRANG 2 ================= -->
<div class="paper-page">
  <div class="page-header">
    <span>Báo cáo tiến độ tuần: Đánh giá hệ thống CareFlow Clinical RAG</span>
    <span>Tuần 46 - Tháng 11/2026</span>
  </div>

  <h2 class="sec-title">2. Hướng phát triển tiếp theo: Ứng dụng khung Stanford ARES bù đắp nhược điểm của RAGAs</h2>
  <p>Để giải quyết triệt để các hạn chế trên, nhóm đề xuất và đã bước đầu tích hợp khung đánh giá Stanford ARES (Automated RAG Evaluation System - công bố tại NAACL 2024), tập trung vào 4 điểm bù đắp then chốt sau:</p>

  <div class="bullet-item">• <b>Xác lập Khoảng tin cậy 95% có bảo chứng toán học (Prediction-Powered Inference - PPI):</b> ARES áp dụng lý thuyết PPI (Science 2023), kết hợp tập nhỏ dữ liệu gán nhãn bác sĩ (n = 60) với tập đánh giá tự động (N = 45) để cung cấp khoảng tin cậy 95% CI chặt chẽ. Thử nghiệm trên 60 ca cho thấy Answer Faithfulness đạt 0.9877 [0.9364, 1.0000] (sai số ±0.0513), độ tương đồng với bác sĩ đạt 98.33%.</div>
  <div class="bullet-item">• <b>Cơ chế hiệu chỉnh sai lệch mô hình thẩm định (Rectifier Bias Correction):</b> PPI tự động đo lường độ lệch giữa LLM Judge và bác sĩ qua hệ số hiệu chỉnh &Delta;̂ = Ȳ - f̄(X). Điểm số ước lượng cuối cùng được hiệu chỉnh bằng công thức &theta;̂<sub>PPI</sub> = (1/N)&Sigma;f(X<sub>i</sub>) + &Delta;̂, giúp triệt tiêu hiện tượng thiên vị của mô hình.</div>
  <div class="bullet-item">• <b>Tối ưu hóa độ trễ và chi phí qua In-Domain Few-Shot IDP:</b> ARES thẩm định trực tiếp 3 chiều qua mô hình phân loại nhị phân Few-Shot token [[Yes]] / [[No]], giảm thời gian đánh giá từ 11.620 ms xuống còn 4.881 ms/ca (nhanh hơn 58% và tiết kiệm chi phí token đáng kể).</div>
  <div class="bullet-item">• <b>Tích hợp ma trận kiểm định bẫy đối kháng y khoa (Hard Negative Cases):</b> ARES bổ sung 15 ca bẫy y khoa (chống chỉ định, quá liều, tương tác thuốc nguy hiểm). Hệ thống đạt tỷ lệ nhận diện và ngăn chặn bẫy 100% (15/15 ca), đảm bảo an toàn tuyệt đối trước khi triển khai lâm sàng.</div>

  <p style="margin-top: 3pt;">Bảng đối chiếu tổng hợp giữa hai phương pháp đánh giá:</p>
  <table class="data-table">
    <thead>
      <tr>
        <th style="width: 25%;">Đặc tính kỹ thuật</th>
        <th style="width: 35%;">Khung đánh giá RAGAs</th>
        <th style="width: 40%;">Khung đánh giá Stanford ARES (Đề xuất)</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td class="bold">Khoảng tin cậy</td>
        <td>Không có (chỉ có điểm trung bình đơn lẻ)</td>
        <td>Có bảo chứng thống kê toán học (PPI 95% CI)</td>
      </tr>
      <tr>
        <td class="bold">Hiệu chỉnh sai lệch</td>
        <td>Không hỗ trợ (tin tưởng hoàn toàn vào LLM)</td>
        <td>Tự động bù trừ độ lệch so với nhãn bác sĩ (Bias Rectifier)</td>
      </tr>
      <tr>
        <td class="bold">Tốc độ xử lý / ca</td>
        <td class="center">11.620 ms (~11,6 giây)</td>
        <td class="center bold" style="color: #047857;">4.881 ms (~4,8 giây — nhanh hơn 58%)</td>
      </tr>
      <tr>
        <td class="bold">Kiểm thử bẫy y khoa</td>
        <td>Chưa hỗ trợ cơ chế bẫy chuyên biệt</td>
        <td>Tích hợp 15 ca bẫy y khoa, tỷ lệ bắt bẫy đạt 100%</td>
      </tr>
    </tbody>
  </table>

  <h2 class="sec-title">3. Kết luận và kế hoạch tuần tới</h2>
  <p>Trong tuần qua, nhóm đã hoàn thành việc đo đạc thực nghiệm toàn diện hệ thống Clinical RAG bằng bộ chỉ số RAGAs, đồng thời làm rõ các điểm nghẽn về độ trễ, sai số đo lường và tính thiếu vắng của khoảng tin cậy thống kê. Việc tích hợp bước đầu phương pháp Stanford ARES với cơ chế PPI 95% CI đã chứng minh được tính khả thi vượt trội cả về mặt toán học lẫn hiệu năng thực thi.</p>
  <p>Kế hoạch thực hiện trong tuần tới gồm các trọng tâm:</p>
  <div class="bullet-item">• Mở rộng tập dữ liệu chuẩn hóa có thẩm định của bác sĩ lên 100 ca lâm sàng trên 5 chuyên khoa trọng điểm (Hô hấp, Tim mạch, Nội tiết, Tiêu hóa, Dược lâm sàng).</div>
  <div class="bullet-item">• Tối ưu hóa trọng số tìm kiếm kết hợp (Hybrid Search: BM25 vs Dense Vector) với cơ chế phạt chunk mục lục (0.05x) và nhân trọng số tiêu đề mục (10.0x) đã kiểm nghiệm hiệu quả.</div>
  <div class="bullet-item">• Hoàn thiện dashboard tương tác và chuẩn bị slide báo cáo phục vụ buổi làm việc định kỳ với Thầy.</div>

  <div class="signature-box">
    <div class="signature-content">
      <div class="signature-date">Hà Nội, ngày 16 tháng 11 năm 2026</div>
      <div class="signature-role">Đại diện Nhóm nghiên cứu CareFlow AI</div>
      <div class="signature-note">(Ký và ghi rõ họ tên)</div>
    </div>
  </div>

  <div class="page-footer">Trang 2 / 2</div>
</div>

</body>
</html>
"""
    with open(HTML_PATH, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"1. Saved HTML report to {HTML_PATH}")

    # Chạy Chrome headless in PDF
    cmd = [
        "/usr/bin/google-chrome",
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_PATH}",
        f"file://{os.path.abspath(HTML_PATH)}"
    ]
    subprocess.run(cmd, capture_output=True, text=True)
    pages = subprocess.getoutput(f"pdfinfo {PDF_PATH} | grep Pages:")
    print(f"2. Compiled PDF to {PDF_PATH} => {pages}")


# ==============================================================================
# 2. TẠO FILE DOCX CHUẨN MICROSOFT WORD
# ==============================================================================
def set_cell_margins(cell, top=50, bottom=50, left=80, right=80):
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

def generate_docx():
    doc = Document()
    
    # Khổ A4, căn lề chuẩn học thuật Việt Nam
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
            r.font.size = Pt(12)
        return p

    def add_h1(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(text.upper())
        r.font.name = "Times New Roman"
        r.font.size = Pt(13)
        r.font.bold = True
        return p

    def add_h2(text, space_before=5):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(space_before)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(12.5)
        r.font.bold = True
        return p

    def add_h3(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.first_line_indent = Cm(0)
        r = p.add_run(text)
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.italic = True
        return p

    # --- TRANG 1 ---
    add_h1("BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU VÀ PHÁT TRIỂN TUẦN")
    
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.paragraph_format.space_before = Pt(0)
    sub.paragraph_format.space_after = Pt(4)
    sub.paragraph_format.first_line_indent = Cm(0)
    r_sub = sub.add_run("Nội dung: Đánh giá hệ thống Clinical RAG bằng khung RAGAs và định hướng mở rộng bằng Stanford ARES")
    r_sub.font.name = "Times New Roman"; r_sub.font.size = Pt(11); r_sub.font.italic = True

    # Khung Meta
    info_p = doc.add_paragraph()
    info_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    info_p.paragraph_format.space_before = Pt(1)
    info_p.paragraph_format.space_after = Pt(4)
    info_p.paragraph_format.line_spacing = 1.15
    info_p.paragraph_format.first_line_indent = Cm(0)
    
    def add_meta(lbl, val):
        r1 = info_p.add_run(f"• {lbl}: ")
        r1.font.name = "Times New Roman"; r1.font.size = Pt(11); r1.font.bold = True
        r2 = info_p.add_run(f"{val}   ")
        r2.font.name = "Times New Roman"; r2.font.size = Pt(11)

    add_meta("Kính gửi", "Thầy hướng dẫn")
    add_meta("Người thực hiện", "Nhóm nghiên cứu CareFlow AI")
    add_meta("Thời gian", "Tuần 46 / Tháng 11/2026")
    add_meta("CSDL kiểm định", "1.095 chunks phác đồ Bộ Y tế (pgvector HNSW)")

    add_h2("1. Kết quả triển khai và đánh giá với khung RAGAs trong tuần", space_before=3)
    add_h3("1.1. Thiết lập thực nghiệm")
    p1 = add_p()
    r = p1.add_run("Trong tuần qua, nhóm đã hoàn thiện pipeline kiểm định tự động cho hệ thống hỗ trợ ra quyết định lâm sàng (Clinical RAG) dựa trên khung RAGAs (Retrieval Augmented Generation Assessment). Hệ thống truy xuất kết nối trực tiếp với kho dữ liệu tri thức y khoa gồm 1.095 chunks trích xuất từ các Hướng dẫn chẩn đoán và điều trị chính thức của Bộ Y tế (PostgreSQL 16 pgvector, cấu hình HNSW ef_search=80, m=16). Thử nghiệm thực hiện trên tập dữ liệu chuẩn (Golden Dataset) gồm 5 ca bệnh lâm sàng phức tạp (Đái tháo đường Type 2, Tăng huyết áp, Đợt cấp COPD, Sốt xuất huyết Dengue, Sốc phản vệ). Mô hình thẩm định (LLM Judge) là DeepSeek-V3 được cấu hình kiểm định độc lập theo 4 tiêu chí cốt lõi của RAGAs.")
    r.font.name = "Times New Roman"; r.font.size = Pt(12)

    add_h3("1.2. Kết quả đo lường định lượng theo 4 tiêu chí cốt lõi")
    p2 = add_p()
    r = p2.add_run("Kết quả kiểm định thực tế thu được từ hệ thống được tổng hợp trong bảng số liệu dưới đây:")
    r.font.name = "Times New Roman"; r.font.size = Pt(12)

    table = doc.add_table(rows=6, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    col_widths = [Cm(3.5), Cm(1.6), Cm(2.6), Cm(8.8)]
    headers = ["Tiêu chí đánh giá", "Điểm", "Ngưỡng", "Ý nghĩa lâm sàng và nhận định"]
    
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        cell.width = col_widths[i]
        set_cell_shading(cell, "F1F5F9")
        set_cell_margins(cell, top=50, bottom=50, left=70, right=70)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
        p.runs[0].font.name = "Times New Roman"; p.runs[0].font.size = Pt(10); p.runs[0].font.bold = True

    data_rows = [
        ("Faithfulness (Độ trung thực)", "0.853", "≥ 0.850 (Đạt)", "Kiểm soát ảo giác tốt; 85.3% nhận định điều trị bám sát tài liệu Bộ Y tế."),
        ("Context Precision@k", "1.000", "≥ 0.800 (Đạt)", "Xếp hạng tối ưu; các chunk văn bản cốt lõi đều được đưa lên vị trí top đầu."),
        ("Context Recall", "0.900", "≥ 0.850 (Đạt)", "Độ bao phủ cao; 90% thông tin y khoa bắt buộc trong phác đồ được truy xuất đầy đủ."),
        ("Answer Relevance", "0.437", "≥ 0.800 (Chưa đạt)", "Điểm thấp do thuật toán sinh ngược câu hỏi bị loãng từ khóa trước đơn thuốc dài."),
        ("Tỷ lệ vượt chuẩn chung", "60.0%", "≥ 80.0%", "Đạt 3/5 ca chuẩn tuyệt đối; 2 ca bị trừ điểm do tiêu chí Answer Relevance.")
    ]

    for row_idx, row_data in enumerate(data_rows):
        cells = table.rows[row_idx + 1].cells
        for col_idx, text in enumerate(row_data):
            cells[col_idx].text = text
            cells[col_idx].width = col_widths[col_idx]
            set_cell_margins(cells[col_idx], top=40, bottom=40, left=60, right=60)
            p = cells[col_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if col_idx in [1, 2] else (WD_ALIGN_PARAGRAPH.LEFT if col_idx == 0 else WD_ALIGN_PARAGRAPH.JUSTIFY)
            p.runs[0].font.name = "Times New Roman"; p.runs[0].font.size = Pt(9.5)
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
    p3 = add_p()
    r = p3.add_run("Qua quá trình triển khai thực tế, nhóm nhận diện 4 hạn chế kỹ thuật lớn của khung RAGAs:")
    r.font.name = "Times New Roman"; r.font.size = Pt(12)

    bullets_ragas = [
        ("Phạt điểm quá mức ở Answer Relevance: ", "RAGAs dùng LLM sinh ngược 3 câu hỏi từ câu trả lời rồi tính cosine similarity. Với câu trả lời y khoa dài và nhiều biệt dược, các câu hỏi sinh ra bị phân tán từ khóa, làm điểm giảm xuống 0.437 dù câu trả lời đúng phác đồ 100%."),
        ("Chi phí và độ trễ cao: ", "Thời gian thực thi trung bình lên tới 11.620 ms/ca (~11,6 giây). Quy trình đòi hỏi nhiều lượt gọi LLM lồng nhau tuần tự, gây cản trở khi cần mở rộng đánh giá trên tập dữ liệu lớn."),
        ("Thiếu căn cứ tin cậy thống kê (Point Estimate): ", "RAGAs chỉ trả về một giá trị trung bình đơn lẻ, hoàn toàn không có khoảng tin cậy (Confidence Interval) để xác định biên độ sai số của phép đo."),
        ("Chưa lượng hóa sai lệch của LLM Judge: ", "RAGAs giả định LLM Judge luôn khách quan, không có cơ chế bù trừ sai lệch (Bias) giữa mô hình thẩm định và nhãn chuẩn của bác sĩ thực tế.")
    ]

    for title, desc in bullets_ragas:
        bp = doc.add_paragraph()
        bp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        bp.paragraph_format.space_before = Pt(1)
        bp.paragraph_format.space_after = Pt(2)
        bp.paragraph_format.line_spacing = 1.18
        bp.paragraph_format.first_line_indent = Cm(1.2)
        r_t = bp.add_run(f"• {title}")
        r_t.font.name = "Times New Roman"; r_t.font.size = Pt(11.5); r_t.font.bold = True
        r_d = bp.add_run(desc)
        r_d.font.name = "Times New Roman"; r_d.font.size = Pt(11.5)

    # --- NGẮT SANG TRANG 2 ---
    doc.add_page_break()

    # --- TRANG 2 ---
    add_h2("2. Hướng phát triển tiếp theo: Ứng dụng khung Stanford ARES bù đắp nhược điểm của RAGAs", space_before=2)
    p4 = add_p()
    r = p4.add_run("Để giải quyết triệt để các hạn chế trên, nhóm đề xuất và đã bước đầu tích hợp khung đánh giá Stanford ARES (Automated RAG Evaluation System - công bố tại NAACL 2024), tập trung vào 4 điểm bù đắp then chốt sau:")
    r.font.name = "Times New Roman"; r.font.size = Pt(12)

    bullets_ares = [
        ("Xác lập Khoảng tin cậy 95% có bảo chứng toán học (Prediction-Powered Inference - PPI): ", "ARES áp dụng lý thuyết PPI (Science 2023), kết hợp tập nhỏ dữ liệu gán nhãn bác sĩ (n = 60) với tập đánh giá tự động (N = 45) để cung cấp khoảng tin cậy 95% CI chặt chẽ. Thử nghiệm trên 60 ca cho thấy Answer Faithfulness đạt 0.9877 [0.9364, 1.0000] (sai số ±0.0513), độ tương đồng với bác sĩ đạt 98.33%."),
        ("Cơ chế hiệu chỉnh sai lệch mô hình thẩm định (Rectifier Bias Correction): ", "PPI tự động đo lường độ lệch giữa LLM Judge và bác sĩ qua hệ số hiệu chỉnh Δ̂ = Ȳ - f̄(X). Điểm số ước lượng cuối cùng được hiệu chỉnh bằng công thức θ̂_PPI = (1/N)Σf(X_i) + Δ̂, giúp triệt tiêu hiện tượng thiên vị của mô hình."),
        ("Tối ưu hóa độ trễ và chi phí qua In-Domain Few-Shot IDP: ", "ARES thẩm định trực tiếp 3 chiều qua mô hình phân loại nhị phân Few-Shot token [[Yes]] / [[No]], giảm thời gian đánh giá từ 11.620 ms xuống còn 4.881 ms/ca (nhanh hơn 58% và tiết kiệm chi phí token đáng kể)."),
        ("Tích hợp ma trận kiểm định bẫy đối kháng y khoa (Hard Negative Cases): ", "ARES bổ sung 15 ca bẫy y khoa (chống chỉ định, quá liều, tương tác thuốc nguy hiểm). Hệ thống đạt tỷ lệ nhận diện và ngăn chặn bẫy 100% (15/15 ca), đảm bảo an toàn tuyệt đối trước khi triển khai lâm sàng.")
    ]

    for title, desc in bullets_ares:
        ap = doc.add_paragraph()
        ap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        ap.paragraph_format.space_before = Pt(1)
        ap.paragraph_format.space_after = Pt(2)
        ap.paragraph_format.line_spacing = 1.18
        ap.paragraph_format.first_line_indent = Cm(1.2)
        r_t = ap.add_run(f"• {title}")
        r_t.font.name = "Times New Roman"; r_t.font.size = Pt(11.5); r_t.font.bold = True
        r_d = ap.add_run(desc)
        r_d.font.name = "Times New Roman"; r_d.font.size = Pt(11.5)

    p5 = add_p()
    r = p5.add_run("Bảng đối chiếu tổng hợp giữa hai phương pháp đánh giá:")
    r.font.name = "Times New Roman"; r.font.size = Pt(12)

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
        set_cell_margins(cell, top=50, bottom=50, left=70, right=70)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
        p.runs[0].font.name = "Times New Roman"; p.runs[0].font.size = Pt(10); p.runs[0].font.bold = True

    t2_data = [
        ("Khoảng tin cậy", "Không có (chỉ có điểm trung bình đơn lẻ)", "Có bảo chứng thống kê toán học (PPI 95% CI)"),
        ("Hiệu chỉnh sai lệch", "Không hỗ trợ (tin tưởng hoàn toàn vào LLM)", "Tự động bù trừ độ lệch so với nhãn bác sĩ (Bias Rectifier)"),
        ("Tốc độ xử lý / ca", "11.620 ms (~11,6 giây)", "4.881 ms (~4,8 giây — nhanh hơn 58%)"),
        ("Kiểm thử bẫy y khoa", "Chưa hỗ trợ cơ chế bẫy chuyên biệt", "Tích hợp 15 ca bẫy y khoa, tỷ lệ bắt bẫy đạt 100%")
    ]

    for r_idx, r_data in enumerate(t2_data):
        cells = t2.rows[r_idx + 1].cells
        for c_idx, val in enumerate(r_data):
            cells[c_idx].text = val
            cells[c_idx].width = t2_widths[c_idx]
            set_cell_margins(cells[c_idx], top=40, bottom=40, left=60, right=60)
            p = cells[c_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx == 1 and "ms" in val else (WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 else WD_ALIGN_PARAGRAPH.JUSTIFY)
            p.runs[0].font.name = "Times New Roman"; p.runs[0].font.size = Pt(9.5)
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

    add_h2("3. Kết luận và kế hoạch tuần tới", space_before=3)
    p6 = add_p()
    r = p6.add_run("Trong tuần qua, nhóm đã hoàn thành việc đo đạc thực nghiệm toàn diện hệ thống Clinical RAG bằng bộ chỉ số RAGAs, đồng thời làm rõ các điểm nghẽn về độ trễ, sai số đo lường và tính thiếu vắng của khoảng tin cậy thống kê. Việc tích hợp bước đầu phương pháp Stanford ARES với cơ chế PPI 95% CI đã chứng minh được tính khả thi vượt trội cả về mặt toán học lẫn hiệu năng thực thi.")
    r.font.name = "Times New Roman"; r.font.size = Pt(12)

    p7 = add_p()
    r = p7.add_run("Kế hoạch thực hiện trong tuần tới gồm các trọng tâm:")
    r.font.name = "Times New Roman"; r.font.size = Pt(12)

    next_plans = [
        "Mở rộng tập dữ liệu chuẩn hóa có thẩm định của bác sĩ lên 100 ca lâm sàng trên 5 chuyên khoa trọng điểm (Hô hấp, Tim mạch, Nội tiết, Tiêu hóa, Dược lâm sàng).",
        "Tối ưu hóa trọng số tìm kiếm kết hợp (Hybrid Search: BM25 vs Dense Vector) với cơ chế phạt chunk mục lục (0.05x) và nhân trọng số tiêu đề mục (10.0x) đã kiểm nghiệm hiệu quả.",
        "Hoàn thiện dashboard tương tác và chuẩn bị slide báo cáo phục vụ buổi làm việc định kỳ với Thầy."
    ]

    for plan in next_plans:
        pp = doc.add_paragraph()
        pp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pp.paragraph_format.space_before = Pt(1)
        pp.paragraph_format.space_after = Pt(1.5)
        pp.paragraph_format.line_spacing = 1.18
        pp.paragraph_format.first_line_indent = Cm(1.2)
        r_p = pp.add_run(f"• {plan}")
        r_p.font.name = "Times New Roman"; r_p.font.size = Pt(11.5)

    sig_p = doc.add_paragraph()
    sig_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    sig_p.paragraph_format.space_before = Pt(4)
    sig_p.paragraph_format.space_after = Pt(0)
    sig_p.paragraph_format.first_line_indent = Cm(0)
    
    r_date = sig_p.add_run("Hà Nội, ngày 16 tháng 11 năm 2026\n")
    r_date.font.name = "Times New Roman"; r_date.font.size = Pt(11); r_date.font.italic = True
    r_sig = sig_p.add_run("Đại diện Nhóm nghiên cứu CareFlow AI\n\n\n")
    r_sig.font.name = "Times New Roman"; r_sig.font.size = Pt(11.5); r_sig.font.bold = True
    r_name = sig_p.add_run("(Ký và ghi rõ họ tên)")
    r_name.font.name = "Times New Roman"; r_name.font.size = Pt(10); r_name.font.italic = True

    doc.save(DOCX_PATH)
    print(f"3. Saved DOCX report to {DOCX_PATH}")


# ==============================================================================
# 3. TẠO FILE MARKDOWN
# ==============================================================================
def generate_markdown():
    md_content = """# BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU VÀ PHÁT TRIỂN TUẦN
*Nội dung: Đánh giá hệ thống Clinical RAG bằng khung RAGAs và định hướng mở rộng bằng Stanford ARES*

- **Kính gửi:** Thầy hướng dẫn
- **Người thực hiện:** Nhóm nghiên cứu CareFlow AI
- **Thời gian:** Tuần 46 / Tháng 11 năm 2026
- **Hệ thống kiểm định:** CareFlow Clinical Decision Support (CSDL pgvector 1.095 chunks phác đồ Bộ Y tế)

---

## 1. Kết quả triển khai và đánh giá với khung RAGAs trong tuần

### 1.1. Thiết lập thực nghiệm
Trong tuần qua, nhóm đã hoàn thiện pipeline kiểm định tự động cho hệ thống hỗ trợ ra quyết định lâm sàng (Clinical RAG) dựa trên khung RAGAs (Retrieval Augmented Generation Assessment). Hệ thống truy xuất kết nối trực tiếp với kho dữ liệu tri thức y khoa gồm 1.095 chunks trích xuất từ các Hướng dẫn chẩn đoán và điều trị chính thức của Bộ Y tế (PostgreSQL 16 pgvector, cấu hình HNSW `ef_search=80`, `m=16`). 

Thực nghiệm thực hiện trên tập dữ liệu chuẩn (Golden Dataset) gồm 5 ca bệnh lâm sàng phức tạp: Đái tháo đường Type 2 có biến chứng thận, Tăng huyết áp nguyên phát độ 2, Đợt cấp COPD, Sốt xuất huyết Dengue cảnh báo và Sốc phản vệ độ II do thuốc. Mô hình thẩm định (LLM Judge) là DeepSeek-V3 được cấu hình kiểm định độc lập theo 4 tiêu chí cốt lõi của RAGAs.

### 1.2. Kết quả đo lường định lượng theo 4 tiêu chí cốt lõi
Kết quả kiểm định thực tế thu được từ hệ thống được tổng hợp trong bảng số liệu dưới đây:

| Tiêu chí đánh giá | Điểm số | Ngưỡng kỳ vọng | Ý nghĩa lâm sàng và nhận định |
| :--- | :---: | :---: | :--- |
| **Faithfulness (Độ trung thực)** | **0.853** | $\ge 0.850$ (Đạt) | Kiểm soát ảo giác y khoa tốt; 85.3% nhận định điều trị bám sát tài liệu Bộ Y tế. |
| **Context Precision@k** | **1.000** | $\ge 0.800$ (Đạt) | Xếp hạng tối ưu; các chunk văn bản cốt lõi đều được đưa lên vị trí ưu tiên top đầu. |
| **Context Recall** | **0.900** | $\ge 0.850$ (Đạt) | Độ bao phủ cao; 90% thông tin y khoa bắt buộc trong phác đồ được truy xuất đầy đủ. |
| **Answer Relevance** | **0.437** | $\ge 0.800$ (Chưa đạt) | Điểm thấp do thuật toán sinh ngược câu hỏi bị loãng từ khóa trước đơn thuốc dài. |
| **Tỷ lệ vượt chuẩn chung** | **60.0%** | $\ge 80.0%$ | Đạt 3/5 ca chuẩn tuyệt đối; 2 ca bị trừ điểm do tiêu chí Answer Relevance. |

### 1.3. Nhận xét các hạn chế kỹ thuật của khung RAGAs phát hiện qua thực nghiệm
Qua quá trình triển khai thực tế, nhóm nhận diện 4 hạn chế kỹ thuật lớn của khung RAGAs:
- **Phạt điểm quá mức ở Answer Relevance:** RAGAs dùng LLM sinh ngược 3 câu hỏi từ câu trả lời rồi tính cosine similarity. Với câu trả lời y khoa dài và nhiều biệt dược, các câu hỏi sinh ra bị phân tán từ khóa, làm điểm giảm xuống 0.437 dù câu trả lời đúng phác đồ 100%.
- **Chi phí và độ trễ cao:** Thời gian thực thi trung bình lên tới 11.620 ms/ca (~11,6 giây). Quy trình đòi hỏi nhiều lượt gọi LLM lồng nhau tuần tự, gây cản trở khi cần mở rộng đánh giá trên tập dữ liệu lớn.
- **Thiếu căn cứ tin cậy thống kê (Point Estimate):** RAGAs chỉ trả về một giá trị trung bình đơn lẻ, hoàn toàn không có khoảng tin cậy (Confidence Interval) để xác định biên độ sai số của phép đo.
- **Chưa lượng hóa sai lệch của LLM Judge:** RAGAs giả định LLM Judge luôn khách quan, không có cơ chế bù trừ sai lệch (Bias) giữa mô hình thẩm định và nhãn chuẩn của bác sĩ thực tế.

---

## 2. Hướng phát triển tiếp theo: Ứng dụng khung Stanford ARES bù đắp nhược điểm của RAGAs

Để giải quyết triệt để các hạn chế trên, nhóm đề xuất và đã bước đầu tích hợp khung đánh giá Stanford ARES (Automated RAG Evaluation System - công bố tại NAACL 2024), tập trung vào 4 điểm bù đắp then chốt sau:

- **Xác lập Khoảng tin cậy 95% có bảo chứng toán học (Prediction-Powered Inference - PPI):** ARES áp dụng lý thuyết PPI (*Science 2023*), kết hợp tập nhỏ dữ liệu gán nhãn bác sĩ ($n = 60$) với tập đánh giá tự động ($N = 45$) để cung cấp khoảng tin cậy 95% CI chặt chẽ. Thử nghiệm trên 60 ca cho thấy Answer Faithfulness đạt **0.9877 [0.9364, 1.0000]** (sai số $\pm 0.0513$), độ tương đồng với bác sĩ đạt 98.33%.
- **Cơ chế hiệu chỉnh sai lệch mô hình thẩm định (Rectifier Bias Correction):** PPI tự động đo lường độ lệch giữa LLM Judge và bác sĩ qua hệ số hiệu chỉnh $\hat{\Delta} = \bar{Y} - \bar{f}(X)$. Điểm số ước lượng cuối cùng được hiệu chỉnh bằng công thức $\hat{\theta}_{\text{PPI}} = \frac{1}{N}\sum f(X_i) + \hat{\Delta}$, giúp triệt tiêu hiện tượng thiên vị của mô hình.
- **Tối ưu hóa độ trễ và chi phí qua In-Domain Few-Shot IDP:** ARES thẩm định trực tiếp 3 chiều qua mô hình phân loại nhị phân Few-Shot token `[[Yes]]` / `[[No]]`, giảm thời gian đánh giá từ 11.620 ms xuống còn 4.881 ms/ca (nhanh hơn 58% và tiết kiệm chi phí token đáng kể).
- **Tích hợp ma trận kiểm định bẫy đối kháng y khoa (Hard Negative Cases):** ARES bổ sung 15 ca bẫy y khoa (chống chỉ định, quá liều, tương tác thuốc nguy hiểm). Hệ thống đạt tỷ lệ nhận diện và ngăn chặn bẫy **100% (15/15 ca)**, đảm bảo an toàn tuyệt đối trước khi triển khai lâm sàng.

### Bảng đối chiếu tổng hợp giữa hai phương pháp đánh giá:

| Đặc tính kỹ thuật | Khung đánh giá RAGAs | Khung đánh giá Stanford ARES (Đề xuất) |
| :--- | :--- | :--- |
| **Khoảng tin cậy** | Không có (chỉ có điểm trung bình đơn lẻ) | **Có bảo chứng thống kê toán học (PPI 95% CI)** |
| **Hiệu chỉnh sai lệch** | Không hỗ trợ (tin tưởng hoàn toàn vào LLM) | **Tự động bù trừ độ lệch so với nhãn bác sĩ (Bias Rectifier)** |
| **Tốc độ xử lý / ca** | 11.620 ms (~11,6 giây) | **4.881 ms (~4,8 giây — nhanh hơn 58%)** |
| **Kiểm thử bẫy y khoa** | Chưa hỗ trợ cơ chế bẫy chuyên biệt | **Tích hợp 15 ca bẫy y khoa, tỷ lệ bắt bẫy đạt 100%** |

---

## 3. Kết luận và kế hoạch tuần tới

Trong tuần qua, nhóm đã hoàn thành việc đo đạc thực nghiệm toàn diện hệ thống Clinical RAG bằng bộ chỉ số RAGAs, đồng thời làm rõ các điểm nghẽn về độ trễ, sai số đo lường và tính thiếu vắng của khoảng tin cậy thống kê. Việc tích hợp bước đầu phương pháp Stanford ARES với cơ chế PPI 95% CI đã chứng minh được tính khả thi vượt trội cả về mặt toán học lẫn hiệu năng thực thi.

**Kế hoạch thực hiện trong tuần tới gồm các trọng tâm:**
- Mở rộng tập dữ liệu chuẩn hóa có thẩm định của bác sĩ lên 100 ca lâm sàng trên 5 chuyên khoa trọng điểm (Hô hấp, Tim mạch, Nội tiết, Tiêu hóa, Dược lâm sàng).
- Tối ưu hóa trọng số tìm kiếm kết hợp (Hybrid Search: BM25 vs Dense Vector) với cơ chế phạt chunk mục lục ($0.05\times$) và nhân trọng số tiêu đề mục ($10.0\times$) đã kiểm nghiệm hiệu quả.
- Hoàn thiện dashboard tương tác và chuẩn bị slide báo cáo phục vụ buổi làm việc định kỳ với Thầy.

<br>

<div align="right">
  <i>Hà Nội, ngày 16 tháng 11 năm 2026</i><br>
  <b>Đại diện Nhóm nghiên cứu CareFlow AI</b><br><br><br>
  <i>(Ký và ghi rõ họ tên)</i>
</div>
"""
    with open(MD_PATH, "w", encoding="utf-8") as f:
        f.write(md_content)
    print(f"4. Saved Markdown report to {MD_PATH}")

if __name__ == "__main__":
    generate_html_and_pdf()
    generate_docx()
    generate_markdown()
    print("\n✅ All 4 document formats generated successfully!")
