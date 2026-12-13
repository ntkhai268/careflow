import os
import time
import glob
import subprocess
from playwright.sync_api import sync_playwright

HTML_PATH = os.path.abspath("docs/html/11-rag-evaluation-dashboard.html")
TEMP_VIDEO_DIR = "/tmp/ragas_raw_video"
OUTPUT_DIR = os.path.abspath("docs/ai-service/videos")
FINAL_MP4 = os.path.join(OUTPUT_DIR, "careflow-ragas-evaluation-demo.mp4")
THUMBNAIL_PNG = os.path.join(OUTPUT_DIR, "careflow-ragas-evaluation-thumbnail.png")

os.makedirs(TEMP_VIDEO_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Dọn dẹp video cũ trong temp
for f in glob.glob(os.path.join(TEMP_VIDEO_DIR, "*.webm")):
    try: os.remove(f)
    except: pass

print(f"Loading Dashboard from: file://{HTML_PATH}")

INJECTED_JS = """
// 1. Tạo thanh Banner Phụ Đề hiển thị từng bước
const banner = document.createElement('div');
banner.id = 'demo-stepper-banner';
banner.style.position = 'fixed';
banner.style.top = '14px';
banner.style.left = '50%';
banner.style.transform = 'translateX(-50%)';
banner.style.zIndex = '999999';
banner.style.backgroundColor = 'rgba(15, 23, 42, 0.92)';
banner.style.backdropFilter = 'blur(10px)';
banner.style.border = '1px solid rgba(139, 92, 246, 0.4)';
banner.style.borderRadius = '30px';
banner.style.padding = '8px 24px';
banner.style.color = '#FFFFFF';
banner.style.fontFamily = 'Plus Jakarta Sans, sans-serif';
banner.style.fontSize = '14px';
banner.style.fontWeight = '700';
banner.style.display = 'flex';
banner.style.alignItems = 'center';
banner.style.gap = '10px';
banner.style.boxShadow = '0 8px 32px rgba(0, 0, 0, 0.6)';
banner.style.transition = 'all 0.3s ease';
banner.innerHTML = '<span style=\"background:#8B5CF6; color:#fff; border-radius:50%; width:22px; height:22px; display:inline-flex; align-items:center; justify-content:center; font-size:11px;\">●</span> <span id=\"demo-step-text\">Khởi động Quy trình Kiểm định RAGAs</span>';
document.body.appendChild(banner);

window.setDemoStep = function(num, text) {
  const el = document.getElementById('demo-step-text');
  if (el) {
    el.innerHTML = '<strong>BƯỚC ' + num + ':</strong> ' + text;
  }
};

// 2. Tạo Con Trỏ Chuột Ảo
const cursor = document.createElement('div');
cursor.id = 'virtual-cursor';
cursor.style.position = 'fixed';
cursor.style.width = '24px';
cursor.style.height = '24px';
cursor.style.pointerEvents = 'none';
cursor.style.zIndex = '1000000';
cursor.style.transition = 'transform 0.05s linear';
cursor.style.transform = 'translate(-100px, -100px)';
cursor.innerHTML = `
<svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
  <path d="M5.65376 12.3673H5.46026L5.31717 12.4976L0.500002 16.8829L0.500002 1.19841L11.7841 12.3673H5.65376Z" fill="#8B5CF6" stroke="#FFFFFF" stroke-width="1.5"/>
</svg>
`;
document.body.appendChild(cursor);

window.moveVirtualCursor = function(x, y) {
  cursor.style.left = x + 'px';
  cursor.style.top = y + 'px';
  cursor.style.transform = 'translate(0, 0)';
};

window.clickVirtualCursor = function() {
  const ripple = document.createElement('div');
  ripple.style.position = 'fixed';
  ripple.style.left = (parseInt(cursor.style.left) || 0) + 'px';
  ripple.style.top = (parseInt(cursor.style.top) || 0) + 'px';
  ripple.style.width = '20px';
  ripple.style.height = '20px';
  ripple.style.borderRadius = '50%';
  ripple.style.background = 'rgba(167, 139, 250, 0.6)';
  ripple.style.transform = 'translate(-50%, -50%) scale(1)';
  ripple.style.pointerEvents = 'none';
  ripple.style.zIndex = '999998';
  ripple.style.transition = 'all 0.4s ease-out';
  document.body.appendChild(ripple);
  setTimeout(() => {
    ripple.style.transform = 'translate(-50%, -50%) scale(2.5)';
    ripple.style.opacity = '0';
  }, 20);
  setTimeout(() => ripple.remove(), 450);
};
"""

def record_demo():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--window-size=1920,1080"]
        )
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            record_video_dir=TEMP_VIDEO_DIR,
            record_video_size={"width": 1920, "height": 1080}
        )
        page = context.new_page()
        
        # Mở trang
        page.goto(f"file://{HTML_PATH}")
        page.wait_for_load_state("networkidle")
        page.evaluate(INJECTED_JS)
        page.wait_for_timeout(1000)

        # -------------------------------------------------------------
        # PHẦN 1: TỔNG QUAN 4 CHỈ SỐ RAGAS TRÊN CSDL 1.095 CHUNKS
        # -------------------------------------------------------------
        page.evaluate("setDemoStep(1, 'Tổng Quan 4 Chỉ Số RAGAs Trên 1.095 Chunks BYT')")
        page.evaluate("moveVirtualCursor(400, 180)")
        page.wait_for_timeout(1500)

        # Di chuyển qua 4 Card KPI
        kpi_coords = [(350, 240), (680, 240), (1010, 240), (1340, 240)]
        for x, y in kpi_coords:
            page.evaluate(f"moveVirtualCursor({x}, {y})")
            page.wait_for_timeout(800)
        page.wait_for_timeout(1000)

        # -------------------------------------------------------------
        # PHẦN 2: KHÁM PHÁ TAM GIÁC KIỂM ĐỊNH RAG TRIAD
        # -------------------------------------------------------------
        page.evaluate("setDemoStep(2, 'Phân Tích Mô Hình Tam Giác Kiểm Định RAG Triad')")
        # Cuộn chuột xuống
        page.evaluate("window.scrollTo({ top: 380, behavior: 'smooth' })")
        page.wait_for_timeout(1000)

        # Bấm tab Tam Giác RAG Triad (nếu cần)
        page.evaluate("moveVirtualCursor(520, 420)")
        page.wait_for_timeout(500)
        page.evaluate("clickVirtualCursor()")
        page.click("button:has-text('Tam Giác RAG Triad')")
        page.wait_for_timeout(1500)

        # Rê chuột qua các đỉnh và cạnh của tam giác
        page.evaluate("moveVirtualCursor(650, 600)")
        page.wait_for_timeout(1000)
        page.evaluate("moveVirtualCursor(960, 520)")
        page.wait_for_timeout(1000)
        page.evaluate("moveVirtualCursor(1270, 600)")
        page.wait_for_timeout(1200)

        # -------------------------------------------------------------
        # PHẦN 3: BỘ DỮ LIỆU CHUẨN (GOLDEN DATASET) & BÓC TÁCH CLAIMS
        # -------------------------------------------------------------
        page.evaluate("setDemoStep(3, 'Tập Dữ Liệu Chuẩn (Golden Dataset) — Bóc Tách Mệnh Đề')")
        page.evaluate("window.scrollTo({ top: 620, behavior: 'smooth' })")
        page.wait_for_timeout(800)

        # Bấm tab Ma Trận Ca Bệnh
        page.evaluate("moveVirtualCursor(720, 420)")
        page.wait_for_timeout(400)
        page.evaluate("clickVirtualCursor()")
        page.click("button:has-text('Ma Trận Ca Bệnh')")
        page.wait_for_timeout(1500)

        # Rê chuột chọn ca lâm sàng TC-CAP-01 (Viêm phổi)
        page.evaluate("window.scrollTo({ top: 780, behavior: 'smooth' })")
        page.wait_for_timeout(1000)
        page.evaluate("moveVirtualCursor(450, 750)")
        page.wait_for_timeout(600)
        page.evaluate("clickVirtualCursor()")
        page.wait_for_timeout(1500)

        # Xem bóc tách claims
        page.evaluate("window.scrollTo({ top: 980, behavior: 'smooth' })")
        page.wait_for_timeout(1500)
        page.evaluate("moveVirtualCursor(700, 850)")
        page.wait_for_timeout(1200)

        # -------------------------------------------------------------
        # PHẦN 4: THỰC THI SANDBOX KIỂM ĐỊNH TRỰC TIẾP (LIVE API)
        # -------------------------------------------------------------
        page.evaluate("setDemoStep(4, 'Thực Thi Sandbox Kiểm Định RAGAs Trực Tiếp (Live API 8095)')")
        page.evaluate("window.scrollTo({ top: 400, behavior: 'smooth' })")
        page.wait_for_timeout(600)

        # Bấm tab Sandbox Chạy Thử Nghiệm
        page.evaluate("moveVirtualCursor(940, 420)")
        page.wait_for_timeout(400)
        page.evaluate("clickVirtualCursor()")
        page.click("button:has-text('Sandbox Chạy Thử Nghiệm')")
        page.wait_for_timeout(1200)

        page.evaluate("window.scrollTo({ top: 650, behavior: 'smooth' })")
        page.wait_for_timeout(800)

        # Rê chuột chọn dropdown ca bệnh
        page.evaluate("moveVirtualCursor(650, 680)")
        page.wait_for_timeout(600)
        page.evaluate("clickVirtualCursor()")
        page.select_option("#runner-select", "0") # Ca 0: Viêm phổi cộng đồng
        page.wait_for_timeout(1000)

        # Rê chuột đến nút Bắt Đầu Chạy Đánh Giá RAGAs
        page.evaluate("moveVirtualCursor(960, 840)")
        page.wait_for_timeout(600)
        page.evaluate("clickVirtualCursor()")
        
        # Bấm nút thực thi kiểm định
        print("Clicking 'Bắt Đầu Chạy Đánh Giá RAGAs (Live)'...")
        page.click("#btn-run")
        
        # Chờ tiến trình chạy (3 bước)
        page.wait_for_timeout(2000)
        page.evaluate("window.scrollTo({ top: 880, behavior: 'smooth' })")
        page.wait_for_timeout(3500)

        # Rê chuột xem kết quả điểm số và claims
        page.evaluate("setDemoStep(5, 'Hoàn Tất: Hiển Thị Điểm Số RAGAs & Danh Sách Mệnh Đề Hợp Lệ')")
        page.evaluate("window.scrollTo({ top: 980, behavior: 'smooth' })")
        page.wait_for_timeout(1500)

        # Rê chuột qua các ô điểm số
        page.evaluate("moveVirtualCursor(580, 920)")
        page.wait_for_timeout(1000)
        page.evaluate("moveVirtualCursor(820, 920)")
        page.wait_for_timeout(1000)
        page.evaluate("moveVirtualCursor(1050, 920)")
        page.wait_for_timeout(1000)

        # Cuộn xem danh sách claims bóc tách
        page.evaluate("window.scrollTo({ top: 1250, behavior: 'smooth' })")
        page.wait_for_timeout(2000)

        # Kết thúc
        page.evaluate("setDemoStep(6, 'Kiểm Định RAGAs Thành Công — Khẳng Định An Toàn & Chuẩn Phác Đồ BYT')")
        page.wait_for_timeout(2500)

        # Chụp thumbnail tại khung hình cuối
        page.screenshot(path=THUMBNAIL_PNG)
        print(f"Captured thumbnail to: {THUMBNAIL_PNG}")

        context.close()
        browser.close()

    # Tìm file webm vừa quay
    webm_files = glob.glob(os.path.join(TEMP_VIDEO_DIR, "*.webm"))
    if not webm_files:
        raise RuntimeError("No recorded video found in temp dir!")
    
    raw_webm = webm_files[0]
    print(f"Raw recorded WebM: {raw_webm} ({os.path.getsize(raw_webm)} bytes)")

    # -------------------------------------------------------------
    # PHẦN 5: ENCODE THÀNH MP4 CHUẨN BẰNG FFMPEG
    # -------------------------------------------------------------
    print(f"Encoding MP4 with FFmpeg to: {FINAL_MP4}...")
    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-i", raw_webm,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "22",
        "-pix_fmt", "yuv420p",
        "-r", "30",
        FINAL_MP4
    ]
    subprocess.run(ffmpeg_cmd, check=True)
    
    duration_cmd = f"ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 {FINAL_MP4}"
    duration = subprocess.getoutput(duration_cmd)
    size_mb = os.path.getsize(FINAL_MP4) / (1024 * 1024)
    print(f"\n✅ Video generated successfully!")
    print(f"• Path: {FINAL_MP4}")
    print(f"• Duration: {float(duration):.1f} seconds")
    print(f"• File size: {size_mb:.2f} MB")
    print(f"• Resolution: 1920x1080 (Full HD, 30fps)")

if __name__ == "__main__":
    record_demo()
