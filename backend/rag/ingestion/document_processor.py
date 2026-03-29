import re
from typing import List, Dict
from services.config import config

class DocumentProcessor:
    
    def clean_text(self, text: str) -> str:
        text = re.sub(r'<[^>]+>', '', text)
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\n+', '\n', text)
        return text.strip()
    
    def chunk_text(self, text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
        chunk_size = chunk_size or config.CHUNK_SIZE
        overlap = overlap or config.CHUNK_OVERLAP
        
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size - overlap):
            chunk = ' '.join(words[i:i + chunk_size])
            if chunk:
                chunks.append(chunk)
        
        return chunks
    
    def process_document(self, raw_text: str, metadata: Dict) -> List[Dict]:
        cleaned_text = self.clean_text(raw_text)
        chunks = self.chunk_text(cleaned_text)
        
        processed_chunks = []
        for idx, chunk in enumerate(chunks):
            chunk_metadata = metadata.copy()
            chunk_metadata['chunk_id'] = idx
            processed_chunks.append({
                'text': chunk,
                'metadata': chunk_metadata
            })
        
        return processed_chunks

document_processor = DocumentProcessor()
