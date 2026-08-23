import os
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from dotenv import load_dotenv

load_dotenv()

def get_embeddings():
    return HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2"
    )

def load_pdfs_to_vectorstore(pdf_folder):
    print(f"Loading PDFs from: {pdf_folder}")

    # Step 1 - Load all PDFs from folder
    documents = []
    for filename in os.listdir(pdf_folder):
        if filename.endswith(".pdf"):
            filepath = os.path.join(pdf_folder, filename)
            print(f"Loading: {filename}")
            loader = PyPDFLoader(filepath)
            documents.extend(loader.load())

    if not documents:
        print("No PDFs found in folder.")
        return None

    print(f"Loaded {len(documents)} pages total.")

    # Step 2 - Split into chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )
    chunks = splitter.split_documents(documents)
    print(f"Split into {len(chunks)} chunks.")

    # Step 3 - Store in ChromaDB
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        persist_directory="./chroma_db"
    )

    print(f"Stored in ChromaDB successfully.")
    return vectorstore

if __name__ == "__main__":
    load_pdfs_to_vectorstore("./release_notes")