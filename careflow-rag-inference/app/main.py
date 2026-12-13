import os
import time
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

import torch
import torch.nn.functional as F
from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

EMBED_MODEL_NAME = os.getenv("EMBED_MODEL_NAME", "BAAI/bge-m3")
RERANK_MODEL_NAME = os.getenv("RERANK_MODEL_NAME", "BAAI/bge-reranker-v2-m3")
API_KEY = os.getenv("RAG_INFERENCE_API_KEY", "").strip()
LAZY_LOAD = os.getenv("RAG_LAZY_LOAD", "false").lower() == "true"

_state: Dict[str, Any] = {
    "embedder": None,
    "reranker": None,
    "embed_backend": None,
    "rerank_backend": None,
    "device": "cuda" if torch.cuda.is_available() else "cpu",
}


class _TransformersEmbedder:
    def __init__(self, model_name: str, device: str, use_fp16: bool):
        from transformers import AutoModel, AutoTokenizer

        self.device = device
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        dtype = torch.float16 if use_fp16 and device == "cuda" else torch.float32
        self.model = AutoModel.from_pretrained(model_name, dtype=dtype).to(device)
        self.model.eval()

    def encode(
        self,
        texts: List[str],
        batch_size: int = 32,
        max_length: int = 1024,
        return_dense: bool = True,
        return_sparse: bool = False,
        return_colbert_vecs: bool = False,
    ) -> Dict[str, Any]:
        import numpy as np

        batches: List[np.ndarray] = []
        for start in range(0, len(texts), batch_size):
            sub_texts = texts[start : start + batch_size]
            encoded = self.tokenizer(
                sub_texts,
                padding=True,
                truncation=True,
                max_length=max_length,
                return_tensors="pt",
            ).to(self.device)
            with torch.inference_mode():
                cls_emb = self.model(**encoded).last_hidden_state[:, 0]
                dense = F.normalize(cls_emb, p=2, dim=-1).cpu().to(torch.float32).numpy()
            batches.append(dense)

        all_vecs = np.concatenate(batches, axis=0) if batches else np.zeros((0, 1024), dtype=np.float32)
        return {"dense_vecs": all_vecs}


class _TransformersReranker:
    def __init__(self, model_name: str, device: str, use_fp16: bool):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.device = device
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        dtype = torch.float16 if use_fp16 and device == "cuda" else torch.float32
        self.model = AutoModelForSequenceClassification.from_pretrained(model_name, dtype=dtype).to(device)
        self.model.eval()

    def compute_score(self, pairs: List[List[str]], normalize: bool = True) -> List[float]:
        scores: List[float] = []
        batch_size = 16
        for start in range(0, len(pairs), batch_size):
            sub_pairs = pairs[start : start + batch_size]
            encoded = self.tokenizer(
                sub_pairs,
                padding=True,
                truncation=True,
                max_length=1024,
                return_tensors="pt",
            ).to(self.device)
            with torch.inference_mode():
                logits = self.model(**encoded, return_dict=True).logits.view(-1).float()
                if normalize:
                    logits = torch.sigmoid(logits)
                scores.extend(logits.cpu().tolist())
        return scores


def verify_api_key(
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
) -> None:
    if not API_KEY:
        return
    bearer = ""
    if authorization and authorization.lower().startswith("bearer "):
        bearer = authorization[7:].strip()
    if x_api_key != API_KEY and bearer != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing inference API key",
        )


def _load_embedder():
    if _state["embedder"] is None:
        use_fp16 = _state["device"] == "cuda"
        try:
            from FlagEmbedding import BGEM3FlagModel

            _state["embedder"] = BGEM3FlagModel(
                EMBED_MODEL_NAME,
                use_fp16=use_fp16,
                device=_state["device"],
            )
            _state["embed_backend"] = "FlagEmbedding"
        except ImportError:
            _state["embedder"] = _TransformersEmbedder(
                EMBED_MODEL_NAME,
                device=_state["device"],
                use_fp16=use_fp16,
            )
            _state["embed_backend"] = "transformers"
    return _state["embedder"]


def _load_reranker():
    if _state["reranker"] is None:
        use_fp16 = _state["device"] == "cuda"
        try:
            from FlagEmbedding import FlagReranker

            _state["reranker"] = FlagReranker(
                RERANK_MODEL_NAME,
                use_fp16=use_fp16,
                device=_state["device"],
            )
            _state["rerank_backend"] = "FlagEmbedding"
        except ImportError:
            _state["reranker"] = _TransformersReranker(
                RERANK_MODEL_NAME,
                device=_state["device"],
                use_fp16=use_fp16,
            )
            _state["rerank_backend"] = "transformers"
    return _state["reranker"]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if not LAZY_LOAD:
        _load_embedder()
        _load_reranker()
    yield
    _state["embedder"] = None
    _state["reranker"] = None
    _state["embed_backend"] = None
    _state["rerank_backend"] = None


app = FastAPI(
    title="CareFlow RAG Inference Worker",
    description="Dedicated GPU/CPU inference worker for BAAI/bge-m3 and BAAI/bge-reranker-v2-m3",
    version="2.0.0",
    lifespan=lifespan,
)


class EmbedRequest(BaseModel):
    texts: List[str] = Field(..., min_length=1, max_length=256)
    batch_size: int = Field(default=32, ge=1, le=128)
    max_length: int = Field(default=1024, ge=64, le=8192)
    return_sparse: bool = False


class EmbedResponse(BaseModel):
    model: str
    device: str
    dimension: int
    embeddings: List[List[float]]
    sparse_weights: Optional[List[Dict[str, float]]] = None
    latency_ms: float


class RerankRequest(BaseModel):
    query: str = Field(..., min_length=1)
    documents: List[str] = Field(..., min_length=1, max_length=100)
    top_k: Optional[int] = Field(default=None, ge=1, le=100)
    normalize: bool = True


class RerankItem(BaseModel):
    index: int
    score: float
    text: str


class RerankResponse(BaseModel):
    model: str
    device: str
    results: List[RerankItem]
    latency_ms: float


@app.get("/health")
def health() -> Dict[str, Any]:
    gpu_name = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    return {
        "status": "ok",
        "device": _state["device"],
        "gpu_name": gpu_name,
        "embed_model": EMBED_MODEL_NAME,
        "rerank_model": RERANK_MODEL_NAME,
        "embedder_loaded": _state["embedder"] is not None,
        "reranker_loaded": _state["reranker"] is not None,
        "embed_backend": _state["embed_backend"],
        "rerank_backend": _state["rerank_backend"],
    }


@app.post("/embed", response_model=EmbedResponse, dependencies=[Depends(verify_api_key)])
def embed(req: EmbedRequest) -> EmbedResponse:
    t0 = time.perf_counter()
    model = _load_embedder()
    out = model.encode(
        req.texts,
        batch_size=req.batch_size,
        max_length=req.max_length,
        return_dense=True,
        return_sparse=req.return_sparse,
        return_colbert_vecs=False,
    )
    dense_vecs = out["dense_vecs"].tolist()
    dim = len(dense_vecs[0]) if dense_vecs else 0

    sparse_out: Optional[List[Dict[str, float]]] = None
    if req.return_sparse and "lexical_weights" in out:
        sparse_out = [
            {str(k): float(v) for k, v in item.items()}
            for item in out["lexical_weights"]
        ]

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return EmbedResponse(
        model=EMBED_MODEL_NAME,
        device=_state["device"],
        dimension=dim,
        embeddings=dense_vecs,
        sparse_weights=sparse_out,
        latency_ms=latency_ms,
    )


@app.post("/rerank", response_model=RerankResponse, dependencies=[Depends(verify_api_key)])
def rerank(req: RerankRequest) -> RerankResponse:
    t0 = time.perf_counter()
    model = _load_reranker()
    pairs = [[req.query, doc] for doc in req.documents]
    scores = model.compute_score(pairs, normalize=req.normalize)
    if isinstance(scores, (float, int)):
        scores = [float(scores)]
    else:
        scores = [float(s) for s in scores]

    ranked = sorted(
        [
            RerankItem(index=idx, score=round(score, 6), text=req.documents[idx])
            for idx, score in enumerate(scores)
        ],
        key=lambda item: item.score,
        reverse=True,
    )
    if req.top_k is not None:
        ranked = ranked[: req.top_k]

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return RerankResponse(
        model=RERANK_MODEL_NAME,
        device=_state["device"],
        results=ranked,
        latency_ms=latency_ms,
    )
