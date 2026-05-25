import httpx
import numpy as np
import faiss
import json
from typing import List, Dict, Any
import asyncio

from backend.utils.config import config
from backend.utils.logger import setup_logger
from backend.services.crud import get_all_emails

logger = setup_logger("search_service")

BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent"

class SemanticSearch:
    def __init__(self):
        self.dimension = 768 # Gemini text-embedding-004 dimension
        self.index = faiss.IndexFlatL2(self.dimension)
        self.email_mapping = {} # FAISS id -> Email dict
        self.is_indexed = False

    async def get_embedding(self, text: str) -> np.ndarray:
        """Fetch embedding from Gemini."""
        if not text:
            return np.zeros(self.dimension, dtype=np.float32)
            
        url = f"{BASE_URL}?key={config.GEMINI_API_KEY}"
        payload = {
            "model": "models/text-embedding-004",
            "content": {
                "parts": [{"text": text[:2000]}] # Truncate to save tokens
            }
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=payload, timeout=10.0)
                if response.status_code == 200:
                    data = response.json()
                    vector = data["embedding"]["values"]
                    return np.array(vector, dtype=np.float32)
                else:
                    logger.error(f"Embedding failed: {response.text}")
                    return np.zeros(self.dimension, dtype=np.float32)
        except Exception as e:
            logger.error(f"Embedding request error: {e}")
            return np.zeros(self.dimension, dtype=np.float32)

    async def build_index(self):
        """Fetch all emails from DB and build FAISS index."""
        logger.info("Building FAISS semantic search index...")
        emails = await get_all_emails(skip=0, limit=1000) # Index last 1000 emails
        
        self.index = faiss.IndexFlatL2(self.dimension)
        self.email_mapping = {}
        
        if not emails:
            self.is_indexed = True
            return

        # Batch embed (naive sequential for now to avoid rate limits)
        vectors = []
        for i, email in enumerate(emails):
            text_to_embed = f"Subject: {email.subject}\nCategory: {email.category}\nSummary: {email.summary}"
            vector = await self.get_embedding(text_to_embed)
            vectors.append(vector)
            self.email_mapping[i] = {
                "id": email.id,
                "message_id": email.message_id,
                "subject": email.subject,
                "sender": email.sender,
                "category": email.category,
                "summary": email.summary,
                "date": email.date_received.isoformat() if email.date_received else None
            }
            if i % 10 == 0:
                await asyncio.sleep(1) # Rate limit respect
                
        matrix = np.vstack(vectors)
        self.index.add(matrix)
        self.is_indexed = True
        logger.info(f"Successfully indexed {len(emails)} emails.")

    async def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search the index for semantically similar emails."""
        if not self.is_indexed:
            await self.build_index()
            
        if self.index.ntotal == 0:
            return []
            
        query_vector = await self.get_embedding(query)
        if not np.any(query_vector):
            return []
            
        query_matrix = np.array([query_vector])
        distances, indices = self.index.search(query_matrix, min(top_k, self.index.ntotal))
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx != -1 and idx in self.email_mapping:
                results.append({
                    "score": float(distances[0][i]),
                    "email": self.email_mapping[idx]
                })
        return results

search_engine = SemanticSearch()
