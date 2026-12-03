"""1024-d BAAI/bge-m3 embedding client (Inference Service or local CUDA GPU) with NPZ cache."""

from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from pathlib import Path
from typing import Dict, List

import numpy as np

from registry import EMBED_CACHE_PATH, EMBED_MODEL_NAME


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_embed_cache(cache_path: Path = EMBED_CACHE_PATH) -> Dict[str, np.ndarray]:
    if not cache_path.exists():
        return {}
    try:
        with np.load(cache_path, allow_pickle=False) as data:
            hashes = data["hashes"]
            vectors = data["vectors"]
        return {str(h): vectors[i] for i, h in enumerate(hashes)}
    except Exception as exc:
        print(f"[WARN] Could not load embedding cache ({exc}), starting fresh.")
        return {}


def save_embed_cache(cache: Dict[str, np.ndarray], cache_path: Path = EMBED_CACHE_PATH) -> None:
    if not cache:
        return
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    hashes = np.array(list(cache.keys()), dtype="<U64")
    vectors = np.stack(list(cache.values()), axis=0).astype(np.float32)
    np.savez_compressed(cache_path, hashes=hashes, vectors=vectors)


def _check_inference_service(base_url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{base_url.rstrip('/')}/health", timeout=2) as resp:
            return resp.status == 200
    except Exception:
        return False


def embed_texts_bge_m3(
    texts: List[str],
    embed_mode: str = "auto",
    service_url: str = "http://127.0.0.1:8096",
    batch_size: int = 32,
    cache_path: Path = EMBED_CACHE_PATH,
) -> List[np.ndarray]:
    cache = load_embed_cache(cache_path)
    hashes = [_sha256_text(t) for t in texts]
    missing_indices = [i for i, h in enumerate(hashes) if h not in cache]

    print(
        f"[EMBED] Total chunks: {len(texts)} | Cache hits: {len(texts) - len(missing_indices)} | To encode: {len(missing_indices)}"
    )

    if missing_indices:
        use_service = embed_mode == "service" or (embed_mode == "auto" and _check_inference_service(service_url))
        t0 = time.perf_counter()

        if use_service:
            print(f"[EMBED] Encoding via careflow-rag-inference service at {service_url} ...")
            for start in range(0, len(missing_indices), batch_size):
                batch_idx = missing_indices[start : start + batch_size]
                batch_texts = [texts[i] for i in batch_idx]
                payload = json.dumps(
                    {"texts": batch_texts, "batch_size": min(batch_size, len(batch_texts)), "max_length": 1024, "return_sparse": False}
                ).encode("utf-8")
                req = urllib.request.Request(
                    f"{service_url.rstrip('/')}/embed",
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=120) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                    for idx, vec in zip(batch_idx, body["embeddings"]):
                        cache[hashes[idx]] = np.asarray(vec, dtype=np.float32)
                done = min(start + batch_size, len(missing_indices))
                if done % 256 == 0 or done == len(missing_indices):
                    print(f"  -> Service encoded {done}/{len(missing_indices)} chunks")
        else:
            import torch
            import torch.nn.functional as F
            from transformers import AutoModel, AutoTokenizer

            device = "cuda" if torch.cuda.is_available() else "cpu"
            gpu_label = torch.cuda.get_device_name(0) if device == "cuda" else "CPU"
            print(f"[EMBED] Encoding locally on {device.upper()} ({gpu_label}) with {EMBED_MODEL_NAME} ...")

            tokenizer = AutoTokenizer.from_pretrained(EMBED_MODEL_NAME)
            dtype = torch.float16 if device == "cuda" else torch.float32
            model = AutoModel.from_pretrained(EMBED_MODEL_NAME, dtype=dtype).to(device)
            model.eval()

            missing_texts = [texts[i] for i in missing_indices]
            for start in range(0, len(missing_texts), batch_size):
                sub_texts = missing_texts[start : start + batch_size]
                sub_idx = missing_indices[start : start + batch_size]
                encoded = tokenizer(sub_texts, padding=True, truncation=True, max_length=1024, return_tensors="pt").to(device)
                with torch.inference_mode():
                    cls_emb = model(**encoded).last_hidden_state[:, 0]
                    dense_vecs = F.normalize(cls_emb, p=2, dim=-1).cpu().to(torch.float32).numpy()

                for idx, vec in zip(sub_idx, dense_vecs):
                    cache[hashes[idx]] = np.asarray(vec, dtype=np.float32)
                done = min(start + batch_size, len(missing_texts))
                if done % 256 == 0 or done == len(missing_texts):
                    print(f"  -> GPU encoded {done}/{len(missing_texts)} chunks ({time.perf_counter() - t0:.1f}s)")

        save_embed_cache(cache, cache_path)
        print(f"[EMBED] Saved compressed embedding cache to {cache_path}")

    return [cache[h] for h in hashes]
