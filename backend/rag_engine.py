from vector_store import search_user_documents


def retrieve_context(user_id, question, n_results=3):

    results = search_user_documents(
        user_id=user_id,
        query=question,
        n_results=n_results
    )

    retrieved_chunks = []

    if not results["documents"] or not results["documents"][0]:
        return []

    for i, text in enumerate(results["documents"][0]):

        metadata = results["metadatas"][0][i]

        retrieved_chunks.append({
            "text": text,
            "filename": metadata["filename"],
            "page": metadata["page"],
            "doc_type": metadata["doc_type"],
            "document_id": metadata["document_id"]
        })

    return retrieved_chunks