from backend.app.services.retrieval_service import KeywordRetriever


def test_retrieval():
    retriever = KeywordRetriever()

    results = retriever.search(
        retriever.issues[0]["title"],
        top_k=3
    )

    assert len(results) > 0
    assert len(results) <= 3

    assert all(
        0 <= result["similarity_score"] <= 1
        for result in results
    )


def test_empty_query():
    retriever = KeywordRetriever()

    assert retriever.search("") == []