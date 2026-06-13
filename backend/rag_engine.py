import os
import re
import json
from typing import List, Dict, Optional

import aiofiles
import numpy as np
import faiss
from sqlalchemy.orm import Session

from config import get_settings
from models import KnowledgeBase

settings = get_settings()

CHUNK_SIZE = 500

_chroma_client = None


def _get_index_path(user_id: int, kb_id: int) -> str:
    return os.path.join(settings.data_dir, str(user_id), "kb", str(kb_id))


def _chunk_text(text: str) -> List[str]:
    sentences = re.split(r'(?<=[。！？.!?])\s+', text)
    chunks, current = [], ""
    for s in sentences:
        if len(current) + len(s) <= CHUNK_SIZE:
            current += s + " "
        else:
            if current.strip():
                chunks.append(current.strip())
            current = s + " "
    if current.strip():
        chunks.append(current.strip())
    # Merge adjacent chunks
    result = []
    for i in range(0, len(chunks), 3):
        result.extend(chunks[i:i + 3])
    final = []
    for i in range(0, len(result), 2):
        merged = " ".join(result[i:i + 2])
        if merged.strip():
            final.append(merged.strip())
    return final or ([text[:CHUNK_SIZE]] if text else [text])


def _extract_text_from_md(content: bytes) -> str:
    text = content.decode("utf-8", errors="ignore")
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`[^`]+`", "", text)
    text = re.sub(r"!\[.*?\]\(.*?\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)
    text = re.sub(r"#{1,6}\s+", "", text)
    text = re.sub(r"[*_]{1,2}([^*_]+)[*_]{1,2}", r"\1", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    return text.strip()


_embedding_model = None


def _get_embedding(texts: List[str]) -> np.ndarray:
    global _embedding_model
    if _embedding_model is None:
        from sentence_transformers import SentenceTransformer
        _embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    vectors = _embedding_model.encode(texts, convert_to_numpy=True)
    # Normalize for cosine similarity
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1, norms)
    return (vectors / norms).astype(np.float32)


class FAISSIndex:
    def __init__(self, user_id: int, kb_id: int):
        self.user_id = user_id
        self.kb_id = kb_id
        self.index_dir = _get_index_path(user_id, kb_id)
        self.index_path = os.path.join(self.index_dir, "index.faiss")
        self.meta_path = os.path.join(self.index_dir, "meta.json")
        self.index: Optional[faiss.IndexFlatIP] = None
        self.metadata: List[Dict] = []

    def _ensure_dir(self):
        os.makedirs(self.index_dir, exist_ok=True)

    def load(self):
        self._ensure_dir()
        if os.path.exists(self.index_path):
            self.index = faiss.read_index(self.index_path)
            if os.path.exists(self.meta_path):
                with open(self.meta_path, "r", encoding="utf-8") as f:
                    self.metadata = json.load(f)
        else:
            self.index = None
            self.metadata = []

    def save(self):
        self._ensure_dir()
        if self.index is not None:
            faiss.write_index(self.index, self.index_path)
        with open(self.meta_path, "w", encoding="utf-8") as f:
            json.dump(self.metadata, f, ensure_ascii=False)

    def add(self, embeddings: np.ndarray, chunks: List[str], chunk_meta: List[Dict]):
        if self.index is None:
            d = embeddings.shape[1]
            self.index = faiss.IndexFlatIP(d)
        self.index.add(embeddings)
        self.metadata.extend([
            {"content": chunk, **meta} for chunk, meta in zip(chunks, chunk_meta)
        ])

    def search(self, query_emb: np.ndarray, k: int) -> List[Dict]:
        if self.index is None or self.index.ntotal == 0:
            return []
        k = min(k, self.index.ntotal)
        D, I = self.index.search(query_emb.astype(np.float32), k)
        results = []
        for dist, idx in zip(D[0], I[0]):
            if 0 <= idx < len(self.metadata):
                m = self.metadata[idx]
                results.append({
                    "content": m.get("content", ""),
                    "filename": m.get("filename", ""),
                    "score": float(dist),
                    "metadata": m,
                })
        return results

    def delete_all(self):
        if os.path.exists(self.index_path):
            os.remove(self.index_path)
        if os.path.exists(self.meta_path):
            os.remove(self.meta_path)
        self.index = None
        self.metadata = []

    def delete_by_doc_id(self, doc_id: int):
        keep_meta = [m for m in self.metadata if m.get("doc_id") != doc_id]
        if len(keep_meta) == len(self.metadata):
            return
        self.metadata = keep_meta
        # Rebuild index from scratch
        if not self.metadata:
            self.index = None
        else:
            texts = [m["content"] for m in self.metadata]
            embs = _get_embedding(texts)
            d = embs.shape[1]
            self.index = faiss.IndexFlatIP(d)
            self.index.add(embs)
        self.save()


class RAGEngine:
    def __init__(self, db: Session):
        self.db = db

    async def process_document(self, kb_id: int, doc_id: int, file_path: str, filename: str) -> int:
        async with aiofiles.open(file_path, "rb") as f:
            content = await f.read()

        text = _extract_text_from_md(content)
        if not text:
            return 0

        chunks = _chunk_text(text)
        if not chunks:
            return 0

        embeddings = _get_embedding(chunks)

        kb = self.db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        faiss_idx = FAISSIndex(kb.user_id, kb_id)
        faiss_idx.load()

        chunk_meta = [
            {"doc_id": doc_id, "kb_id": kb_id, "filename": filename, "chunk_index": i}
            for i in range(len(chunks))
        ]
        faiss_idx.add(embeddings, chunks, chunk_meta)
        faiss_idx.save()

        from models import Document
        doc = self.db.query(Document).filter(Document.id == doc_id).first()
        if doc:
            doc.chunk_count = len(chunks)
            self.db.commit()

        return len(chunks)

    async def retrieve(self, kb_id: int, query: str, top_k: int = 5) -> List[dict]:
        kb = self.db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        if not kb:
            return []

        faiss_idx = FAISSIndex(kb.user_id, kb_id)
        faiss_idx.load()

        if faiss_idx.index is None or faiss_idx.index.ntotal == 0:
            return []

        query_emb = _get_embedding([query])
        return faiss_idx.search(query_emb, top_k)

    async def delete_kb_vectors(self, kb_id: int, user_id: int):
        faiss_idx = FAISSIndex(user_id, kb_id)
        faiss_idx.delete_all()

    async def delete_doc_vectors(self, kb_id: int, user_id: int, doc_id: int):
        faiss_idx = FAISSIndex(user_id, kb_id)
        faiss_idx.load()
        faiss_idx.delete_by_doc_id(doc_id)

    async def chat_stream(self, kb_id: int, query: str, user_api_key: str, user_base_url: str,
                          user_model: str, top_k: int = 5):
        import aiohttp

        docs = await self.retrieve(kb_id, query, top_k)

        if docs:
            context = "【参考知识库内容】\n\n"
            for i, doc in enumerate(docs, 1):
                context += f"[文档{i} - {doc['filename']}]\n{doc['content']}\n\n"
            context += "【问题结束】\n\n"
        else:
            context = "【注意】知识库中未找到相关参考内容，请基于你的知识回答。\n\n"

        instructions = (
            "你是一个有用的AI助手。用户可能会提供一段从知识库中检索到的参考内容（标记在【参考知识库内容】和【问题结束】之间）。"
            "如果提供了参考内容，请优先基于这些内容来回答问题。"
            "如果参考内容中没有足够的信息来回答问题，请明确指出这一点，并基于你的知识补充。"
            "回答时，请注明你使用了哪些参考文档。如果没有任何参考内容，则基于你的知识回答。"
            "请用中文回答，保持专业、简洁、有条理。"
        )

        base_url = user_base_url or settings.ai_base_url
        model = user_model or settings.default_model
        headers = {
            "Authorization": f"Bearer {user_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "input": [{
                "type": "message",
                "role": "user",
                "content": [{"type": "input_text", "text": f"{context}用户问题：{query}"}]
            }],
            "stream": True,
            "instructions": instructions,
        }

        endpoint = f"{base_url.rstrip('/')}/responses"
        timeout = aiohttp.ClientTimeout(total=120)

        last_event = ""

        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(endpoint, json=payload, headers=headers) as resp:
                buf = b""
                async for chunk in resp.content.iter_chunked(4096):
                    buf += chunk
                    while b"\n" in buf:
                        line_bytes, buf = buf.split(b"\n", 1)
                        line = line_bytes.decode("utf-8", errors="ignore").rstrip()
                        if not line:
                            continue
                        if line.startswith("event: "):
                            last_event = line[7:].strip()
                            continue
                        if not line.startswith("data: "):
                            continue
                        data_str = line[6:].strip()
                        if not data_str:
                            continue
                        try:
                            chunk_data = json.loads(data_str)
                            evt = chunk_data.get("type", last_event)
                            if evt in ("response.content_part.added", "response.content_part.done"):
                                part = chunk_data.get("part", {})
                                if part.get("type") == "output_text":
                                    text = part.get("text", "")
                                    if text:
                                        yield text
                            elif evt == "response.done":
                                return
                        except Exception:
                            pass

    async def close(self):
        pass
