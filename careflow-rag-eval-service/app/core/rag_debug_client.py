"""Client for live careflow-ai-service POST /api/ai/internal/rag-debug endpoint."""

from __future__ import annotations

import base64
import hashlib
import json
import time
import uuid
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, ConfigDict, Field

from app.config import settings
from app.core.exceptions import EvalConfigurationError, RagServiceUnavailableError


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


class RagAblationFlags(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    use_structured_decomposer: Optional[bool] = Field(default=None, alias="useStructuredDecomposer")
    use_abbreviation_expansion: Optional[bool] = Field(default=None, alias="useAbbreviationExpansion")
    use_deterministic_safety: Optional[bool] = Field(default=None, alias="useDeterministicSafety")
    use_dense_vector: Optional[bool] = Field(default=None, alias="useDenseVector")
    use_sparse_or: Optional[bool] = Field(default=None, alias="useSparseOr")
    use_trigram_sparse: Optional[bool] = Field(default=None, alias="useTrigramSparse")
    use_reranker: Optional[bool] = Field(default=None, alias="useReranker")
    use_parent_expansion: Optional[bool] = Field(default=None, alias="useParentExpansion")
    use_abstention_gate: Optional[bool] = Field(default=None, alias="useAbstentionGate")
    use_inline_citation_verification: Optional[bool] = Field(
        default=None, alias="useInlineCitationVerification"
    )
    hnsw_iterative_scan: Optional[bool] = Field(default=None, alias="hnswIterativeScan")
    hnsw_ef_search: Optional[int] = Field(default=None, alias="hnswEfSearch")
    rerank_candidate_limit: Optional[int] = Field(default=None, alias="rerankCandidateLimit")
    final_top_k: Optional[int] = Field(default=None, alias="finalTopK")
    abstention_threshold: Optional[float] = Field(default=None, alias="abstentionThreshold")


class RagDebugRequestPayload(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    consultation_id: Optional[str] = Field(default=None, alias="consultationId")
    question: str
    message: Optional[str] = None
    specialty: Optional[str] = None
    page_route: Optional[str] = Field(default=None, alias="pageRoute")
    page_title: Optional[str] = Field(default=None, alias="pageTitle")
    page_data: Optional[str] = Field(default=None, alias="pageData")
    prescribed_drugs: List[str] = Field(default_factory=list, alias="prescribedDrugs")
    allergies: List[str] = Field(default_factory=list)
    icd10_codes: List[str] = Field(default_factory=list, alias="icd10Codes")
    generate_answer: bool = Field(default=True, alias="generateAnswer")
    ablation: Optional[RagAblationFlags] = None


class DebugChunkDto(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    chunk_id: str = Field(alias="chunkId")
    parent_chunk_id: Optional[str] = Field(default=None, alias="parentChunkId")
    document_code: Optional[str] = Field(default=None, alias="documentCode")
    document_title: Optional[str] = Field(default=None, alias="documentTitle")
    specialty: Optional[str] = None
    section_title: Optional[str] = Field(default=None, alias="sectionTitle")
    child_content: Optional[str] = Field(default=None, alias="childContent")
    parent_content: Optional[str] = Field(default=None, alias="parentContent")
    rrf_score: float = Field(default=0.0, alias="rrfScore")
    rerank_score: Optional[float] = Field(default=None, alias="rerankScore")
    vector_score: Optional[float] = Field(default=None, alias="vectorScore")
    sparse_score: Optional[float] = Field(default=None, alias="sparseScore")
    trigram_score: Optional[float] = Field(default=None, alias="trigramScore")


class DdiAlertDto(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    stt: int = 0
    drug1: str
    drug2: str
    severity: str = ""
    mechanism: str = ""
    consequence: str = ""
    management: str = ""
    source_code: str = Field(default="", alias="sourceCode")


class AllergyAlertDto(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    group_code: str = Field(alias="groupCode")
    group_name: str = Field(default="", alias="groupName")
    matched_allergy: str = Field(default="", alias="matchedAllergy")
    matched_drug: str = Field(default="", alias="matchedDrug")
    relation_type: str = Field(default="", alias="relationType")
    severity: str = ""
    safe_alternatives: List[str] = Field(default_factory=list, alias="safeAlternatives")
    clinical_guidance: str = Field(default="", alias="clinicalGuidance")
    source_reference: str = Field(default="", alias="sourceReference")


class Icd10MatchDto(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    icd10_code: str = Field(alias="icd10Code")
    disease_name_vi: str = Field(default="", alias="diseaseNameVi")
    disease_name_en: str = Field(default="", alias="diseaseNameEn")
    score: float = 0.0
    match_type: str = Field(default="", alias="matchType")


class DeterministicSafetyDto(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    ddi_alerts: List[DdiAlertDto] = Field(default_factory=list, alias="ddiAlerts")
    allergy_alerts: List[AllergyAlertDto] = Field(default_factory=list, alias="allergyAlerts")
    icd10_matches: List[Icd10MatchDto] = Field(default_factory=list, alias="icd10Matches")
    latency_ms: int = Field(default=0, alias="latencyMs")


class RagLatencyBreakdownDto(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    decompose_and_expand_ms: int = Field(default=0, alias="decomposeAndExpandMs")
    track1_safety_ms: int = Field(default=0, alias="track1SafetyMs")
    embed_ms: int = Field(default=0, alias="embedMs")
    vector_sql_ms: int = Field(default=0, alias="vectorSqlMs")
    sparse_sql_ms: int = Field(default=0, alias="sparseSqlMs")
    trigram_sql_ms: int = Field(default=0, alias="trigramSqlMs")
    rerank_ms: int = Field(default=0, alias="rerankMs")
    track2_total_ms: int = Field(default=0, alias="track2TotalMs")
    llm_ms: int = Field(default=0, alias="llmMs")
    total_ms: int = Field(default=0, alias="totalMs")


class RagDebugResponsePayload(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    interaction_id: Optional[str] = Field(default=None, alias="interactionId")
    mode: str = ""
    abstained: bool = False
    top1_rerank_score: Optional[float] = Field(default=None, alias="top1RerankScore")
    abstention_threshold: Optional[float] = Field(default=None, alias="abstentionThreshold")
    clean_question: Optional[str] = Field(default=None, alias="cleanQuestion")
    retrieval_query: Optional[str] = Field(default=None, alias="retrievalQuery")
    expanded_query: Optional[str] = Field(default=None, alias="expandedQuery")
    applied_abbreviations: Dict[str, str] = Field(default_factory=dict, alias="appliedAbbreviations")
    extracted_drugs: List[str] = Field(default_factory=list, alias="extractedDrugs")
    extracted_allergies: List[str] = Field(default_factory=list, alias="extractedAllergies")
    extracted_icd10_codes: List[str] = Field(default_factory=list, alias="extractedIcd10Codes")
    deterministic_safety: Optional[DeterministicSafetyDto] = Field(default=None, alias="deterministicSafety")
    stage1_candidates: List[DebugChunkDto] = Field(default_factory=list, alias="stage1Candidates")
    retrieved_chunks: List[DebugChunkDto] = Field(default_factory=list, alias="retrievedChunks")
    generated_answer: Optional[str] = Field(default=None, alias="generatedAnswer")
    cited_indices: List[int] = Field(default_factory=list, alias="citedIndices")
    invalid_citation_indices: List[int] = Field(default_factory=list, alias="invalidCitationIndices")
    verified_citations: List[Dict[str, Any]] = Field(default_factory=list, alias="verifiedCitations")
    warnings: List[str] = Field(default_factory=list)
    model: Optional[Dict[str, Any]] = None
    latency_breakdown: Optional[RagLatencyBreakdownDto] = Field(default=None, alias="latencyBreakdown")


class _DpopSessionManager:
    """Optional ES256 DPoP + Identity login helper when static RAG_EVAL_AUTH_TOKEN is not used."""

    def __init__(
        self,
        identity_url: str,
        dpop_origin: str,
        username: str,
        password: str,
        http_client: httpx.Client,
    ):
        try:
            from cryptography.hazmat.primitives.asymmetric import ec
        except ImportError as exc:
            raise EvalConfigurationError(
                "Chế độ tự đăng nhập Identity + DPoP yêu cầu cài đặt gói 'cryptography', "
                "hoặc cấu hình biến môi trường AI_SERVICE_BEARER_TOKEN / RAG_EVAL_AUTH_TOKEN."
            ) from exc

        self._ec = ec
        self._private_key = ec.generate_private_key(ec.SECP256R1())
        pub_numbers = self._private_key.public_key().public_numbers()
        self._jwk = {
            "kty": "EC",
            "crv": "P-256",
            "x": _b64url(pub_numbers.x.to_bytes(32, "big")),
            "y": _b64url(pub_numbers.y.to_bytes(32, "big")),
        }
        self.identity_url = identity_url.rstrip("/")
        self.dpop_origin = dpop_origin.rstrip("/")
        self.username = username
        self.password = password
        self.http_client = http_client
        self._token: Optional[str] = None
        self._expires_at: float = 0.0

    def _sign_dpop(self, method: str, path: str, access_token: Optional[str] = None) -> str:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

        header = {"typ": "dpop+jwt", "alg": "ES256", "jwk": self._jwk}
        claims: Dict[str, Any] = {
            "jti": str(uuid.uuid4()),
            "htm": method.upper(),
            "htu": f"{self.dpop_origin}{path}",
            "iat": int(time.time()),
        }
        if access_token:
            digest = hashlib.sha256(access_token.encode("utf-8")).digest()
            claims["ath"] = _b64url(digest)

        signing_input = (
            f"{_b64url(json.dumps(header, separators=(',', ':')).encode('utf-8'))}."
            f"{_b64url(json.dumps(claims, separators=(',', ':')).encode('utf-8'))}"
        )
        der_sig = self._private_key.sign(
            signing_input.encode("ascii"),
            self._ec.ECDSA(hashes.SHA256()),
        )
        r, s = decode_dss_signature(der_sig)
        raw_sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
        return f"{signing_input}.{_b64url(raw_sig)}"

    def build_auth_headers(self, method: str, path: str) -> Dict[str, str]:
        now = time.time()
        if not self._token or now >= (self._expires_at - 60):
            login_path = "/api/auth/login"
            login_url = f"{self.identity_url}{login_path}"
            dpop_login = self._sign_dpop("POST", login_path)
            try:
                resp = self.http_client.post(
                    login_url,
                    headers={"Content-Type": "application/json", "DPoP": dpop_login},
                    json={"usernameOrEmail": self.username, "password": self.password},
                )
            except Exception as exc:
                raise RagServiceUnavailableError(
                    f"Không thể kết nối Identity Service ({login_url}): {exc}"
                ) from exc
            if resp.status_code != 200:
                raise RagServiceUnavailableError(
                    f"Đăng nhập Identity Service thất bại (HTTP {resp.status_code}): {resp.text[:300]}"
                )
            body = resp.json()
            token = (body.get("data") or {}).get("accessToken")
            if not token:
                raise RagServiceUnavailableError("Identity Service không trả về accessToken.")
            self._token = token
            self._expires_at = now + 840

        dpop_req = self._sign_dpop(method, path, access_token=self._token)
        return {
            "Authorization": f"Bearer {self._token}",
            "DPoP": dpop_req,
        }


class RagDebugClient:
    """
    Synchronous HTTP client invoking careflow-ai-service POST /api/ai/internal/rag-debug.
    Supports eval-scoped Bearer token or Identity Bearer+DPoP authentication.
    """

    RAG_DEBUG_PATH = "/api/ai/internal/rag-debug"

    def __init__(
        self,
        base_url: Optional[str] = None,
        bearer_token: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        identity_url: Optional[str] = None,
        dpop_origin: Optional[str] = None,
        identity_username: Optional[str] = None,
        identity_password: Optional[str] = None,
        http_client: Optional[httpx.Client] = None,
        max_transient_retries: int = 2,
        retry_backoff_seconds: tuple[float, ...] = (1.0, 3.0),
    ):
        self.base_url = (base_url or settings.AI_SERVICE_URL).rstrip("/")
        self.bearer_token = (
            bearer_token if bearer_token is not None else settings.AI_SERVICE_BEARER_TOKEN
        ).strip()
        self.timeout_seconds = timeout_seconds or settings.AI_SERVICE_TIMEOUT_SECONDS
        self.max_transient_retries = max(0, int(max_transient_retries))
        self.retry_backoff_seconds = tuple(retry_backoff_seconds)
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(timeout=float(self.timeout_seconds))
        self._dpop_manager: Optional[_DpopSessionManager] = None

        username = (
            identity_username if identity_username is not None else settings.IDENTITY_USERNAME
        ).strip()
        password = (
            identity_password if identity_password is not None else settings.IDENTITY_PASSWORD
        ).strip()
        if not self.bearer_token and username and password:
            self._dpop_manager = _DpopSessionManager(
                identity_url=identity_url or settings.IDENTITY_SERVICE_URL,
                dpop_origin=dpop_origin or settings.IDENTITY_DPOP_ORIGIN,
                username=username,
                password=password,
                http_client=self._client,
            )

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _auth_headers(self) -> Dict[str, str]:
        if self.bearer_token:
            return {"Authorization": f"Bearer {self.bearer_token}"}
        if self._dpop_manager is not None:
            return self._dpop_manager.build_auth_headers("POST", self.RAG_DEBUG_PATH)
        raise RagServiceUnavailableError(
            "Thiếu thông tin xác thực gọi careflow-ai-service (/api/ai/internal/rag-debug). "
            "Cần cấu hình AI_SERVICE_BEARER_TOKEN / RAG_EVAL_AUTH_TOKEN hoặc IDENTITY_USERNAME/IDENTITY_PASSWORD."
        )

    def debug_rag(self, payload: RagDebugRequestPayload) -> RagDebugResponsePayload:
        url = f"{self.base_url}{self.RAG_DEBUG_PATH}"
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Correlation-Id": str(uuid.uuid4()),
        }
        headers.update(self._auth_headers())

        body_dict = payload.model_dump(by_alias=True, exclude_none=True)
        resp: Optional[httpx.Response] = None
        last_exc: Optional[Exception] = None
        total_attempts = 1 + self.max_transient_retries
        for attempt in range(total_attempts):
            try:
                resp = self._client.post(url, headers=headers, json=body_dict)
                last_exc = None
                if resp.status_code in (502, 503, 504) and attempt < self.max_transient_retries:
                    delay = self.retry_backoff_seconds[min(attempt, len(self.retry_backoff_seconds) - 1)]
                    time.sleep(delay)
                    continue
                break
            except (httpx.TimeoutException, httpx.ConnectError, httpx.ReadError) as exc:
                last_exc = exc
                if attempt < self.max_transient_retries:
                    delay = self.retry_backoff_seconds[min(attempt, len(self.retry_backoff_seconds) - 1)]
                    time.sleep(delay)
                    continue
                raise RagServiceUnavailableError(
                    f"Không thể kết nối careflow-ai-service tại {url}: {exc}"
                ) from exc
            except Exception as exc:
                raise RagServiceUnavailableError(
                    f"Không thể kết nối careflow-ai-service tại {url}: {exc}"
                ) from exc

        if resp is None:
            raise RagServiceUnavailableError(
                f"Không thể kết nối careflow-ai-service tại {url}: {last_exc}"
            )

        if resp.status_code == 503:
            raise RagServiceUnavailableError(
                f"careflow-ai-service trả HTTP 503 tại {url} (kiểm tra profile 'eval' và RAG_ENABLED=true): {resp.text[:300]}"
            )
        if resp.status_code in (401, 403):
            raise RagServiceUnavailableError(
                f"Xác thực careflow-ai-service bị từ chối (HTTP {resp.status_code}): {resp.text[:300]}"
            )
        if resp.status_code != 200:
            raise RagServiceUnavailableError(
                f"careflow-ai-service lỗi HTTP {resp.status_code}: {resp.text[:300]}"
            )

        try:
            parsed = resp.json()
        except Exception as exc:
            raise RagServiceUnavailableError(
                f"Phản hồi JSON từ careflow-ai-service không hợp lệ: {exc}"
            ) from exc

        if isinstance(parsed, dict) and "data" in parsed and "status" in parsed:
            if parsed.get("status") != 200 or parsed.get("data") is None:
                raise RagServiceUnavailableError(
                    f"careflow-ai-service trả về lỗi nghiệp vụ: {parsed.get('message') or parsed}"
                )
            data_obj = parsed["data"]
        else:
            data_obj = parsed

        return RagDebugResponsePayload.model_validate(data_obj)

    def check_ready(self) -> bool:
        """Verify careflow-ai-service health endpoint is reachable."""
        parsed = urlparse(self.base_url)
        health_url = f"{parsed.scheme}://{parsed.netloc}/actuator/health"
        try:
            resp = self._client.get(health_url, timeout=3.0)
            return resp.status_code == 200
        except Exception as exc:
            raise RagServiceUnavailableError(
                f"careflow-ai-service health check thất bại ({health_url}): {exc}"
            ) from exc
