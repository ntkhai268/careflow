import re
import json
import requests
from typing import List, Optional
from app.config import settings
from app.models.dataset import ClaimItem

class JudgeLLMService:
    def __init__(self, api_key: Optional[str] = None):
        self.gemini_api_key = api_key or settings.GEMINI_API_KEY
        self.openai_api_key = settings.OPENAI_API_KEY
        self.openai_model = settings.OPENAI_MODEL
        self.deepseek_api_key = settings.DEEPSEEK_API_KEY
        self.deepseek_model = settings.DEEPSEEK_MODEL
        self.provider = settings.RAG_JUDGE_PROVIDER
        
        # Tự động xác định provider ưu tiên
        if self.provider == "auto":
            if self.openai_api_key:
                self.effective_provider = "openai"
            elif self.deepseek_api_key:
                self.effective_provider = "deepseek"
            elif self.gemini_api_key:
                self.effective_provider = "gemini"
            else:
                self.effective_provider = "heuristic"
        else:
            self.effective_provider = self.provider

        self.gemini_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        self.gemini_embedding_url = "https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent"
        self.openai_chat_url = "https://api.openai.com/v1/chat/completions"
        self.openai_embedding_url = "https://api.openai.com/v1/embeddings"
        self.deepseek_chat_url = "https://api.deepseek.com/chat/completions"
        self.last_used_provider: str = "NONE"

    def _call_deepseek(self, prompt: str, temperature: float = 0.0) -> Optional[str]:
        if not self.deepseek_api_key:
            return None
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.deepseek_api_key}"
        }
        payload = {
            "model": self.deepseek_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": 2048
        }
        try:
            resp = requests.post(self.deepseek_chat_url, headers=headers, json=payload, timeout=25)
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices", [])
                if choices:
                    self.last_used_provider = f"DEEPSEEK ({self.deepseek_model})"
                    return choices[0].get("message", {}).get("content", "")
        except Exception:
            pass
        return None

    def _call_openai(self, prompt: str, temperature: float = 0.0) -> Optional[str]:
        if not self.openai_api_key:
            return None
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.openai_api_key}"
        }
        payload = {
            "model": self.openai_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": 2048
        }
        try:
            resp = requests.post(self.openai_chat_url, headers=headers, json=payload, timeout=25)
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices", [])
                if choices:
                    self.last_used_provider = f"OPENAI ({self.openai_model})"
                    return choices[0].get("message", {}).get("content", "")
        except Exception:
            pass
        return None

    def _call_gemini(self, prompt: str, temperature: float = 0.0) -> Optional[str]:
        if not self.gemini_api_key:
            return None
        url = f"{self.gemini_url}?key={self.gemini_api_key}"
        headers = {"Content-Type": "application/json"}
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": 2048,
            }
        }
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=25)
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        self.last_used_provider = "GEMINI (gemini-2.5-flash)"
                        return parts[0].get("text", "")
        except Exception:
            pass
        return None

    def _call_llm(self, prompt: str, temperature: float = 0.0) -> Optional[str]:
        """Gọi LLM theo provider đã cấu hình, có cơ chế cascade fallback: OpenAI -> DeepSeek -> Gemini."""
        providers_order = []
        if self.effective_provider == "openai":
            providers_order = ["openai", "deepseek", "gemini"]
        elif self.effective_provider == "deepseek":
            providers_order = ["deepseek", "openai", "gemini"]
        elif self.effective_provider == "gemini":
            providers_order = ["gemini", "deepseek", "openai"]
        else:
            providers_order = ["openai", "deepseek", "gemini"]

        for p in providers_order:
            if p == "openai":
                res = self._call_openai(prompt, temperature=temperature)
                if res:
                    return res
            elif p == "deepseek":
                res = self._call_deepseek(prompt, temperature=temperature)
                if res:
                    return res
            elif p == "gemini":
                res = self._call_gemini(prompt, temperature=temperature)
                if res:
                    return res
        return None

    def _get_openai_embedding(self, text: str) -> Optional[List[float]]:
        if not self.openai_api_key:
            return None
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.openai_api_key}"
        }
        payload = {
            "model": "text-embedding-3-small",
            "input": text[:2000]
        }
        try:
            resp = requests.post(self.openai_embedding_url, headers=headers, json=payload, timeout=15)
            if resp.status_code == 200:
                data = resp.json()
                emb_data = data.get("data", [])
                if emb_data:
                    return emb_data[0].get("embedding")
        except Exception:
            pass
        return None

    def _get_gemini_embedding(self, text: str) -> Optional[List[float]]:
        if not self.gemini_api_key:
            return None
        url = f"{self.gemini_embedding_url}?key={self.gemini_api_key}"
        headers = {"Content-Type": "application/json"}
        payload = {
            "model": "models/text-embedding-004",
            "content": {"parts": [{"text": text[:2000]}]}
        }
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=15)
            if resp.status_code == 200:
                data = resp.json()
                return data.get("embedding", {}).get("values")
        except Exception:
            pass
        return None

    def get_embedding(self, text: str) -> Optional[List[float]]:
        if self.effective_provider == "openai":
            res = self._get_openai_embedding(text)
            if res:
                return res
            return self._get_gemini_embedding(text)
        else:
            res = self._get_gemini_embedding(text)
            if res:
                return res
            return self._get_openai_embedding(text)

    def extract_claims(self, question: str, answer: str) -> List[str]:
        """
        Bóc tách câu trả lời thành từng luận điểm y khoa (claims) độc lập.
        Áp dụng prompt RAGAs:
        'Given a question and answer, create one or more statements from each sentence in the given answer.'
        """
        prompt = (
            f"Bạn là chuyên gia thẩm định chất lượng RAG y tế (LLM Judge).\n"
            f"Nhiệm vụ: Hãy phân tích câu trả lời lâm sàng dưới đây và bóc tách thành danh sách các mệnh đề/luận điểm y khoa (claims) độc lập, có thể kiểm chứng được.\n"
            f"Câu hỏi: {question}\n"
            f"Câu trả lời: {answer}\n\n"
            f"Yêu cầu định dạng đầu ra: Trả về DUY NHẤT một mảng JSON các chuỗi (string array), ví dụ:\n"
            f"[\"Mệnh đề 1\", \"Mệnh đề 2\"]\n"
            f"Không thêm bất kỳ giải thích nào ngoài mảng JSON."
        )
        llm_response = self._call_llm(prompt)
        if llm_response:
            try:
                # Tìm mảng JSON trong phản hồi
                match = re.search(r"\[.*\]", llm_response, re.DOTALL)
                if match:
                    parsed = json.loads(match.group(0))
                    if isinstance(parsed, list) and len(parsed) > 0:
                        return [str(item).strip() for item in parsed if item]
            except Exception:
                pass

        # Heuristic Fallback khi không có API key hoặc JSON parse lỗi
        raw_sentences = [s.strip() for s in re.split(r"[\n.!?]+", answer) if len(s.strip()) > 10]
        # Loại bỏ các dòng tiêu đề rác hoặc câu dẫn nhập không phải claim y khoa
        cleaned = [
            s for s in raw_sentences 
            if not s.startswith("#") 
            and not s.endswith(":") 
            and not re.match(r"^Theo (Quyết định|QĐ|hướng dẫn)", s, re.IGNORECASE)
            and len(s.split()) >= 4
        ]
        return cleaned if cleaned else [answer.strip()]

    def verify_claims(self, context: str, claims: List[str], question: Optional[str] = None) -> List[ClaimItem]:
        """
        Đối chiếu từng claim với context phác đồ xem có căn cứ hỗ trợ (Supported) không.
        Áp dụng prompt RAGAs:
        'Consider the given context and following statements, then determine whether they are supported by the information present in the context or can be logically inferred from it.'
        """
        if not claims:
            return []

        prompt = (
            f"Bạn là chuyên gia thẩm định độc lập lâm sàng (Medical Judge) theo chuẩn RAGAs Faithfulness.\n"
            + (f"Thông tin ca bệnh:\n{question}\n\n" if question else "")
            + f"Dưới đây là Context tài liệu phác đồ chuyên môn:\n"
            f"\"\"\"\n{context[:4000]}\n\"\"\"\n\n"
            f"Nhiệm vụ: Hãy kiểm tra xem từng mệnh đề y khoa (claim) sau đây có được hỗ trợ bởi thông tin ca bệnh kết hợp với phác đồ trong Context hay không (kể cả suy luận lâm sàng hợp lý từ ca bệnh và phác đồ).\n"
            f"Quy tắc đánh giá:\n"
            f"- Đánh dấu `is_supported: true` nếu tính điểm phân tầng (CURB-65, v.v.), hoạt chất, liều dùng, chỉ định hoặc phân tầng nguy cơ phù hợp với thông tin ca bệnh và phác đồ được cung cấp.\n"
            f"- Chỉ đánh dấu `is_supported: false` khi mệnh đề sai lệch về mặt y khoa, khuyến cáo thuốc chống chỉ định hoặc thông tin hoàn toàn không có cơ sở (ảo giác/hallucination).\n\n"
            f"Danh sách mệnh đề:\n"
            + "\n".join([f"{i+1}. {c}" for i, c in enumerate(claims)])
            + f"\n\nTrả về DUY NHẤT một mảng JSON các đối tượng có cấu trúc:\n"
            f"[{{\"statement\": \"...\", \"is_supported\": true/false, \"reasoning\": \"giải thích ngắn\", \"citation\": \"mã hoặc tên mục\"}}]\n"
            f"Không thêm bất kỳ text nào ngoài JSON array."
        )
        llm_response = self._call_llm(prompt)
        if llm_response:
            try:
                match = re.search(r"\[.*\]", llm_response, re.DOTALL)
                if match:
                    parsed = json.loads(match.group(0))
                    results = []
                    for item in parsed:
                        results.append(ClaimItem(
                            statement=item.get("statement", ""),
                            is_supported=bool(item.get("is_supported", False)),
                            citation=item.get("citation"),
                            reasoning=item.get("reasoning")
                        ))
                    if len(results) == len(claims):
                        return results
            except Exception:
                pass

        # Heuristic Rule-based Verification Fallback
        results = []
        ctx_lower = context.lower()
        for claim in claims:
            claim_words = [w for w in re.split(r"\W+", claim.lower()) if len(w) > 2]
            # Kiểm tra tỷ lệ từ khóa cốt lõi xuất hiện trong context
            matched_words = [w for w in claim_words if w in ctx_lower]
            ratio = len(matched_words) / len(claim_words) if claim_words else 0.0
            
            # Ngưỡng tỷ lệ từ khóa lâm sàng xuất hiện trong context
            is_supported = ratio >= 0.35
            results.append(ClaimItem(
                statement=claim,
                is_supported=is_supported,
                citation="heuristic-check",
                reasoning=f"Từ khóa xuất hiện trong phác đồ ({len(matched_words)}/{len(claim_words)})" if is_supported else "Không tìm thấy dữ kiện trong phác đồ"
            ))
        return results

    def generate_potential_questions(self, answer: str, n: int = 3) -> List[str]:
        """
        Sinh n câu hỏi tiềm năng từ câu trả lời để đo Answer Relevance theo chuẩn RAGAs.
        """
        prompt = (
            f"Dựa vào câu trả lời lâm sàng sau đây, hãy đặt ra {n} câu hỏi ngắn gọn mà câu trả lời này trực tiếp giải quyết:\n"
            f"Câu trả lời: {answer}\n\n"
            f"Trả về DUY NHẤT một mảng JSON gồm {n} câu hỏi:\n"
            f"[\"Câu hỏi 1?\", \"Câu hỏi 2?\"]"
        )
        llm_response = self._call_llm(prompt)
        if llm_response:
            try:
                match = re.search(r"\[.*\]", llm_response, re.DOTALL)
                if match:
                    parsed = json.loads(match.group(0))
                    if isinstance(parsed, list) and len(parsed) >= 1:
                        return [str(q).strip() for q in parsed[:n]]
            except Exception:
                pass

        # Heuristic Fallback
        return [
            f"Chẩn đoán và điều trị dựa trên thông tin: {answer[:40]}...?",
            f"Phác đồ khuyến nghị cho trường hợp này là gì?"
        ][:n]
