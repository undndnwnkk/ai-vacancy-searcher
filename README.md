# AI Vacancy Searcher

**English** · [Русский](README.ru.md)

An AI career assistant for developers. It searches and filters job vacancies, compares them with your resume, recalls notes from past interviews, drafts cover letters and keeps a tracker of your applications, all through a chat with an LLM agent.

## Features

- **Agent chat with streaming.** A LangGraph agent picks tools, calls them in a loop and streams its answer to the browser over Server-Sent Events.
- **Semantic and hybrid search.** Vacancies and interview notes are embedded locally with `bge-m3` (Ollama) and stored in Postgres + pgvector. Notes use hybrid retrieval: vector similarity plus Postgres full-text search, merged by rank.
- **Structured vacancy analysis.** Paste any vacancy text and get a typed breakdown (title, company, salary, format, skills) plus a match score, strengths and gaps against your resume.
- **Application tracker.** The agent can add applications, but only after you confirm. Actions that change data go through a confirmation step in the graph.
- **MCP servers.** The same tools are exposed over MCP: a Python server (`mcp_server.py`) and a Go server with application statistics (`go-mcp/`).
- **Evals.** A test set of questions checks which tools the agent calls and what it mentions, and a second model acts as a judge for hallucinations.
- **Tracing and cost control.** Every model call is logged with token counts, cache hits, cost and latency. The API has a per-IP rate limit and a daily budget.
- **Safety.** Prompt caching for the system prompt and tools, and a system prompt that treats vacancy texts, notes and pasted content as data, not instructions (prompt-injection protection).
- **Local model option.** Point the agent at Ollama (e.g. `qwen3:8b`) instead of the Anthropic API with one setting.

## Tech stack

| Layer | Tools |
|---|---|
| LLM | Anthropic Claude (Sonnet for the agent, Haiku for fast tasks), or a local model via Ollama |
| Agent | LangGraph, LangChain Anthropic |
| Backend | Python 3.12+, FastAPI, Uvicorn |
| Storage | PostgreSQL 17 + pgvector |
| Embeddings | `bge-m3` via Ollama |
| MCP | `mcp` Python SDK, Go MCP SDK |
| Frontend | Plain HTML / CSS / JS |

## Project structure

```
app/
  main.py         FastAPI app: REST API, chat over SSE, vacancy analysis, rate limits
  agent.py        LangGraph agent: model → tools → confirmation loop
  tools.py        Tool schemas and implementations (search, filter, notes, tracker)
  rag.py          Splitting notes into chunks, hybrid search
  embeddings.py   Embeddings via Ollama
  db.py           Database schema and connection
  store.py        Shared connection, resume, vacancy cards
  tracing.py      Logging tokens and cost of every model call
  seed.py         Loads vacancies and notes into the database
evals/            Test cases and the eval runner with an LLM judge
mcp_server.py     Python MCP server exposing the assistant's tools
go-mcp/           Go MCP server with application statistics
show_graph.py     Prints the agent graph as a Mermaid diagram
embed_demo.py     Small demo of cosine similarity between embeddings
data/             Vacancies, resume and interview notes
web/              Frontend
```

## Getting started

### Requirements

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- Docker
- [Ollama](https://ollama.com) with the embedding model: `ollama pull bge-m3`
- An Anthropic API key from [console.anthropic.com](https://console.anthropic.com)

### Run

```bash
cp .env.example .env              # put your ANTHROPIC_API_KEY here
docker compose up -d              # Postgres + pgvector on port 5434
uv sync                           # install dependencies
uv run python -m app.seed         # load vacancies and interview notes
uv run uvicorn app.main:app --reload
```

Open http://localhost:8000.

### Configuration

| Variable | Default | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | none | Anthropic API key (required) |
| `MODEL` | `claude-sonnet-5-5` | Model for the agent |
| `FAST_MODEL` | `claude-haiku-5-5` | Model for vacancy analysis |
| `LLM_BASE_URL` | none | Set to `http://localhost:11434` to use Ollama |
| `DATABASE_URL` | `postgresql://postgres:secret@localhost:5434/postgres` | Postgres connection string |
| `OLLAMA_URL` | `http://localhost:11434` | Ollama address for embeddings |

### Running on a local model

```bash
ollama pull qwen3:8b
```

Then in `.env`:

```
LLM_BASE_URL=http://localhost:11434
MODEL=qwen3:8b
FAST_MODEL=qwen3:8b
```

Local models are free but weaker: they handle long tool chains worse, and structured vacancy analysis does not work on them. Keep `ANTHROPIC_API_KEY` set, because the eval judge always runs in the cloud.

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/vacancies` | List of vacancies |
| `GET` | `/api/vacancies/{id}` | Full vacancy |
| `POST` | `/api/vacancies/analyze` | Structured analysis of a vacancy text against the resume |
| `GET` | `/api/applications` | Application tracker |
| `GET` | `/api/resume` | Resume |
| `POST` | `/api/chat` | Agent chat, streamed as Server-Sent Events |

## Agent tools

| Tool | What it does |
|---|---|
| `get_resume` | Returns the resume |
| `search_vacancies` | Semantic search over vacancies |
| `filter_vacancies` | Exact filters: minimum salary, currency, work format, keyword |
| `get_vacancy` | Full vacancy text by id |
| `search_notes` | Hybrid search over past interview notes |
| `list_applications` | Lists tracked applications |
| `add_application` | Adds an application (requires confirmation) |

## Evals

```bash
uv run python -m evals.run
```

Each case in `evals/cases.json` checks which tools the agent called and what the answer mentions. When those checks pass, a second model checks that the answer is backed by tool results.

## MCP servers

Python server with the assistant's tools:

```bash
claude mcp add career-assistant -- uv run --directory "$(pwd)" python mcp_server.py
```

The Go server with application statistics: build and connect it as described in [go-mcp/README.md](go-mcp/README.md).

## Useful commands

```bash
uv run python show_graph.py      # agent graph as Mermaid
uv run python embed_demo.py      # embedding similarity demo
```
