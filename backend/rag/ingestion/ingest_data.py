from scrapers.indian_kanoon_scraper import scraper
from scrapers.bareacts_scraper import bareacts_scraper
from rag.ingestion.document_processor import document_processor
from rag.embeddings.embedding_service import embedding_service
from rag.retrieval.vector_store import vector_store
import asyncio

async def ingest_sample_data():
    print("Starting data ingestion...")
    
    # Sample queries for Indian Kanoon
    queries = [
        "Right to Privacy Article 21",
        "Kesavananda Bharati case",
        "Article 14 equality"
    ]
    
    for query in queries:
        print(f"Scraping: {query}")
        cases = scraper.search_cases(query, max_results=3)
        
        for case in cases:
            case_details = scraper.get_case_details(case['url'])
            if case_details.get('judgement'):
                metadata = {
                    'case_name': case['name'],
                    'source': 'Indian Kanoon',
                    'url': case['url']
                }
                
                chunks = document_processor.process_document(
                    case_details['judgement'],
                    metadata
                )
                
                for chunk in chunks:
                    embedding = embedding_service.generate_embedding(chunk['text'])
                    vector_store.add_documents(
                        embeddings=[embedding],
                        documents=[chunk['text']],
                        metadatas=[chunk['metadata']]
                    )
                
                print(f"Ingested: {case['name']}")
    
    print(f"Total documents in database: {vector_store.get_collection_count()}")
    print("Data ingestion complete!")

if __name__ == "__main__":
    asyncio.run(ingest_sample_data())
