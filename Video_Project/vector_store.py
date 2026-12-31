from langchain_community.vectorstores import Chroma
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from .ollama_config import get_ollama_num_gpu

CHROMA_DIR = "vector_db"
COLLECTION_NAME = "meeting_transcript"
EMBEDDING_MODEL = "nomic-embed-text"


def get_embeddings():
    return OllamaEmbeddings(
        model=EMBEDDING_MODEL
    )


def build_vector_store(
    transcript: str,
    company_id: str,
    interview_id: str
) -> Chroma:
    print("Building vector Store")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=100
    )
    chunks = splitter.split_text(transcript)

    ids = [
        f"{company_id}_{interview_id}_CHUNK_{i}"
        for i in range(len(chunks))
    ]

    docs = [
        Document(
            page_content=chunk,
            metadata={
                "company_id": company_id,
                "interview_id": interview_id,
                "chunk_idx": i
            }
        )
        for i, chunk in enumerate(chunks)
    ]

    embeddings = get_embeddings()

    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR,
    )

    # Get existing chunks for this interview
    existing_data = vector_store.get(
        where={
            "$and": [
                {"company_id": company_id},
                {"interview_id": interview_id}
            ]
        }
    )

    # Delete only existing chunks of this interview
    if existing_data["ids"]:
        vector_store.delete(
            ids=existing_data["ids"]
        )

    # Insert updated chunks
    vector_store.add_documents(
        documents=docs,
        ids=ids
    )

    return vector_store


def load_vector_store() -> Chroma:
    embeddings = get_embeddings()
    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR
    )

    return vector_store


def get_retriever(
    vector_store: Chroma,
    company_id: str,
    k: int = 4,
    interview_id: str | None = None,
):
    metadata_filter = {"company_id": company_id}
    if interview_id is not None:
        metadata_filter = {
            "$and": [
                {"company_id": company_id},
                {"interview_id": interview_id},
            ]
        }
    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={
            "k": k,
            "filter": metadata_filter,
        }
    )
