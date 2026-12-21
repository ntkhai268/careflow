# RAG với Hugging Face

Tùy chọn này gửi câu hỏi và các đoạn phác đồ tìm được tới hai Hugging Face Inference Endpoint dùng Text Embeddings Inference (TEI). DB `demo_ai` và AI service vẫn chạy tại máy CareFlow; Gemini/DeepSeek vẫn là cấu hình riêng để tạo câu trả lời. Không bắt buộc tải PDF lên Hugging Face. Cấu hình này chưa được kiểm thử với endpoint thật hoặc trên Mac.

## Chuẩn bị

1. Sao lưu DB và bộ PDF/Markdown riêng. DB hiện có vector 1.024 chiều được tạo từ `BAAI/bge-m3`; không đổi model hoặc revision tùy tiện. Kiểm tra vector endpoint mới tương thích với vector hiện tại và kiểm thử tìm kiếm trước khi dùng. Cùng số chiều chưa đủ chứng minh tương thích.
2. Trên Hugging Face tạo hai **private Inference Endpoint** dùng TEI: embedding `BAAI/bge-m3` và reranker `BAAI/bge-reranker-v2-m3`. Ghi URL HTTPS đầy đủ kết thúc tương ứng `/embed` và `/rerank`. Cần xác nhận cả hai model khởi chạy được trên cấu hình endpoint đã chọn. Tham khảo [TEI Quick Tour](https://huggingface.co/docs/text-embeddings-inference/quick_tour) và [giá Inference Endpoints](https://huggingface.co/docs/inference-endpoints/pricing). Các endpoint có thể tính phí trong khi khởi tạo và chạy; kiểm tra giá và tạm dừng khi không dùng.
3. Tạo token Hugging Face có quyền gọi hai endpoint, lưu riêng ngoài Git. Không đưa token vào tài liệu hay ảnh màn hình. Thiết lập Gemini hoặc DeepSeek theo cấu hình AI hiện có. Đánh giá dữ liệu gửi ra nhà cung cấp trước khi sử dụng thông tin bệnh nhân thật.
4. Chuẩn bị các tệp môi trường, khóa và snapshot như [hướng dẫn Docker demo](27-docker-demo-windows-android.md). Không tạo lại khóa nội dung AI nếu cần đọc dữ liệu đã mã hóa bằng khóa cũ.

## Cấu hình service

Truyền các biến môi trường sau cho AI service; `HF_RAG_EMBED_URL` và `HF_RAG_RERANK_URL` là URL đầy đủ của endpoint, không phải trang model. Token phải là token riêng, không dùng giá trị ví dụ.

```text
RAG_ENABLED=true
CLINICAL_AI_ENABLED=true
RAG_INFERENCE_PROVIDER=huggingface
HF_RAG_EMBED_URL=https://<embedding-endpoint>/embed
HF_RAG_RERANK_URL=https://<reranker-endpoint>/rerank
HF_TOKEN=<token-rieng>
```

Giữ `AI_CONTENT_KEY`, DB AI và API key Gemini/DeepSeek phù hợp với môi trường hiện tại. [docker-compose.demo-huggingface.yml](../docker-compose.demo-huggingface.yml) cung cấp cấu hình tùy chọn cho demo Docker; dùng thay `docker-compose.demo-rag.yml`, không ghép cả hai overlay. Các giá trị nhạy cảm cấp qua môi trường riêng, không ghi vào tệp được Git theo dõi. Cần build lại image AI service từ mã mới trước khi chạy và kết hợp cùng các file Compose, env, profile hiện hành của môi trường; không dùng `down -v` hoặc reset DB.

Ví dụ trên macOS, sau khi đã chuẩn bị stack Docker và các biến bí mật trong môi trường shell, chạy từ gốc repo để chỉ build và cập nhật AI service (không khởi động lại các service khác):

```sh
export CAREFLOW_DEMO_AI_CONTENT_KEY="$(cat local-dev/secrets/ai-content.key)"
# Cấp HF_TOKEN, HF_RAG_EMBED_URL, HF_RAG_RERANK_URL và API key nhà cung cấp LLM qua môi trường riêng.
docker compose -p careflow-demo --project-directory local-dev \
  -f docker/demo/compose.yml -f docker-compose.demo.yml \
  -f docker-compose.demo-huggingface.yml \
  --env-file local-dev/docker/local.env \
  --env-file local-dev/docker/owner-mtls.env \
  --env-file local-dev/docker/demo.env \
  up -d --no-deps --build careflow-ai-service
```

Lệnh trên chưa nghiệm thu trên Mac; cần giữ bổ sung các file Compose cấu hình riêng nếu AI service đang dùng chúng. Không chạy nếu chưa có bản sao lưu phù hợp. Muốn dùng lại GPU worker, khởi động AI service với cấu hình cũ và `docker-compose.demo-rag.yml`, đồng thời giữ các env/key tương ứng.

Khi `RAG_INFERENCE_PROVIDER` không đặt, service tiếp tục dùng worker cục bộ. Nếu endpoint lỗi hoặc trả sai định dạng, dense search hoặc reranker sẽ bỏ qua và hệ thống dùng nhánh dự phòng; cần kiểm tra log và kết quả thực tế, không coi việc có câu trả lời là chứng nhận endpoint hoạt động.

## Kiểm thử

Sau khi cấp endpoint và cấu hình thật, kiểm tra phản hồi `/embed` có vector 1.024 chiều, `/rerank` có đủ điểm cho các đoạn; so sánh vector và kết quả truy xuất với worker cũ trên cùng bộ câu hỏi. Sau đó thử một câu hỏi phác đồ trên web, đối chiếu trích dẫn và thử khi endpoint không khả dụng. Chưa có kết quả nghiệm thu cloud, Mac hoặc lâm sàng cho tùy chọn này.
