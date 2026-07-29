from app.core.knowledge import KnowledgeChunk
from app.modules.knowledge.keyword_retriever import (
    KeywordRetriever,
)


def chunk(
    content: str,
    source: str = "Guide",
) -> KnowledgeChunk:
    return KnowledgeChunk(
        content=content,
        source=source,
    )


def test_keyword_retriever_defensively_copies_chunks():
    original = [chunk("AI")]
    retriever = KeywordRetriever(original)
    original.append(chunk("AI second"))

    assert retriever.retrieve("AI") == [original[0]]


def test_keyword_retriever_returns_new_empty_lists():
    retriever = KeywordRetriever([chunk("AI")])

    blank = retriever.retrieve("   ")
    limited = retriever.retrieve("AI", limit=0)

    assert blank == []
    assert limited == []
    assert blank is not limited


def test_keyword_retriever_matches_case_insensitive_substrings():
    first = chunk("Attention MODEL")
    second = chunk("unrelated")
    retriever = KeywordRetriever([first, second])

    assert retriever.retrieve("attention model") == [first]


def test_keyword_retriever_removes_duplicate_keywords():
    repeated = chunk("ai ai")
    single = chunk("ai")
    retriever = KeywordRetriever([single, repeated])

    assert retriever.retrieve("AI ai AI") == [
        repeated,
        single,
    ]


def test_keyword_retriever_scores_occurrences_and_orders_descending():
    one = chunk("AI model")
    three = chunk("AI model AI")
    two = chunk("model model")
    retriever = KeywordRetriever([one, three, two])

    assert retriever.retrieve("ai model") == [
        three,
        one,
        two,
    ]


def test_keyword_retriever_preserves_input_order_for_ties():
    first = chunk("AI first")
    second = chunk("AI second")

    assert KeywordRetriever(
        [second, first]
    ).retrieve("AI") == [second, first]


def test_keyword_retriever_does_not_match_source_or_chunk_id():
    source_only = chunk(
        "unrelated content",
        source="AI Guide",
    )
    retriever = KeywordRetriever([source_only])

    assert retriever.retrieve("AI") == []
    assert retriever.retrieve(source_only.chunk_id) == []


def test_keyword_retriever_filters_zero_scores_and_applies_limit():
    first = chunk("AI AI AI")
    second = chunk("AI AI")
    third = chunk("AI")
    unrelated = chunk("nothing")
    retriever = KeywordRetriever(
        [third, unrelated, second, first]
    )

    assert retriever.retrieve("AI", limit=2) == [
        first,
        second,
    ]
