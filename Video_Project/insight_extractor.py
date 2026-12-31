import re

from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_core.prompts import ChatPromptTemplate


SYSTEM = """Label ONE sentence from a customer interview.

Categories:
- pain_point: a dislike, doubt or discomfort
- feature_request: asks for something new or an improvement
- bug: something is broken or not working
- positive_feedback: praise
- none: greeting, question, filler, description or general verdict
If a sentence has both praise and a complaint or request, label the complaint or request.

Severity:
- high: user cannot use the product, or an actual risk to data, money or safety
- medium: usable, but causes real trouble
- low: minor suggestion

Examples:
"The screen is bright, but the battery drains fast." -> pain_point
"I wish it had a dark mode." -> feature_request
"Security should be a priority." -> feature_request
"Overall it has good potential." -> none
"Thanks, that's all from me." -> none
"There are a few things that could be improved." -> none
"That's my feedback." -> none

The previous sentence is only for understanding words like "it".
Label and summarise ONLY the "Sentence to label". Write the insight as one short sentence."""


def get_llm():
    return ChatOllama(model="llama3.2:3b", temperature=0, num_ctx=4096)


def get_insight_prompt():
    return ChatPromptTemplate.from_messages([
        ("system", SYSTEM),
        ("human", "Previous: {previous}\nSentence to label: {sentence}"),
    ])


def get_insight_schema():
    return {
        "title": "Label",
        "type": "object",
        "properties": {
            "category": {"type": "string", "enum": [
                "pain_point", "feature_request", "bug", "positive_feedback", "none"]},
            "insight": {"type": "string"},
            "severity": {"type": "string", "enum": ["low", "medium", "high"]},
        },
        "required": ["category", "insight", "severity"],
    }


def create_extraction_chain():
    llm = get_llm().with_structured_output(
        get_insight_schema(), method="json_schema")
    return get_insight_prompt() | llm


def split_sentences(transcript):
    parts = re.split(r"(?<=[.?!])\s+", transcript)
    return [p.strip() for p in parts if p.strip()]


def timed_sentences(segments):
    sentences = []
    for segment in segments:
        for sentence in split_sentences(segment["text"]):
            sentences.append({
                "text": sentence,
                "start": segment.get("start"),
                "end": segment.get("end"),
                "precision": segment.get("precision", "segment"),
            })
    return sentences


def extract_insights(transcript, segments=None):
    chain = create_extraction_chain()
    sentence_items = timed_sentences(segments or [])
    if not sentence_items:
        sentence_items = [
            {"text": sentence}
            for sentence in split_sentences(transcript)
        ]
    results = []

    for i, item in enumerate(sentence_items):
        sentence = item["text"]
        previous = sentence_items[i - 1]["text"] if i > 0 else ""
        try:
            output = chain.invoke({"previous": previous, "sentence": sentence})
            if not isinstance(output, dict):
                raise TypeError("Expected dict")
            if output["category"] != "none":
                if output["category"] == "positive_feedback":
                    output["severity"] = None
                result = {**output, "evidence": sentence}
                if item.get("start") is not None and item.get("end") is not None:
                    result.update({
                        "evidence_start": item["start"],
                        "evidence_end": item["end"],
                        "evidence_precision": item["precision"],
                    })
                results.append(result)
        except Exception as e:
            print(f"Sentence {i + 1} failed: {e}")

    return {"insights": results}


def normalize(text):
    text = re.sub(r"[^\w\s]", "", text.lower())
    return " ".join(text.split())


def verify_evidence(insights, transcript):
    clean_transcript = f" {normalize(transcript)} "
    verified, rejected = [], []

    for item in insights:
        quote = normalize(item["evidence"])
        if quote and f" {quote} " in clean_transcript:
            verified.append(item)
        else:
            rejected.append(item)

    return verified, rejected


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (sum(x * x for x in a) ** 0.5 * sum(y * y for y in b) ** 0.5)


def remove_duplicates(insights, threshold=0.8):
    if not insights:
        return []

    embeddings = OllamaEmbeddings(model="nomic-embed-text")
    vectors = embeddings.embed_documents(
        [item["insight"] for item in insights])
    kept = []

    for i, item in enumerate(insights):
        is_duplicate = False
        for j in kept:
            score = cosine(vectors[i], vectors[j])
            if item["category"] == insights[j]["category"] and score >= threshold:
                print(f"Duplicate ({score:.2f}): {item['insight']}")
                is_duplicate = True
                break
        if not is_duplicate:
            kept.append(i)

    return [insights[i] for i in kept]
