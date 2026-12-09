import chromadb
from pathlib import Path
import uuid

# Persistent database location
BASE_DIR = Path(__file__).resolve().parent.parent
CHROMA_DIR = BASE_DIR / "storage" / "chroma_db"

# Create ChromaDB client
client = chromadb.PersistentClient(
    path=str(CHROMA_DIR)
)

# Create or get collection
collection = client.get_or_create_collection(
    name="study_documents",
    metadata={"hnsw:space": "cosine"}
)


def add_document_chunks(
    user_id,
    document_id,
    filename,
    doc_type,
    chunks
):
    if not chunks:
        return 0

    ids = []
    documents = []
    metadatas = []

    for chunk in chunks:
        ids.append(str(uuid.uuid4()))
        documents.append(chunk["text"])

        metadatas.append({
            "user_id": int(user_id),
            "document_id": int(document_id),
            "filename": filename,
            "doc_type": doc_type,
            "page": int(chunk["page"])
        })

    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas
    )

    return len(ids)


def search_user_documents(user_id, query, n_results=3):
    results = collection.query(
        query_texts=[query],
        n_results=n_results,
        where={"user_id": int(user_id)}
    )

    return results