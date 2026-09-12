# SuccessFactors Release AI

Three AI tools that turn SAP SuccessFactors release notes into answers.

![Structured module-by-module analysis](Thumbnail/analysis-output.jpg)

---

## The problem

SAP ships SuccessFactors release notes twice a year. Each release runs to dozens of pages spanning every module — Employee Central, Recruiting, Onboarding, Learning, Compensation, Platform, and more.

Somebody on the HR technology team has to read all of it and work out three things:

1. What actually changed
2. Which of those changes touch *our* configuration
3. What we need to do before the release lands in production

In practice this is a manual read-through, repeated every six months, by the people who can least afford the time. Findings live in one person's notes. Six months later, when someone asks "when did that Recruiting change come in?", the answer is another manual search.

This project attacks that problem three different ways.

---

## The three tools

Each tool solves the same problem with a different architecture. They are deliberately separate — the point is that different questions call for different approaches.

### 1. Release Notes Summariser — `app.py`

Upload a release notes PDF, get a structured module-by-module summary: what changed, why it matters, and what action the implementation team needs to take. Ends with a CRITICAL CHANGES section and a prioritised recommended-actions list. Downloadable as a text file.

**Use it when:** a new release drops and you need the whole picture fast.

**How it works:** extracts the PDF text, sends it to Claude in a single call with a structured prompt scoped to SuccessFactors modules.

### 2. Release Notes Knowledge Base — `rag_app.py` (and `query.py` for terminal)

A chat interface over your release notes. Ask questions in plain language and get answers grounded in the source documents. If the answer is not in the notes, it says so rather than guessing.

**Use it when:** you have a specific question and don't want to re-read anything.

**How it works:** Retrieval Augmented Generation. Release notes are chunked, embedded locally, and stored in a vector database. Each question retrieves the most relevant passages, and only those passages are sent to Claude as context. Conversation history is preserved across turns.

### 3. SuccessFactors Assistant Agent — `agent.py`

A terminal agent that decides for itself where to look. It has two tools: the internal release notes knowledge base, and web search. Ask it something and it chooses which to use — or uses both.

**Use it when:** the question spans internal release notes *and* general SAP knowledge, such as roadmap or product direction.

**How it works:** tool-calling agent loop. Claude is given both tool definitions and selects the appropriate one, executes it, and reasons over the result before answering.

---

## Why three tools instead of one

The progression is the point:

| Tool | Pattern | Best for |
|---|---|---|
| Summariser | Single structured prompt | Comprehensive first-pass coverage |
| Knowledge Base | Retrieval Augmented Generation | Grounded answers to specific questions |
| Agent | Tool-calling loop | Questions needing more than one source |

Knowing which pattern fits which problem matters more than any single implementation.

---

## Model selection

Model choice is per-task rather than uniform:

- **Summariser, Knowledge Base** — Claude Sonnet. These are extraction, structuring, and retrieval-grounded answering. The quality ceiling on RAG is set by retrieval, not by model strength.
- **Agent** — Claude Opus. The agent loop involves genuine multi-step decisions — which tool, one or both, is the result sufficient — where stronger instruction-following pays off.

Embeddings run locally via a HuggingFace sentence-transformer model, so document content is only sent to the API at query time, and only the retrieved passages.

---

## Stack

| Layer | Choice |
|---|---|
| LLM | Anthropic Claude API |
| UI | Streamlit |
| PDF extraction | pypdf |
| RAG framework | LangChain |
| Vector store | ChromaDB (local, persisted to disk) |
| Embeddings | HuggingFace all-MiniLM-L6-v2 (local) |
| Web search | DuckDuckGo |

---

## Running it

Requires Python 3.12 and an Anthropic API key.

```bash
git clone https://github.com/deanmykagpoon/successfactors-release-ai.git
cd successfactors-release-ai

python3 -m venv venv
source venv/bin/activate
pip3 install -r requirements.txt
```

Create a `.env` file in the project root:

```
ANTHROPIC_API_KEY=your_key_here
```

**Release Notes Summariser** — upload a PDF through the browser:

```bash
streamlit run app.py
```

Or use the launcher, which activates the venv for you:

```bash
./run.sh
```

**Knowledge Base** — load your documents first, then start the chat:

```bash
mkdir -p release_notes
# place your release notes PDFs in release_notes/
python3 loader.py
streamlit run rag_app.py
```

Terminal version of the same thing:

```bash
python3 query.py
```

**Agent** — requires the knowledge base to be loaded first:

```bash
python3 agent.py
```

---

## A note on the release notes themselves

No SAP release notes are included in this repository. The source documents are SAP's copyrighted material and are not redistributed here. Supply your own PDFs in `release_notes/` and run `loader.py` to build the knowledge base.

The generated vector store is also excluded — it is rebuilt from your own documents.

---

## Scope and limitations

- The Summariser sends the full extracted document in a single call. A typical half-year release notes PDF extracts to roughly 18,000 tokens, comfortably within the context window. Substantially larger documents would need a chunking step.
- Knowledge base answers are only as good as retrieval. If a relevant passage is not retrieved, the tool reports that it could not find the information rather than inferring an answer — a deliberate choice.
- PDF extraction requires text-based PDFs. Scanned image PDFs are not supported.
- The agent runs in the terminal only; there is no web interface for it.

---

## Source material

This tool analyses publicly available SAP SuccessFactors release notes, published by SAP in the [What's New Viewer](https://help.sap.com/whats-new/). The sample output shown above is illustrative only — always refer to the What's New Viewer as the authoritative source. No SAP documents are redistributed in this repository; you supply your own downloaded release notes as input.

SAP and SuccessFactors are trademarks of SAP SE. This project is independent and not affiliated with or endorsed by SAP.

---

## Author

Built by Dean Agpoon — Associate Director, Solution Architect, HR Technology, with two decades across SAP SuccessFactors, PeopleSoft, and Taleo.

This is a personal project, built independently of any employer.
