from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

client = Anthropic()

def get_embeddings():
    return HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2"
    )

def load_vectorstore():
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

if __name__ == "__main__":
    print("Loading knowledge base...")
    vectorstore = load_vectorstore()
    print("Ready. Type your question or 'exit' to quit.\n")

    while True:
        question = input("Question: ")
        if question.lower() == "exit":
            break
        print("\nSearching release notes...\n")
        answer = answer_question(question, vectorstore, [])
        print(f"Answer:\n{answer}\n")
        print("-" * 40 + "\n")