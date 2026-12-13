import os
import time
import glob
import subprocess
import shutil
from playwright.sync_api import sync_playwright

HTML_PATH = os.path.abspath("docs/ai-service/04-reports-and-pdfs/chunking-evaluation-and-remediation-report.html")
TEMP_VIDEO_DIR = "/tmp/chunking_raw_video"
OUTPUT_DIR = os.path.abspath("docs/ai-service/videos")
FINAL_MP4 = os.path.join(OUTPUT_DIR, "careflow-chunking-evaluation-and-remediation.mp4")
FINAL_MP5 = os.path.join(OUTPUT_DIR, "careflow-chunking-evaluation-and-remediation.mp5")
THUMBNAIL_PNG = os.path.join(OUTPUT_DIR, "careflow-chunking-evaluation-and-remediation-thumbnail.png")

os.makedirs(TEMP_VIDEO_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Dọn dẹp video cũ trong temp
for f in glob.glob(os.path.join(TEMP_VIDEO_DIR, "*.webm")):
    try: os.remove(f)
    except: pass

print(f"Loading Report from: file://{HTML_PATH}")

INJECTED_JS = """
// 1. Tạo thanh Banner Phụ Đề hiển thị từng bước
const banner = document.createElement('div');
banner.id = 'demo-stepper-banner';
banner.style.position = 'fixed';
banner.style.top = '14px';
banner.style.left = '50%';
banner.style.transform = 'translateX(-50%)';
banner.style.zIndex = '999999';
banner.style.backgroundColor = 'rgba(15, 23, 42, 0.94)';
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
banner.innerHTML = `<span style="color:#A78BFA;">●</span> <span id="banner-text">Đang khởi tạo báo cáo đánh giá chất lượng Chunking...</span>`;
document.body.appendChild(banner);

// 2. Tạo con trỏ chuột ảo (Virtual Cursor)
const cursor = document.createElement('div');
cursor.id = 'virtual-cursor';
cursor.style.position = 'fixed';
cursor.style.width = '20px';
cursor.style.height = '20px';
cursor.style.zIndex = '9999999';
cursor.style.pointerEvents = 'none';
cursor.style.transition = 'top 0.4s cubic-bezier(0.25, 1, 0.5, 1), left 0.4s cubic-bezier(0.25, 1, 0.5, 1), transform 0.15s ease';
cursor.innerHTML = `
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
    <path d="M5.65376 12.3673H5.46026L5.31717 12.4976L0.500002 16.8829L0.500002 1.19841L11.7841 12.3673H5.65376Z" fill="#8B5CF6" stroke="#FFFFFF" stroke-width="1.5"/>
  </svg>
`;
document.body.appendChild(cursor);

window.setBannerText = function(text, badgeColor = '#A78BFA') {
  const b = document.getElementById('demo-stepper-banner');
  if (b) {
    b.innerHTML = `<span style="color:${badgeColor};">●</span> <span id="banner-text">${text}</span>`;
  }
};

window.moveVirtualCursor = function(x, y, click = false) {
  const c = document.getElementById('virtual-cursor');
  if (c) {
    c.style.left = x + 'px';
    c.style.top = y + 'px';
    if (click) {
      c.style.transform = 'scale(0.85)';
      setTimeout(() => { c.style.transform = 'scale(1)'; }, 150);
    }
  }
};
"""

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path="/usr/bin/google-chrome",
        args=["--no-sandbox", "--disable-setuid-sandbox", "--hide-scrollbars"],
        headless=True
    )
    context = browser.new_context(
        viewport={"width": 1920, "height": 1080},
        record_video_dir=TEMP_VIDEO_DIR,
        record_video_size={"width": 1920, "height": 1080}
    )
    page = context.new_page()
    page.goto(f"file://{HTML_PATH}")
    page.evaluate(INJECTED_JS)
    page.wait_for_timeout(1000)

    # ----------------------------------------------------
    # SCENE 1: Executive KPI Metrics (0s - 10s)
    # ----------------------------------------------------
    page.evaluate("setBannerText('Phần 1: Kết quả đo lường thực tế — Context Precision 1.0 vs Recall 0.70', '#10B981')")
    page.evaluate("moveVirtualCursor(250, 240)")
    page.wait_for_timeout(2000)

    # Rà chuột qua thẻ Precision
    page.evaluate("moveVirtualCursor(300, 260)")
    page.wait_for_timeout(1500)

    # Rà chuột qua thẻ Faithfulness
    page.evaluate("moveVirtualCursor(600, 260)")
    page.wait_for_timeout(1500)

    # Rà chuột qua thẻ Recall (Cảnh báo)
    page.evaluate("setBannerText('Phát hiện hụt Context Recall = 0.70 (SLA ≥ 0.90) do ca ngách', '#F59E0B')")
    page.evaluate("moveVirtualCursor(900, 260)")
    page.wait_for_timeout(2000)

    # Thẻ ARES
    page.evaluate("moveVirtualCursor(1200, 260)")
    page.wait_for_timeout(1500)

    # ----------------------------------------------------
    # SCENE 2: Forensic Analysis on TC-05 (10s - 22s)
    # ----------------------------------------------------
    page.evaluate("setBannerText('Phần 2: Giải phẫu ca TC-05 — Vì sao Lead nhận định Chunking có vấn đề?', '#EF4444')")
    page.evaluate("window.scrollTo({top: 380, behavior: 'smooth'})")
    page.wait_for_timeout(1500)

    page.evaluate("moveVirtualCursor(650, 480)")
    page.wait_for_timeout(2500)

    # Rà chuột chỉ vào Ground Truth vs Context bị thiếu
    page.evaluate("setBannerText('Ground Truth yêu cầu đổi sang Quinolone/Macrolide nhưng Context bị thiếu đoạn dị ứng Penicillin!', '#EF4444')")
    page.evaluate("moveVirtualCursor(450, 560)")
    page.wait_for_timeout(3000)

    page.evaluate("moveVirtualCursor(950, 560)")
    page.wait_for_timeout(2500)

    # ----------------------------------------------------
    # SCENE 3: 3-Step Strategy to Increase Metrics (22s - 34s)
    # ----------------------------------------------------
    page.evaluate("setBannerText('Phần 3: Lộ trình 3 bước tăng Context Recall lên ≥ 0.95', '#8B5CF6')")
    page.evaluate("window.scrollTo({top: 750, behavior: 'smooth'})")
    page.wait_for_timeout(1500)

    # Rà chuột qua Bước 1 (Top-K)
    page.evaluate("moveVirtualCursor(320, 850)")
    page.wait_for_timeout(2500)

    # Rà chuột qua Bước 2 (Overlap 120 tokens)
    page.evaluate("moveVirtualCursor(680, 850)")
    page.wait_for_timeout(2500)

    # Rà chuột qua Bước 3 (BM25 Hybrid)
    page.evaluate("moveVirtualCursor(1050, 850)")
    page.wait_for_timeout(2500)

    # ----------------------------------------------------
    # SCENE 4: Operational Playbook for Redoing Chunking (34s - 45s)
    # ----------------------------------------------------
    page.evaluate("setBannerText('Phần 4: Kịch bản 4 bước thực thi Redo Chunking trong PostgreSQL pgvector', '#10B981')")
    page.evaluate("window.scrollTo({top: 1100, behavior: 'smooth'})")
    page.wait_for_timeout(1500)

    page.evaluate("moveVirtualCursor(600, 1150)")
    page.wait_for_timeout(3000)

    page.evaluate("setBannerText('Báo cáo hoàn tất: Sẵn sàng re-ingest và đẩy Context Recall lên ≥ 0.95!', '#10B981')")
    page.evaluate("moveVirtualCursor(960, 1220)")
    page.wait_for_timeout(2500)

    # Chụp ảnh Thumbnail Cover
    page.screenshot(path=THUMBNAIL_PNG, full_page=False)
    print(f"Captured Thumbnail: {THUMBNAIL_PNG}")

    context.close()
    browser.close()

# Tìm file WebM vừa ghi
webm_files = glob.glob(os.path.join(TEMP_VIDEO_DIR, "*.webm"))
if not webm_files:
    raise RuntimeError("Không tìm thấy file WebM thô do Playwright xuất!")

raw_webm = webm_files[0]
print(f"Encoding raw video: {raw_webm} -> {FINAL_MP4}")

# Dùng FFmpeg convert sang MP4 H.264 Full HD chuẩn
ffmpeg_cmd = [
    "ffmpeg", "-y",
    "-i", raw_webm,
    "-c:v", "libx264",
    "-preset", "slow",
    "-crf", "18",
    "-pix_fmt", "yuv420p",
    FINAL_MP4
]
subprocess.run(ffmpeg_cmd, check=True)

# Copy sang file .mp5 theo đúng yêu cầu người dùng
shutil.copyfile(FINAL_MP4, FINAL_MP5)

print(f"Video MP4 created: {FINAL_MP4}")
print(f"Video MP5 created: {FINAL_MP5}")
