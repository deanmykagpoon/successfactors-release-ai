import streamlit as st
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from anthropic import Anthropic
from dotenv import load_dotenv
import os

load_dotenv()

client = Anthropic()

def get_embeddings():
    return HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2"
    )

def load_vectorstore():
    if not os.path.exists("./chroma_db"):
        return None
    vectorstore = Chroma(
        persist_directory="./chroma_db",
        embedding_function=get_embeddings()
    )
    return vectorstore

def retrieve_relevant_chunks(question, vectorstore, num_chunks=5):
    results = vectorstore.similarity_search(question, k=num_chunks)
    chunks = "\n\n".join([doc.page_content for doc in results])
    return chunks

def answer_question(question, vectorstore, chat_history):
    relevant_chunks = retrieve_relevant_chunks(question, vectorstore)

    prompt = f"""
    You are an expert SAP SuccessFactors consultant with 10 years of experience
    in HR technology implementations across APAC.

    Answer the question below using only the context provided from the
    SuccessFactors release notes. If the answer is not in the context,
    say "I could not find information about this in the release notes."

    CONTEXT FROM RELEASE NOTES:
    {relevant_chunks}

    QUESTION:
    {question}
    """

    messages = []
    for entry in chat_history:
        messages.append({"role": "user", "content": entry["question"]})
        messages.append({"role": "assistant", "content": entry["answer"]})
    messages.append({"role": "user", "content": prompt})

    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=2000,
        temperature=0.2,
        system="You are an expert SAP SuccessFactors consultant. Always respond in a structured, professional format suitable for enterprise IT teams.",
        messages=messages
    )

    return response.content[0].text

# --- Streamlit UI ---
st.set_page_config(page_title="SF Knowledge Base", page_icon="🧠")

st.title("🧠 SuccessFactors Release Notes Knowledge Base")
st.write("Ask questions about your SuccessFactors release notes.")

# Load vectorstore once per session
if "vectorstore" not in st.session_state:
    st.session_state.vectorstore = load_vectorstore()

# Initialize chat history
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Show status of knowledge base
if st.session_state.vectorstore is None:
    st.warning("No knowledge base found. Please load your PDFs first.")
    st.info("Run this command in your terminal to load your release notes PDFs:")
    st.code("python3 loader.py")
else:
    st.success("Knowledge base loaded and ready.")

    # Display chat history
    for entry in st.session_state.chat_history:
        with st.chat_message("user"):
            st.write(entry["question"])
        with st.chat_message("assistant"):
            st.write(entry["answer"])

    # Chat input
    question = st.chat_input("Ask a question about your release notes...")

    if question:
        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):
            with st.spinner("Searching release notes..."):
                answer = answer_question(
                    question,
                    st.session_state.vectorstore,
                    st.session_state.chat_history
                )
            st.write(answer)

        # Save to chat history
        st.session_state.chat_history.append({
            "question": question,
            "answer": answer
        })

    # Clear chat button
    if st.session_state.chat_history:
        if st.button("Clear Chat"):
            st.session_state.chat_history = []
            st.rerun()