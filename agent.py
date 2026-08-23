import os
import json
from anthropic import Anthropic
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from duckduckgo_search import DDGS
from dotenv import load_dotenv

load_dotenv()

client = Anthropic()

# --- Load vector store ---
def get_embeddings():
    return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

def load_vectorstore():
    if not os.path.exists("./chroma_db"):
        print("No knowledge base found. Run loader.py first.")
        return None
    return Chroma(
        persist_directory="./chroma_db",
        embedding_function=get_embeddings()
    )

# --- Tool functions ---
def search_knowledge_base(question):
    vectorstore = load_vectorstore()
    if not vectorstore:
        return "Knowledge base not available."
    results = vectorstore.similarity_search(question, k=5)
    chunks = "\n\n".join([doc.page_content for doc in results])
    return chunks if chunks else "No relevant information found in knowledge base."

def search_web(query):
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=5))
        if not results:
            return "No web results found."
        formatted = ""
        for r in results:
            formatted += f"Title: {r['title']}\n"
            formatted += f"Summary: {r['body']}\n\n"
        return formatted
    except Exception as e:
        return f"Web search failed: {str(e)}"

# --- Tool definitions for Claude ---
tools = [
    {
        "name": "search_knowledge_base",
        "description": "Search the internal SuccessFactors release notes knowledge base. Use this for questions about specific release note changes, new features, or configuration updates from uploaded documents.",
        "input_schema": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "The question to search for in the knowledge base"
                }
            },
            "required": ["question"]
        }
    },
    {
        "name": "search_web",
        "description": "Search the web for current information about SAP SuccessFactors. Use this for general SF knowledge, SAP roadmap, Joule AI features, or anything not likely to be in the internal release notes.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query to look up on the web"
                }
            },
            "required": ["query"]
        }
    }
]

# --- Agent loop ---
def run_agent(user_question):
    print(f"\nQuestion: {user_question}")
    print("-" * 40)

    messages = [{"role": "user", "content": user_question}]

    while True:
        response = client.messages.create(
            model="claude-opus-5",
            max_tokens=2000,
            temperature=0.2,
            system="""You are an expert SAP SuccessFactors consultant with 10 years 
            of experience in HR technology implementations across APAC. 
            
            You have access to two tools:
            1. search_knowledge_base — for questions about internal release notes
            2. search_web — for general SF knowledge or current SAP information
            
            Always use the most appropriate tool before answering. 
            If the question needs both internal and external information, use both tools.
            Provide structured, professional answers suitable for enterprise IT teams.""",
            tools=tools,
            messages=messages
        )

        # Check if agent wants to use a tool
        if response.stop_reason == "tool_use":
            # Process each tool call
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    tool_name = block.name
                    tool_input = block.input

                    print(f"Agent using tool: {tool_name}")

                    # Execute the tool
                    if tool_name == "search_knowledge_base":
                        result = search_knowledge_base(tool_input["question"])
                    elif tool_name == "search_web":
                        result = search_web(tool_input["query"])
                    else:
                        result = "Unknown tool."

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    })

            # Add assistant response and tool results to messages
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

        # Agent is done — return final answer
        elif response.stop_reason == "end_turn":
            final_answer = ""
            for block in response.content:
                if hasattr(block, "text"):
                    final_answer += block.text
            print(f"\nAnswer:\n{final_answer}")
            return final_answer

        else:
            print("Unexpected stop reason:", response.stop_reason)
            break

# --- Main program ---
if __name__ == "__main__":
    print("=== SF Assistant Agent ===")
    print("Type your question or 'exit' to quit.\n")

    while True:
        question = input("Question: ")
        if question.lower() == "exit":
            break
        run_agent(question)
        print("\n" + "=" * 40 + "\n")