import json
import os
from typing import List, Dict, Any
from haystack.dataclasses import Document
from haystack.components.embedders import SentenceTransformersDocumentEmbedder
from haystack.components.writers import DocumentWriter
from haystack_integrations.document_stores.weaviate import WeaviateDocumentStore
from haystack import Pipeline

WEAVIATE_URL = os.environ.get("WEAVIATE_URL", "http://localhost:8080")
EMBEDDING_MODEL = "akhooli/Arabic-SBERT-100K"   # We can change this later to improve embedding quality

def convert_json_to_documents(json_data: List[Dict[str, Any]]) -> List[Document]:
    """Converts a list of JSON objects into a list of Haystack Documents."""
    documents = []
    for item in json_data:
        content = f"Request Type: {item.get('RequestTypeName', 'N/A')}\n"
        content += f"City: {item.get('City', 'N/A')}\n"
        if item.get('District'):
            content += f"District: {item.get('District')}\n"
        content += f"Transaction Area: {item.get('TransactionArea', 'N/A')} square meters\n"
        content += f"Price Per Meter: {item.get('PricePerMeter', 'N/A')}\n"
        content += f"Amount: {item.get('Amount', 'N/A')}\n"
        content += f"Creation Date: {item.get('CreatedOn', 'N/A')}\n"
        document = Document(content=content, meta=item)
        documents.append(document)
    return documents

def main():
    """Main function to clear the DocumentStore and index new data, following the Haystack protocol."""
    print("--- Starting Daily Data Ingestion Process ---")
    
    try:
        # --- Clear the DocumentStore ---
        print(f"Connecting to Weaviate DocumentStore at {WEAVIATE_URL}...")
        document_store = WeaviateDocumentStore(url=WEAVIATE_URL)

        # --- Fetch all existing document objects. ---
        print("Fetching all existing document IDs to clear the store...")
        existing_docs = document_store.filter_documents()
        
        # --- Extract their IDs and delete them. ---
        if existing_docs:
            ids_to_delete = [doc.id for doc in existing_docs]
            document_store.delete_documents(document_ids=ids_to_delete)
            print(f"Successfully deleted {len(ids_to_delete)} old documents.")
        else:
            print("DocumentStore is already empty. Starting fresh.")

        # --- Load and convert the new JSON data ---
        with open('C:\\Users\\ASUS\\Desktop\\Backend\\Scripts\\transactions.json', 'r', encoding='utf-8') as f:
            real_estate_data = json.load(f)

        documents = convert_json_to_documents(real_estate_data)
        if not documents:
            print("No new documents to index. Exiting.")
            return
        print(f"Successfully converted {len(documents)} JSON objects to Haystack Documents.")

        # --- Run the Haystack pipeline to index the new data ---
        doc_embedder = SentenceTransformersDocumentEmbedder(model=EMBEDDING_MODEL)
        doc_writer = DocumentWriter(document_store=document_store)

        indexing_pipeline = Pipeline()
        indexing_pipeline.add_component("embedder", doc_embedder)
        indexing_pipeline.add_component("writer", doc_writer)
        indexing_pipeline.connect("embedder.documents", "writer.documents")

        print("Indexing pipeline created. Indexing new data...")
        indexing_pipeline.run({"embedder": {"documents": documents}})

        print("\n--- Indexing Complete! ---")
        print(f"Successfully indexed {document_store.count_documents()} new documents into Weaviate.")

    except Exception as e:
        print(f"\nAn unexpected error occurred: {e}")
        print("\nPlease ensure your Weaviate Docker container is running.")

if __name__ == "__main__":
    main()