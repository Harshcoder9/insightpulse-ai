# Project Context: InsightPulse – AI Customer Intelligence Platform

I am building a project called **InsightPulse**, an AI-powered, industry-agnostic Customer Intelligence Platform.

## 1. Project Objective

InsightPulse analyzes customer conversations and feedback to help companies understand:

- Customer pain points
- Feature requests
- Product bugs and technical issues
- User frustrations
- Unmet needs
- Positive feedback
- Recurring problems across multiple interviews

The goal is to convert unstructured customer feedback into actionable product intelligence.

The platform should eventually support audio/video interviews, support conversations, app reviews, surveys, and other feedback sources.

## 2. Current Technology Stack

- Python
- LangChain
- Ollama
- Llama 3.2 3B (primary LLM)
- Whisper / Sarvam for transcription
- ChromaDB for vector storage
- nomic-embed-text for embeddings
- Streamlit (current UI)
- MySQL (planned structured database)

**Important:** Llama 3.2 3B is currently running on my NVIDIA RTX 3050 GPU. Mistral was previously running on CPU and was slower. We have decided to use Llama for now.

Do not suggest changing the embedding model unless there is a specific technical reason. We currently use nomic-embed-text.

## 3. Current Processing Pipeline

Audio/Video Input
→ Audio Conversion
→ Audio Chunking
→ Transcription
→ Summary Generation
→ Action Item Extraction
→ Key Decision Extraction
→ Open Question Extraction
→ Customer Insight Extraction
→ Vector Store / RAG

## 4. Current Task: Improve Insight Extraction

We are currently working on `insight_extractor.py`.

The file uses:

- `ChatOllama`
- `ChatPromptTemplate`
- Llama 3.2 3B
- Python JSON parsing

The current extraction function analyzes a customer interview transcript and returns structured insights.

Each insight contains:

- `category`
- `insight`
- `evidence`
- `severity`
- `sentiment`
- `recommendation`
- `expected_impact`

Example output:

```json
{
  "insights": [
    {
      "category": "pain_point",
      "insight": "Lack of flexibility in tracking workouts",
      "evidence": "I don't know which days I'm going to do it, but I just want to be able to track four workouts a week",
      "severity": "medium",
      "sentiment": "negative",
      "recommendation": "Allow users to track workouts without specifying days",
      "expected_impact": "Improved user experience"
    }
  ]
}
```

## 5. Problems We Have Identified

During testing with AI-moderated customer interview recordings, we noticed:

1. The model sometimes generates generic recommendations.
2. It can mistake a customer's feature request for a confirmed company decision.
3. It sometimes treats competitor or product references as separate feature requests.
4. It may generate unnecessary insights from ordinary conversation.
5. Expected business impact can be exaggerated.
6. Speaker roles can sometimes be confused (interviewer vs customer).
7. Some extracted insights may overlap or duplicate each other.

Example:

Customer says:
"I want to track four workouts per week, regardless of which day I exercise."

Correct interpretation:
A feature request for flexible weekly workout tracking.

Customer also says:
"Habitat Accountability does this pretty well."

This should be treated as a product reference or comparison, not automatically as a separate feature request.

## 6. Your Role

Act as a senior AI/ML engineer and LLM application architect reviewing this project.

I want you to:

1. Review my current insight extraction prompt.
2. Identify weaknesses specifically for a small 3B parameter model.
3. Suggest improvements to make extraction more accurate and consistent.
4. Recommend an appropriate insight category structure.
5. Explain how to prevent hallucinations and duplicate insights.
6. Suggest how to distinguish interviewer statements from customer statements.
7. Evaluate whether severity, sentiment, recommendation, and expected impact are appropriate fields.
8. Suggest a reliable JSON output structure.
9. Recommend practical evaluation methods to compare extraction quality across multiple recordings.

## 7. Important Working Instructions

- Do not redesign the entire project.
- Do not suggest unnecessary technologies or complicated architectures.
- Do not recommend replacing Llama 3.2 3B or nomic-embed-text without strong justification.
- Do not assume that every customer statement represents an actionable insight.
- Do not confuse customer suggestions with company decisions.
- Do not invent evidence, business impact, or customer intentions.
- Keep the solution practical for a student building an MVP.
- Explain the reasoning behind every major recommendation.
- Prefer incremental improvements over a complete rewrite.

**First, analyze the current approach and tell me what should be improved. Do not immediately generate the entire implementation.**

I will share my actual `insight_extractor.py` code and prompt next. Review that exact code before suggesting modifications.