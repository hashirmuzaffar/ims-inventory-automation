# app/services/llm.py
import pandas as pd
from typing import List, Dict, Tuple, Optional
from datetime import datetime

from langchain_openai import ChatOpenAI
from langchain_community.document_loaders import CSVLoader
from langchain_core.prompts import ChatPromptTemplate
from langchain.chains.combine_documents import create_stuff_documents_chain

# NEW imports for modern LangChain
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings

from app.config import get_settings

settings = get_settings()

# Global objects (built once on startup)
vector_store: Optional[FAISS] = None
document_chain = None

# ---------------------------------------------------------------------------
# Build product knowledge base from Google Sheets (products sheet -> CSV)
# ---------------------------------------------------------------------------

def google_sheet_to_csv(document_id: str, sheet_name: str, local_path: str) -> None:
    export_link = f"https://docs.google.com/spreadsheets/d/{document_id}/gviz/tq?tqx=out:csv&sheet={sheet_name}"
    df = pd.read_csv(export_link)
    df.to_csv(local_path, index=False)

def build_product_vector_store() -> FAISS:
    global vector_store, document_chain

    # Download products sheet to CSV
    local_file_path = "./products.csv"
    google_sheet_to_csv(settings.INVENTORY_DOC_ID, settings.INVENTORY_SHEET_NAME, local_file_path)

    loader = CSVLoader(file_path=local_file_path)
    data = loader.load()

    # Split text into chunks (similar to your RecursiveCharacterTextSplitter usage)
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        add_start_index=True
    )
    docs = text_splitter.split_documents(data)

    # Build FAISS index
    embeddings = OpenAIEmbeddings(
        api_key=settings.OPENAI_API_KEY
    )
    vector_store = FAISS.from_documents(docs, embeddings)

    # Build LLM and prompt template (similar to your `prompt` + `create_stuff_documents_chain`)
    llm = ChatOpenAI(
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL or None,
        model=settings.LLM_MODEL_NAME,
        temperature=0.2,
    )

    prompt = ChatPromptTemplate.from_template(
        """You are a helpful customer service assistant for an inventory system called DataDoughnuts.
Use only the provided product catalog context to answer the question. If you are not sure, say you are not sure and do NOT invent new products.

<context>
{context}
</context>

Question: {input}

Provide a clear, concise answer suitable to send in an email."""
    )

    document_chain = create_stuff_documents_chain(llm, prompt)
    return vector_store


def get_vector_store() -> FAISS:
    global vector_store
    if vector_store is None:
        vector_store = build_product_vector_store()
    return vector_store


def answer_product_inquiry(question_text: str) -> str:
    """
    Given a customer question about products, use retrieval + LLM to answer.
    Mirrors your LangChain + FAISS pipeline.
    """
    vs = get_vector_store()
    retriever = vs.as_retriever()

    # Retrieve relevant product docs
    docs = retriever.invoke(question_text)

    global document_chain
    if document_chain is None:
        build_product_vector_store()

    response = document_chain.invoke({"input": question_text, "context": docs})
    # LangChain returns pure string by default here (StrOutputParser inside)
    return response


# ---------------------------------------------------------------------------
# Email classification and simplification (adapted from your notebook)
# ---------------------------------------------------------------------------

def classify_email(email_id: str, subject: str, message: str) -> Tuple[str, str]:
    """
    Classify an email as 'Order Request', 'Product Inquiry', or 'Other'
    using an LLM (similar to your classify_email() logic).
    """
    llm = ChatOpenAI(
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL or None,
        model=settings.LLM_MODEL_NAME,
        temperature=0.0,
    )

    system_msg = (
        "You are an assistant that classifies customer emails into three categories: "
        "'Order Request', 'Product Inquiry', or 'Other'. "
        "Return ONLY one of these exact labels."
    )
    user_msg = f"Subject: {subject}\n\nMessage: {message}"

    resp = llm.invoke(
        [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg},
        ]
    )
    label = resp.content.strip()
    # basic sanitization
    if "order" in label.lower():
        label = "Order Request"
    elif "inquiry" in label.lower() or "question" in label.lower():
        label = "Product Inquiry"
    elif label not in ["Order Request", "Product Inquiry", "Other"]:
        label = "Other"

    return email_id, label


def generate_auto_reply(category: str, subject: str, body: str, answer_text: Optional[str] = None) -> str:
    """
    Generate an auto-reply email body based on category and (optionally)
    the answer from product inquiry retrieval.
    Roughly mirrors your GPT-based email generation.
    """
    llm = ChatOpenAI(
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL or None,
        model=settings.LLM_MODEL_NAME,
        temperature=0.3,
    )

    if category == "Product Inquiry":
        base_prompt = (
            "The customer asked a question about products.\n"
            f"Subject: {subject}\n\n"
            f"Original message:\n{body}\n\n"
            f"Internal answer from product catalog:\n{answer_text or ''}\n\n"
            "Write a friendly, concise email reply to the customer using that internal answer. "
            "Do not mention that an AI or internal tool was used."
        )
    elif category == "Order Request":
        base_prompt = (
            "The customer appears to be placing or inquiring about an order.\n"
            f"Subject: {subject}\n\nMessage:\n{body}\n\n"
            "Write a polite email reply acknowledging the request and letting them know "
            "that their order details have been received and will be processed. "
            "Do not fabricate order details; keep it generic if necessary."
        )
    else:
        base_prompt = (
            "The customer sent a general email.\n"
            f"Subject: {subject}\n\nMessage:\n{body}\n\n"
            "Write a short, polite reply acknowledging the email and letting them know "
            "someone will follow up if needed."
        )

    resp = llm.invoke([{"role": "user", "content": base_prompt}])
    return resp.content.strip()