from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough, RunnableLambda
from langchain_text_splitters import RecursiveCharacterTextSplitter
import os


def get_llm():
    return ChatOllama(model="llama3.2:3b",temperature=0)


def split_transcript(transcript: str) -> list[str]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=3000,
        chunk_overlap=200
    )
    return splitter.split_text(transcript)


def summarize(transcript: str) -> str:
    llm = get_llm()
    map_prompt = ChatPromptTemplate.from_messages(
        [
            ("system",
             "Summarize this portion of a customer interview. The interviewer (Amy) is an AI researcher; "
             "the other person is the customer. Report only what the customer said. "
             "Copy product names exactly as written."
             "Never add product names or model numbers that are not in the text."),
            ("human", "{text}")
        ]
    )

    map_chain = map_prompt | llm | StrOutputParser()
    chunks = split_transcript(transcript)
    chunk_summaries = [map_chain.invoke({"text": chunk}) for chunk in chunks]

    combined = "\n\n".join(chunk_summaries)

    combined_prompt = ChatPromptTemplate.from_messages(
        [
            ("system",
             "Combine these partial summaries of a customer interview into 3 to 5 bullet points. "
             "Call the person 'the customer'. Do not add recommendations or action items. "
             "Copy product names exactly as written."
             "Never add product names or model numbers that are not in the text."),
            ("human", "{text}")
        ]
    )

    combined_chain = (
        RunnablePassthrough() | RunnableLambda(
            lambda x: {"text": x}) | combined_prompt | llm | StrOutputParser()
    )
    return combined_chain.invoke(combined)


def generate_title(transcript: str) -> str:
    llm = get_llm()

    title_chain = (
        RunnablePassthrough() | RunnableLambda(lambda x: {"text": x}) |
        ChatPromptTemplate.from_messages([
            (
                "system",
                "Based on the meeting transcript, generate a short professional meeting title "
                "(max 8 words). Only return the title, nothing else.",
            ),
            ("human", "{text}"),
        ]) | llm | StrOutputParser()
    )

    return title_chain.invoke(transcript[:2000])
