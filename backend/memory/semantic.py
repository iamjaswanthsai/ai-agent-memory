"""
Semantic Memory — Long-term fact storage using ChromaDB.

Stores extracted user facts and preferences as embeddings
for semantic retrieval during conversations.
"""

from __future__ import annotations

import logging
import uuid

import chromadb
from chromadb.config import Settings as ChromaSettings
import google.generativeai as genai

from backend.config import settings

logger = logging.getLogger(__name__)
genai.configure(api_key=settings.GEMINI_API_KEY)


class SemanticMemory:
    """ChromaDB-backed semantic memory for storing user facts and preferences."""

    def __init__(self):
        self._client = chromadb.PersistentClient(
            path=str(settings.CHROMA_DIR),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name="agent_memory",
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(f"Semantic memory initialized: {self._collection.count()} facts stored")

    def _embed(self, text: str) -> list[float]:
        result = genai.embed_content(
            model=settings.EMBEDDING_MODEL,
            content=text,
            task_type="retrieval_document",
        )
        return result["embedding"]

    def _query_embed(self, text: str) -> list[float]:
        result = genai.embed_content(
            model=settings.EMBEDDING_MODEL,
            content=text,
            task_type="retrieval_query",
        )
        return result["embedding"]

    def add_fact(self, fact: str, category: str = "general", confidence: float = 0.8) -> str:
        """Store a fact in semantic memory."""
        fact_id = f"fact_{uuid.uuid4().hex[:8]}"
        embedding = self._embed(fact)
        self._collection.add(
            ids=[fact_id],
            documents=[fact],
            embeddings=[embedding],
            metadatas=[{"category": category, "confidence": confidence}],
        )
        logger.info(f"Stored fact [{category}]: {fact[:60]}...")
        return fact_id

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """Search for relevant facts given a query."""
        if self._collection.count() == 0:
            return []
        embedding = self._query_embed(query)
        results = self._collection.query(
            query_embeddings=[embedding],
            n_results=min(top_k, self._collection.count()),
        )
        facts = []
        for i, doc in enumerate(results["documents"][0]):
            facts.append({
                "id": results["ids"][0][i],
                "fact": doc,
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i],
            })
        return facts

    def get_all(self) -> list[dict]:
        """Get all stored facts."""
        if self._collection.count() == 0:
            return []
        data = self._collection.get(include=["documents", "metadatas"])
        return [
            {"id": data["ids"][i], "fact": data["documents"][i], "metadata": data["metadatas"][i]}
            for i in range(len(data["ids"]))
        ]

    def delete(self, fact_id: str):
        """Delete a specific fact."""
        self._collection.delete(ids=[fact_id])
        logger.info(f"Deleted fact: {fact_id}")

    def clear(self):
        """Clear all facts."""
        self._client.delete_collection("agent_memory")
        self._collection = self._client.get_or_create_collection(
            name="agent_memory", metadata={"hnsw:space": "cosine"},
        )

    @property
    def count(self) -> int:
        return self._collection.count()


semantic_memory = SemanticMemory()
