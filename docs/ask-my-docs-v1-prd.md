# Ask My Docs V1 PRD

## 1. Summary

Ask My Docs v1 is a local, single-user question-answering system for technical documents. It ingests text-based PDFs, Markdown, HTML exports, and plain text files, then answers user questions only when the answer is supported by retrieved passages from those documents.

The system uses hybrid retrieval with SQLite FTS5 lexical search, Chroma vector search, Reciprocal Rank Fusion, cross-encoder reranking, parent-child chunking, conservative evidence gating, structured answer generation, and post-generation citation validation.

The first implementation target is a thin working vertical slice with CLI and FastAPI JSON API access. The core risk is retrieval and citation trust, so v1 prioritizes inspectability, deterministic tests, and a golden evaluation suite over UI polish or production deployment.

## 2. V1 Product Promise

Users can ask questions over their uploaded technical documents and receive answers that are grounded in cited evidence.

For every factual answer:

- The system must retrieve supporting evidence from indexed documents.
- The system must cite the source at page or section level.
- The system must refuse to answer when evidence is weak or missing.
- The system must expose conflicting evidence instead of smoothing over disagreement.

Default refusal message:

```text
I don't know based on the provided documents.
```

## 3. Target User

V1 targets a single local user who wants to query a bounded corpus of technical documents.

Representative use cases:

- Ask implementation questions across product specs, architecture notes, and technical PDFs.
- Find where a concept, rule, or behavior is documented.
- Compare claims across multiple versions or sources.
- Inspect the evidence used to produce an answer.
- Run repeatable evaluation questions against a known corpus.

## 4. Goals

### 4.1 Product Goals

- Provide trustworthy answers over a local technical document corpus.
- Require citations for every supported factual claim.
- Return "I don't know" when evidence is insufficient.
- Surface document conflicts explicitly.
- Make retrieval behavior inspectable and debuggable.
- Provide CLI and API workflows for ingestion, querying, debugging, and evals.

### 4.2 Technical Goals

- Use separate local indexes for clarity and debuggability.
- Use parent-child chunking for precise retrieval and richer generation context.
- Use local embeddings and local cross-encoder reranking by default.
- Keep LangGraph as a thin, typed, deterministic orchestration layer.
- Keep ingestion, indexing, retrieval, reranking, and validation as plain Python services.
- Include deterministic test fakes so tests do not require model downloads.
- Include a golden eval suite from the start.

## 5. Non-Goals

V1 explicitly does not support:

- OCR for scanned or image-only PDFs.
- Images and tables as first-class evidence.
- Office documents such as `.docx`, `.pptx`, or `.xlsx`.
- Remote web crawling.
- Multi-user auth.
- Per-user or per-tenant document permissions.
- Live sync watchers.
- Streaming UI.
- Long-term chat memory.
- Production deployment.
- A full web application UI.
- Autonomous tool-using agents or nested agent loops.

## 6. Supported Inputs

### 6.1 Included Formats

- Text-based PDFs.
- Markdown files.
- HTML or web export files.
- Plain text files.

### 6.2 Excluded Inputs

Image-only PDFs must be detected during ingestion and skipped with an ingestion warning:

```text
OCR required, not indexed.
```

## 7. User-Facing Workflows

### 7.1 Ingest Documents

The user can ingest a directory or file set through the CLI or API.

The system:

1. Detects supported files.
2. Extracts text and citation metadata.
3. Detects unsupported or image-only files.
4. Creates parent and child chunks.
5. Stores document, chunk, parent, citation, and index metadata in SQLite.
6. Adds child chunks to SQLite FTS5 lexical search.
7. Adds child chunk embeddings to Chroma.
8. Reports indexed, skipped, unchanged, changed, and failed documents.

### 7.2 Ask a Question

The user can ask a question through CLI or FastAPI.

The system:

1. Performs lightweight query analysis.
2. Runs lexical search over SQLite FTS5.
3. Runs vector search over Chroma.
4. Fuses results with Reciprocal Rank Fusion.
5. Reranks merged candidates with a cross-encoder.
6. Applies conservative evidence gating.
7. Expands selected child chunks to parent context where useful.
8. Generates a structured answer.
9. Validates citation support.
10. Repairs once if validation fails.
11. Returns a final structured response.

### 7.3 Debug Retrieval

The user can inspect retrieval behavior for a query.

The system should expose:

- Lexical candidates.
- Vector candidates.
- RRF fused candidates.
- Cross-encoder reranked candidates.
- Final evidence chunks sent to the generator.
- Evidence gating decision.
- Citation validation result.

### 7.4 Run Golden Evals

The user can run a golden evaluation suite.

The system reports:

- Retrieval recall before rerank.
- Retrieval recall after rerank.
- Citation coverage.
- Unsupported-claim rate.
- Unanswerable-question behavior.
- Conflicting-evidence behavior.

## 8. Functional Requirements

### 8.1 Ingestion

- The system must support ingestion of PDFs, Markdown, HTML, and text files.
- The system must reject unsupported formats with a clear warning.
- The system must detect image-only PDFs and skip them.
- The system must preserve source path and source type.
- PDF extraction must preserve page numbers.
- Markdown extraction must preserve headings.
- HTML extraction must preserve a readable title or section path where possible.
- Plain text extraction must preserve source path as the citation anchor.
- All extracted content must normalize into an internal `DocumentSegment` shape before chunking.

### 8.2 Incremental Indexing

- The system must store a content hash per source document.
- The system must store a content hash per chunk.
- The system must skip unchanged documents during ingest.
- The system must transactionally replace changed documents.
- When a document changes, the system must delete old document chunks from SQLite, FTS5, and Chroma before inserting replacements.
- The system may provide a manual full reset command.

### 8.3 Chunking

- The system must use structure-aware parent-child chunking.
- Child chunks are used for retrieval.
- Parent chunks are used for richer generation context.
- Child chunk target size: 250 to 400 tokens.
- Child overlap target: about 50 tokens.
- Parent chunk target size: 1,000 to 1,500 tokens.
- The chunker must preserve natural boundaries where possible:
  - PDF page.
  - Markdown heading.
  - HTML heading or section.
- Every child chunk must store:
  - `chunk_id`.
  - `parent_id`.
  - `document_id`.
  - Source path.
  - Citation label.
  - Page or heading metadata.
  - Token count.
  - Content hash.

### 8.4 Metadata Storage

SQLite is the source of truth for:

- Documents.
- Parent chunks.
- Child chunks.
- Citation metadata.
- Content hashes.
- Index bookkeeping.
- Ingestion warnings.
- Optional session metadata.

### 8.5 Lexical Search

- The system must use SQLite FTS5 for lexical search.
- FTS5 must index child chunk text.
- FTS5 search results must return child chunk IDs and scores or ranks.

### 8.6 Vector Search

- The system must use Chroma for vector search in v1.
- Chroma stores vectors and chunk IDs.
- SQLite remains the source of truth for chunk metadata.
- Vector search must run over child chunks.

### 8.7 Embeddings

- Embeddings must run locally by default.
- Embedding model name must be configurable.
- Default embedding model:

```text
sentence-transformers/all-MiniLM-L6-v2
```

- Embedding model loading must be lazy.
- Tests must use deterministic fake embeddings.
- First real model use may download model weights.

### 8.8 Hybrid Fusion

- The system must combine lexical and vector candidates using Reciprocal Rank Fusion.
- RRF must preserve candidate provenance:
  - lexical rank.
  - vector rank.
  - fused score.
  - source retrievers that matched.

### 8.9 Cross-Encoder Reranking

- Reranking must run locally by default.
- Reranker model name must be configurable.
- Default reranker model:

```text
cross-encoder/ms-marco-MiniLM-L-6-v2
```

- Reranker loading must be lazy.
- Tests must use deterministic fake reranking.
- The reranker must operate on the merged RRF candidate set.

### 8.10 Evidence Gating

- The system must apply conservative evidence gating before generation.
- If evidence is weak, missing, or below configured thresholds, the system must not generate a factual answer.
- Weak evidence response must include:
  - `evidence_status: insufficient`
  - default refusal text
  - closest retrieved sources for inspection
- Thresholds must be configurable.

### 8.11 Query Analysis

- V1 must include lightweight query analysis.
- Query analysis may:
  - classify whether the query is searchable or answerable.
  - extract key terms and entities.
  - produce one lexical query.
  - produce one semantic query.
- V1 must not include full multi-hop decomposition.

### 8.12 Generation

- The generator must be accessed through a small provider interface.
- V1 ships an OpenAI-compatible chat completion implementation.
- Provider settings must be configured through environment variables.
- Generation provider must be swappable.
- V1 does not need a provider marketplace.

### 8.13 Citation Enforcement

- Citation enforcement must not rely on prompting alone.
- The generator must return structured output with claims and citation IDs.
- The system must validate that every non-trivial factual claim has at least one citation ID from the retrieved evidence set.
- If validation fails, LangGraph routes to a repair step.
- If repair fails, the final answer must become:

```text
I don't know based on the provided documents.
```

### 8.14 Citation Granularity

- V1 citations are page-level or section-level.
- PDF citations use:

```text
filename.pdf, page N
```

- Markdown, HTML, and text citations use:

```text
document title or path, heading or section
```

- Internal chunk IDs must remain available for debugging and validation.

### 8.15 Conflicting Evidence

- The system must not hide conflicting evidence.
- If top evidence chunks support incompatible claims, the response must use:

```text
evidence_status: conflicting
```

- The answer must summarize the disagreement.
- The answer must cite both sides.
- V1 conflict detection may rely on structured generator output plus citation validation.

### 8.16 Conversational Context

- V1 supports limited session context for follow-up questions.
- Recent user turns may inform query analysis.
- Prior assistant answers must never become factual evidence.
- Every factual answer must still be supported by retrieved documents.
- V1 does not persist long-term memory.

## 9. Response Contract

The CLI and API should expose a structured response.

```json
{
  "answer": "string",
  "citations": [
    {
      "source": "string",
      "page_or_heading": "string",
      "chunk_id": "string",
      "evidence_text": "string"
    }
  ],
  "evidence_status": "supported | insufficient | conflicting",
  "used_chunks": [
    {
      "chunk_id": "string",
      "parent_id": "string",
      "source": "string",
      "page_or_heading": "string",
      "text": "string",
      "rerank_score": 0.0
    }
  ],
  "diagnostics": {
    "query_analysis": {},
    "lexical_candidates": [],
    "vector_candidates": [],
    "fused_candidates": [],
    "reranked_candidates": [],
    "validation": {}
  }
}
```

`diagnostics` should be optional and hidden by default in normal CLI output.

## 10. Orchestration

LangGraph owns the query-time workflow only.

The graph must be thin, typed, deterministic, and explicit. Nodes call plain Python services rather than embedding core behavior inside framework abstractions.

Recommended graph state:

- Original query.
- Session context.
- Query analysis.
- Lexical candidates.
- Vector candidates.
- Fused candidates.
- Reranked candidates.
- Selected evidence.
- Draft answer.
- Citation validation result.
- Final answer.

Recommended graph nodes:

1. Analyze query.
2. Retrieve lexical candidates.
3. Retrieve vector candidates.
4. Fuse candidates with RRF.
5. Rerank candidates.
6. Gate evidence.
7. Assemble parent-child context.
8. Generate structured answer.
9. Validate citations.
10. Repair answer if needed.
11. Finalize response.

No autonomous agent loops, nested graph agents, or hidden retriever chains in v1.

## 11. Interfaces

### 11.1 CLI

The CLI should support:

- Ingest documents.
- Ask a question.
- Ask with diagnostics.
- Show indexed documents.
- Run golden evals.
- Reset indexes manually.

Example commands:

```bash
askdocs ingest ./docs
askdocs ask "What does the architecture say about reranking?"
askdocs ask "What does the architecture say about reranking?" --debug
askdocs eval run
askdocs index reset
```

### 11.2 FastAPI JSON API

The API should support:

- Health check.
- Ingest request.
- Ask request.
- Retrieval debug request.
- Eval run request.

Example endpoints:

```text
GET  /health
POST /ingest
POST /ask
POST /debug/retrieve
POST /evals/run
```

## 12. Evaluation Requirements

V1 must include a golden evaluation suite from the start.

The suite should contain 20 to 50 hand-written questions over a sample corpus.

Each eval case should define:

- Question.
- Expected evidence citations.
- Expected answer shape.
- Whether the question is answerable.
- Whether the expected status is `supported`, `insufficient`, or `conflicting`.

Metrics:

- Retrieval recall before rerank.
- Retrieval recall after rerank.
- Citation coverage.
- Unsupported-claim rate.
- Correct refusal rate for unanswerable questions.
- Correct conflict surfacing for conflicting evidence.

The initial vertical slice may start with one or two eval cases, but the v1 acceptance bar requires the full small golden set.

## 13. Implementation Shape

Runtime and project conventions:

- Python.
- `uv`.
- `pyproject.toml`.
- `src/askdocs` package layout.
- `pytest`.
- `typer` for CLI.
- `FastAPI` for JSON API.

Recommended package modules:

```text
src/askdocs/
  api.py
  cli.py
  config.py
  models.py
  ingestion/
    extractors.py
    chunking.py
    pipeline.py
  storage/
    sqlite.py
    schema.sql
  retrieval/
    lexical.py
    vector.py
    fusion.py
    rerank.py
    service.py
  generation/
    providers.py
    prompts.py
  validation/
    citations.py
  orchestration/
    graph.py
  evals/
    runner.py
```

## 14. Thin Vertical Slice Acceptance Criteria

The first working slice is complete when:

- A sample text or Markdown document can be ingested.
- Parent and child chunks are created.
- Chunk and citation metadata are stored in SQLite.
- Child chunks are searchable with SQLite FTS5.
- Child chunks are searchable through a vector interface.
- Hybrid retrieval returns fused candidates.
- Reranking returns ordered evidence.
- Evidence gating blocks weak answers.
- A supported answer can be generated through a fake or real provider.
- Citation validation accepts valid cited claims.
- Citation validation rejects unsupported claims.
- The CLI can ingest, ask, and run at least one eval.
- Tests pass without downloading local models.

## 15. V1 Release Acceptance Criteria

V1 is releasable when:

- Supported file types ingest correctly.
- Image-only PDFs are detected and skipped with warnings.
- Incremental indexing skips unchanged documents.
- Changed documents are transactionally replaced across SQLite, FTS5, and Chroma.
- Hybrid retrieval uses FTS5, Chroma, RRF, and cross-encoder reranking.
- Parent-child chunking is used end to end.
- Answer responses follow the structured contract.
- Citation validation is enforced after generation.
- Repair path exists for invalid citations.
- Weak evidence produces `evidence_status: insufficient`.
- Conflicting evidence produces `evidence_status: conflicting`.
- CLI and FastAPI paths expose equivalent core behavior.
- Golden eval suite has 20 to 50 cases.
- Tests can run deterministically with fakes.
- Documentation explains first-run model downloads for real local embedding and reranking models.

## 16. Risks and Mitigations

### Retrieval Quality

Risk: Hybrid retrieval may still miss relevant evidence.

Mitigation: Track retrieval recall before and after reranking. Keep retrieval diagnostics first-class.

### Citation Trust

Risk: The model may cite retrieved chunks that do not actually support the claim.

Mitigation: Use structured claim/citation output, post-generation validation, and repair/fallback.

### Framework Complexity

Risk: LangGraph may obscure core behavior.

Mitigation: Keep LangGraph thin and typed. Plain Python services own all retrieval, indexing, and validation logic.

### Local Model Friction

Risk: SentenceTransformers model downloads may be slow or fail on first run.

Mitigation: Lazy-load models, make model names configurable, document first-run behavior, and keep deterministic fakes for tests.

### Scope Creep

Risk: OCR, Office docs, web crawling, auth, UI, and production concerns could dilute the retrieval core.

Mitigation: Keep them explicit non-goals for v1.

## 17. Open Configuration Values

These should be configurable and tuned through evals:

- Child chunk target size.
- Child chunk overlap.
- Parent chunk target size.
- Lexical candidate count.
- Vector candidate count.
- RRF `k`.
- Rerank candidate count.
- Final evidence chunk count.
- Evidence gating threshold.
- Citation repair attempt count.
- Session context window size.

## 18. Milestones

### Milestone 1: Deterministic Core Slice

- Scaffold project.
- Add SQLite schema.
- Add text and Markdown ingestion.
- Add parent-child chunking.
- Add FTS5 lexical search.
- Add fake vector search.
- Add fake reranker.
- Add fake generator.
- Add citation validation.
- Add CLI commands.
- Add first eval cases.

### Milestone 2: Real Retrieval Integrations

- Add Chroma vector search.
- Add local SentenceTransformers embeddings.
- Add local cross-encoder reranker.
- Add PDF and HTML extraction.
- Add retrieval diagnostics.

### Milestone 3: LangGraph and API

- Add typed LangGraph workflow.
- Add FastAPI endpoints.
- Add repair/fallback routing.
- Add structured response parity across CLI and API.

### Milestone 4: V1 Evaluation Bar

- Expand golden eval suite to 20 to 50 cases.
- Tune retrieval and gating thresholds.
- Document setup and model download behavior.
- Validate non-goal handling and ingestion warnings.

