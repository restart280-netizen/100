import asyncio
from typing import List, Optional
from src.config import settings


class TelegramHandler:
    def __init__(self, chunk_size: Optional[int] = None):
        self.chunk_size = chunk_size or settings.telegram_chunk_size
    
    def chunk_message(self, text: str) -> List[str]:
        if len(text) <= self.chunk_size:
            return [text]
        
        chunks = []
        current_chunk = ""
        
        sentences = text.split(". ")
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) + 2 <= self.chunk_size:
                if current_chunk:
                    current_chunk += ". " + sentence
                else:
                    current_chunk = sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk + ".")
                    current_chunk = sentence
                else:
                    for i in range(0, len(sentence), self.chunk_size):
                        chunks.append(sentence[i:i + self.chunk_size])
                    current_chunk = ""
        
        if current_chunk:
            chunks.append(current_chunk)
        
        return chunks
    
    async def send_chunked_response(
        self,
        text: str,
        chat_id: str,
        send_callback
    ) -> List[dict]:
        chunks = self.chunk_message(text)
        results = []
        
        for i, chunk in enumerate(chunks):
            result = await send_callback(
                chat_id=chat_id,
                text=chunk,
                chunk_index=i,
                total_chunks=len(chunks)
            )
            results.append(result)
            
            if i < len(chunks) - 1:
                await asyncio.sleep(0.1)
        
        return results
    
    @staticmethod
    def format_response_with_metadata(
        text: str,
        metadata: dict,
        include_debug: bool = False
    ) -> str:
        formatted = text
        
        if include_debug and metadata:
            debug_info = "\n\n---\n"
            if "latency_ms" in metadata:
                debug_info += f"⏱️ Latency: {metadata['latency_ms']:.2f}ms\n"
            if "cached" in metadata:
                debug_info += f"💾 Cached: {metadata['cached']}\n"
            if "documents" in metadata:
                debug_info += f"📄 Documents: {len(metadata['documents'])}\n"
            
            formatted += debug_info
        
        return formatted
