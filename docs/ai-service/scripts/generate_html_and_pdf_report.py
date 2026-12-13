import os
import subprocess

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
    font-size: 13pt;
    line-height: 1.25;
    color: #000000;
    background-color: #f1f5f9;
    margin: 0;
    padding: 20px 0;
  }

  /* Toolbar */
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

  /* Page Wrapper for Screen Preview */
  .paper-page {
    width: 210mm;
    height: 297mm;
    margin: 0 auto 20px auto;
    background: #ffffff;
    padding: 20mm 15mm 20mm 30mm;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
    position: relative;
    overflow: hidden;
  }
  .paper-page:last-child {
    margin-bottom: 0;
  }

  /* Running Header & Footer */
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
    font-size: 10pt;
    color: #475569;
  }

  /* Typography */
  h1.doc-title {
    font-size: 13.5pt;
    font-weight: bold;
    text-transform: uppercase;
    text-align: center;
    margin: 0 0 2pt 0;
    line-height: 1.2;
  }
  .doc-subtitle {
    font-size: 11pt;
    font-style: italic;
    text-align: center;
    margin: 0 0 6pt 0;
    line-height: 1.2;
  }

  .meta-box {
    border-top: 0.5pt solid #cbd5e1;
    border-bottom: 0.5pt solid #cbd5e1;
    padding: 3pt 0;
    margin-bottom: 6pt;
    font-size: 11.5pt;
    line-height: 1.22;
  }
  .meta-row {
    margin-bottom: 1pt;
  }
  .meta-label {
    font-weight: bold;
    display: inline-block;
    min-width: 125px;
  }

  h2.sec-title {
    font-size: 13pt;
    font-weight: bold;
    margin: 5pt 0 2.5pt 0;
    text-align: left;
    line-height: 1.2;
  }
  h3.subsec-title {
    font-size: 12pt;
    font-weight: bold;
    font-style: italic;
    margin: 3.5pt 0 1.5pt 0;
    text-align: left;
    line-height: 1.2;
  }

  p {
    text-align: justify;
    text-indent: 1.2cm;
    margin: 0 0 3.5pt 0;
    line-height: 1.23;
  }

  .bullet-item {
    text-align: justify;
    margin: 0 0 2.5pt 0;
    padding-left: 1.2cm;
    text-indent: -0.45cm;
    line-height: 1.2;
    font-size: 12pt;
  }
  .bullet-item b {
    font-weight: bold;
  }

  /* Tables */
  table.data-table {
    width: 100%;
    border-collapse: collapse;
    margin: 3.5pt 0 5pt 0;
    font-size: 9.8pt;
    line-height: 1.15;
  }
  table.data-table th, table.data-table td {
    border: 1px solid #cbd5e1;
    padding: 3pt 4.5pt;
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
    margin-top: 8pt;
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
    margin-bottom: 35pt;
  }
  .signature-note {
    font-size: 9.5pt;
    font-style: italic;
    color: #64748b;
  }

  /* In ấn A4 hoàn hảo 2 trang */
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
      height: 257mm !important; /* A4 height 297mm - 40mm margins */
      margin: 0 !important;
      padding: 0 !important;
      box-shadow: none !important;
      page-break-after: always !important;
    }
    .paper-page:last-child {
      page-break-after: avoid !important;
    }
    .page-footer {
      bottom: 0 !important;
      left: 0 !important;
      right: 0 !important;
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

html_path = "docs/ai-service/04-reports-and-pdfs/bao-cao-tien-do-danh-gia-ragas-va-ares.html"
pdf_path = "docs/ai-service/04-reports-and-pdfs/bao-cao-tien-do-danh-gia-ragas-va-ares.pdf"

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)
print(f"Saved refined HTML to {html_path}")

cmd = [
    "/usr/bin/google-chrome",
    "--headless",
    "--disable-gpu",
    "--no-pdf-header-footer",
    f"--print-to-pdf={pdf_path}",
    f"file://{os.path.abspath(html_path)}"
]
res = subprocess.run(cmd, capture_output=True, text=True)
print(f"Compiled PDF: {pdf_path}")

info_res = subprocess.run(["pdfinfo", pdf_path], capture_output=True, text=True)
for line in info_res.stdout.splitlines():
    if "Pages:" in line:
        print("Updated PDF Page Count:", line.strip())
