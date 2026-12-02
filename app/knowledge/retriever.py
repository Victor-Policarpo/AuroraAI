from app.knowledge.vector_store import get_vector_store

MIN_RELEVANCE_SCORE = 0.60


def search_store_policies(
    query: str,
    category: str | None = None,
    k: int = 4,
) -> str:
    vector_store = get_vector_store()

    search_filter = {"category": {"$eq": category}} if category and category != "all" else None

    results = vector_store.similarity_search_with_relevance_scores(
        query,
        k=k,
        filter=search_filter,
    )

    relevant_chunks = [
        (doc, score) for doc, score in results if score >= MIN_RELEVANCE_SCORE
    ]

    if not relevant_chunks:
        return (
            "No specific information on this topic was found "
            "in Aurora's official policy database."
        )

    seen_contents = set()
    formatted_sections = []

    for doc, score in relevant_chunks:
        content = doc.page_content.strip()
        if content in seen_contents:
            continue
        seen_contents.add(content)

        source = doc.metadata.get("source", "documento_oficial")
        secao = doc.metadata.get("secao")
        header = f"[Fonte: {source} | Seção: {secao}]" if secao else f"[Fonte: {source}]"
        formatted_sections.append(f"{header}\n{content}")

    return "\n\n---\n\n".join(formatted_sections)