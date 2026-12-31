import json
from dotenv import load_dotenv
load_dotenv()
from Video_Project.extractor import extract_action_items, extract_key_descisions, extract_questions
from Video_Project.rag_engine import build_rag_chain, ask_questions
from Video_Project.summarizer import summarize, generate_title
from Video_Project.transcriber import transcribe_all_detailed
from Video_Project.audio import process_input
from Video_Project.insight_extractor import extract_insights, verify_evidence, remove_duplicates
from Video_Project.db import create_tables,save_insights


def run_pipeline(
        source: str,
        company_id: str,
        interview_id: str,
        language: str = "english",
        recording_path: str | None = None) -> dict:
    print("Starting InsightPulse")

    chunks = process_input(source)

    transcription = transcribe_all_detailed(chunks, language)
    transcript = transcription["text"]
    segments = transcription.get("segments", [])
    insights = extract_insights(transcript, segments)
    verified, rejected = verify_evidence(insights["insights"], transcript)
    verified = remove_duplicates(verified)
    create_tables()
    save_insights(
        company_id, interview_id, transcript, verified, language, recording_path
    )
    print(f"raw transcription (first 300 characters ) {transcript[:300]}")

    title = generate_title(transcript)

    summary = summarize(transcript)

    rag_chain = build_rag_chain(transcript, company_id, interview_id)

    return {
        "title": title,
        "transcript": transcript,
        "summary": summary,
        "rag_chain": rag_chain,
        "insights": verified,
        "rejected": rejected
    }


if __name__ == "__main__":
    # CLI entry point
    source = input("Enter YouTube URL or local file path: ").strip('"')
    language = input("Language (english/hinglish): ").strip() or "english"
    company_id = input("enter the company_id: ").strip()
    interview_id = input("enter the interview_id: ").strip()

    result = run_pipeline(source, company_id, interview_id, language)

    print("\n" + "=" * 60)
    print(f"Title: {result['title']}")
    print(f"\nSummary:\n{result['summary']}")
    print(f"\nInsights:\n{json.dumps(result['insights'], indent=4)}")
    print(f"\nRejected:\n{json.dumps(result['rejected'], indent=4)}")
    print("=" * 60)

    # Phase 2 — Chat with your meeting via RAG
    print("\n💬 Chat with your meeting (type 'exit' to quit)\n")
    rag_chain = result["rag_chain"]
    while True:
        question = input("You: ").strip()
        if question.lower() in ["exit", "quit", "q"]:
            print("Goodbye!")
            break
        if not question:
            continue
        answer = ask_questions(rag_chain, question)
        print(f"\nAssistant: {answer}\n")
