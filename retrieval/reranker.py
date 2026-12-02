
import re




def get_question_intent(question: str) -> str:
    """Identify hotel question types using specific clues first."""
    question = question.lower()

    if re.search(r"\bcheck[\s-]?out\b", question):
        return "checkout"

    if re.search(r"\bcheck[\s-]?in\b", question):
        return "checkin"

    # Specific time-related terms take priority.
    if re.search(
        r"\b(opening hours|business hours|operating hours|"
        r"serving hours|opening times|schedule|timetable)\b",
        question,
    ):
        return "time"

    if re.search(r"\b(when|what time)\b", question):
        return "time"

    if re.search(r"\bwhere\b", question):
        return "location"

    return "general"





def rerank_chunks(question: str, chunks: list[dict]) -> list[dict]:
    """Rerank retrieved candidates using question-specific clues."""
    intent = get_question_intent(question)
    reranked = []

    for rank, chunk in enumerate(chunks, start=1):
        # Ignore repeated document headings when scoring.
        body = chunk["content"].split("\n", 1)[-1].lower()

        # Preserve the order supplied by the retriever
        # unless a relevant intent-based match is found.
        score = 1.0 / rank

        if intent == "checkin":
            if re.search(r"\bcheck[\s-]?in\b", body):
                score += 2.0

        elif intent == "checkout":
            if re.search(r"\bcheck[\s-]?out\b", body):
                score += 2.0

        elif intent == "location":
            if re.search(
                r"\b(restaurant|lobby|floor|parking lot|"
                r"reception|front desk)\b",
                body,
            ):
                score += 2.0

        elif intent == "time":
            if re.search(
                r"\b\d{1,2}:\d{2}\s*(am|pm)\b",
                body,
                flags=re.IGNORECASE,
            ):
                score += 2.0

        reranked.append({
            **chunk,
            "rerank_score": score,
        })

    return sorted(
        reranked,
        key=lambda chunk: -chunk["rerank_score"],
    )

