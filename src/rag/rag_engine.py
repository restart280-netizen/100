import asyncio
import time
from typing import List, Dict, Any, Optional
import numpy as np
from sentence_transformers import SentenceTransformer
from src.config import settings
from src.cache import get_redis_cache


class RAGEngine:
    def __init__(self):
        self.model: Optional[SentenceTransformer] = None
        self.documents: List[Dict[str, Any]] = []
        self.embeddings: Optional[np.ndarray] = None
    
    async def initialize(self):
        loop = asyncio.get_event_loop()
        self.model = await loop.run_in_executor(
            None,
            lambda: SentenceTransformer(settings.embedding_model)
        )
        await self._load_sample_documents()
    
    async def _load_sample_documents(self):
        self.documents = [
            {
                "id": "doc1",
                "text": "Redis is an in-memory data structure store used as a database, cache, and message broker.",
                "metadata": {"category": "technology", "source": "docs"}
            },
            {
                "id": "doc2",
                "text": "Server-sent events (SSE) is a server push technology enabling a client to receive automatic updates from a server via HTTP connection.",
                "metadata": {"category": "technology", "source": "docs"}
            },
            {
                "id": "doc3",
                "text": "Load testing is the process of putting demand on a system and measuring its response.",
                "metadata": {"category": "testing", "source": "docs"}
            },
            {
                "id": "doc4",
                "text": "RAG combines retrieval of relevant documents with generative AI to produce contextually accurate responses.",
                "metadata": {"category": "ai", "source": "docs"}
            },
            {
                "id": "doc5",
                "text": "P95 latency is the 95th percentile of response times, meaning 95% of requests complete faster than this value.",
                "metadata": {"category": "performance", "source": "docs"}
            },
            {
                "id": "doc6",
                "text": "Caching strategies include hot path (frequent access), warm path (moderate access), and cold path (infrequent access).",
                "metadata": {"category": "architecture", "source": "docs"}
            },
            {
                "id": "doc7",
                "text": "Telegram bots can send messages up to 4096 characters, requiring chunking for longer responses.",
                "metadata": {"category": "messaging", "source": "docs"}
            },
            {
                "id": "doc8",
                "text": "Request timeouts prevent resource exhaustion by terminating long-running operations.",
                "metadata": {"category": "performance", "source": "docs"}
            },
        ]
        
        texts = [doc["text"] for doc in self.documents]
        loop = asyncio.get_event_loop()
        self.embeddings = await loop.run_in_executor(
            None,
            lambda: self.model.encode(texts)
        )
    
    async def query(
        self,
        query: str,
        session_id: Optional[str] = None,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        start_time = time.time()
        
        cache = get_redis_cache()
        
        if use_cache:
            cached_result = await cache.get_rag_result(query)
            if cached_result:
                cached_result["cached"] = True
                cached_result["latency_ms"] = (time.time() - start_time) * 1000
                return cached_result
        
        session_context = None
        if session_id:
            session_context = await cache.get_session(session_id)
        
        loop = asyncio.get_event_loop()
        query_embedding = await loop.run_in_executor(
            None,
            lambda: self.model.encode([query])
        )
        
        similarities = np.dot(self.embeddings, query_embedding.T).flatten()
        top_indices = np.argsort(similarities)[::-1][:settings.max_documents]
        
        retrieved_docs = []
        for idx in top_indices:
            if similarities[idx] >= settings.similarity_threshold:
                doc = self.documents[idx].copy()
                doc["similarity"] = float(similarities[idx])
                retrieved_docs.append(doc)
        
        await asyncio.sleep(0.05)
        
        response_text = self._generate_response(query, retrieved_docs, session_context)
        
        result = {
            "query": query,
            "response": response_text,
            "documents": retrieved_docs,
            "session_id": session_id,
            "cached": False,
            "latency_ms": (time.time() - start_time) * 1000
        }
        
        if use_cache:
            await cache.set_rag_result(query, result)
        
        return result
    
    def _generate_response(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        session_context: Optional[Dict[str, Any]]
    ) -> str:
        if not documents:
            return "I couldn't find relevant information to answer your query."
        
        context_parts = [doc["text"] for doc in documents[:3]]
        context = " ".join(context_parts)
        
        response = f"Based on the retrieved information: {context[:200]}... "
        response += f"In response to '{query}', here's what I found from {len(documents)} relevant documents."
        
        if session_context:
            response += f" (Session context: {session_context.get('user_name', 'anonymous')})"
        
        return response
    
    async def query_stream(
        self,
        query: str,
        session_id: Optional[str] = None
    ):
        result = await self.query(query, session_id, use_cache=False)
        
        response_text = result["response"]
        chunk_size = 20
        
        for i in range(0, len(response_text), chunk_size):
            chunk = response_text[i:i + chunk_size]
            yield {
                "type": "chunk",
                "data": chunk,
                "metadata": {
                    "progress": min((i + chunk_size) / len(response_text), 1.0)
                }
            }
            await asyncio.sleep(0.01)
        
        yield {
            "type": "complete",
            "data": result,
            "metadata": {
                "total_documents": len(result["documents"]),
                "latency_ms": result["latency_ms"]
            }
        }
