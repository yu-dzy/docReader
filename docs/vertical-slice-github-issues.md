# Ask My Docs Vertical Slice GitHub Issues

These issue drafts are ordered by dependency and scoped for TDD. They cover the deterministic core slice first, based on `docs/ask-my-docs-v1-prd.md`.

This batch intentionally does not include real Chroma, real SentenceTransformers models, real cross-encoder models, FastAPI, LangGraph, PDF extraction, HTML extraction, OCR, auth, or a web UI.

## Milestone

`vertical-slice-deterministic-core`

## Labels

Suggested labels:

- `vertical-slice`
- `tdd`
- `backend`
- `retrieval`
- `ingestion`
- `cli`
- `evals`

---

## VS-01: Scaffold Python project and test harness

### Goal

Create the minimal Python project structure for Ask My Docs with a runnable test harness.

### Scope

- Add `pyproject.toml`.
- Add `src/askdocs` package.
- Add `tests` directory.
- Add basic package metadata.
- Configure `pytest`.
- Add a smoke test that imports `askdocs`.
- Add a short README section or doc note for local test commands.

### Acceptance Criteria

- `pytest` can discover and run tests.
- `import askdocs` works from tests.
- The project uses a `src/askdocs` layout.
- No application behavior is implemented yet.

### TDD Notes

- Start with `tests/test_smoke.py`.
- Assert the package exposes a `__version__` string or equivalent tiny marker.

### Dependencies

None.

### Out of Scope

- CLI commands.
- Database schema.
- Retrieval.
- External model dependencies.

---

## VS-02: Define core domain models and config defaults

### Goal

Define the typed data structures shared by ingestion, storage, retrieval, generation, validation, and evals.

### Scope

- Add models for:
  - `DocumentSegment`
  - `DocumentRecord`
  - `ParentChunk`
  - `ChildChunk`
  - `Citation`
  - `RetrievalCandidate`
  - `EvidenceChunk`
  - `AnswerResponse`
  - `EvidenceStatus`
- Add config defaults for:
  - data directory
  - SQLite database path
  - child chunk size
  - child chunk overlap
  - parent chunk size
  - retrieval candidate counts
  - RRF `k`
  - evidence threshold

### Acceptance Criteria

- Models can serialize to and from dictionaries where needed for tests and API-like output.
- `EvidenceStatus` supports `supported`, `insufficient`, and `conflicting`.
- Defaults match the PRD ranges:
  - child chunks around 250 to 400 tokens
  - about 50 tokens overlap
  - parent chunks around 1,000 to 1,500 tokens

### TDD Notes

- Test that an `AnswerResponse` serializes with `answer`, `citations`, `evidence_status`, `used_chunks`, and optional `diagnostics`.
- Test default config values.

### Dependencies

- VS-01

### Out of Scope

- Persistence.
- Real validation logic.
- CLI formatting.

---

## VS-03: Add SQLite schema and storage repository

### Goal

Create the SQLite source of truth for documents, parent chunks, child chunks, citations, ingestion warnings, and index bookkeeping.

### Scope

- Add SQLite connection helper.
- Add schema creation/migration function.
- Add tables for:
  - documents
  - parent chunks
  - child chunks
  - citations or citation metadata
  - ingestion warnings
  - index bookkeeping
- Add repository functions to:
  - initialize schema
  - insert document records
  - insert parent chunks
  - insert child chunks
  - fetch chunks by ID
  - list indexed documents
  - delete document and associated chunks

### Acceptance Criteria

- A fresh SQLite database can be initialized.
- Documents and chunks can be inserted and fetched.
- Deleting a document removes its parent and child chunks.
- Tests run against a temporary SQLite database.

### TDD Notes

- Use `tmp_path` for a temporary database.
- Start with schema initialization tests.
- Then add repository insert/fetch/delete tests.

### Dependencies

- VS-01
- VS-02

### Out of Scope

- FTS5 table.
- Chroma/vector index.
- Ingestion pipeline.

---

## VS-04: Implement text and Markdown extraction to DocumentSegment

### Goal

Extract deterministic document segments from `.txt` and `.md` files.

### Scope

- Add plain text extractor.
- Add Markdown extractor that preserves heading context.
- Normalize extracted content into `DocumentSegment`.
- Include source path, source type, title or heading, and citation label.
- Add unsupported file detection for this slice.

### Acceptance Criteria

- `.txt` files produce one or more `DocumentSegment` records.
- `.md` files preserve headings in segment metadata.
- Unsupported extensions are skipped with a clear warning object or result.
- Extraction does not write to indexes or databases.

### TDD Notes

- Test a text fixture with known content.
- Test a Markdown fixture with two headings and assert heading metadata is preserved.
- Test an unsupported extension.

### Dependencies

- VS-01
- VS-02

### Out of Scope

- PDF extraction.
- HTML extraction.
- OCR detection.
- Chunking.

---

## VS-05: Implement structure-aware parent-child chunking

### Goal

Turn extracted `DocumentSegment` objects into parent and child chunks suitable for retrieval and generation context.

### Scope

- Add deterministic token approximation for v1 tests.
- Create parent chunks from one or more segments.
- Create child chunks from parent chunks.
- Store `parent_id`, `document_id`, source path, citation label, heading/page metadata, token count, and content hash.
- Preserve segment boundaries where practical.

### Acceptance Criteria

- A short segment produces one parent chunk and one or more child chunks.
- A long segment is split into multiple child chunks with overlap.
- Every child chunk points to a parent chunk.
- Every chunk has a stable content hash.
- Citation metadata survives chunking.

### TDD Notes

- Test short input.
- Test long input with overlap.
- Test heading/citation propagation.
- Test stable hashes for unchanged content.

### Dependencies

- VS-02
- VS-04

### Out of Scope

- Storage.
- FTS5.
- Real tokenizer dependencies.

---

## VS-06: Implement deterministic ingestion pipeline into SQLite

### Goal

Wire text/Markdown extraction and chunking into SQLite storage with content-hash based skip behavior.

### Scope

- Add ingestion pipeline for `.txt` and `.md`.
- Store document records, parent chunks, child chunks, and ingestion warnings in SQLite.
- Store source document content hash.
- Skip unchanged documents.
- Replace changed documents by deleting old rows and inserting new rows.
- Return an ingestion summary with indexed, skipped, changed, and failed counts.

### Acceptance Criteria

- Ingesting a new text/Markdown document stores document and chunk records.
- Re-ingesting unchanged content reports it as skipped.
- Changing file content replaces previous chunks.
- Ingestion summary is deterministic and testable.

### TDD Notes

- Use temporary files and temporary SQLite database.
- Test new ingest.
- Test unchanged re-ingest.
- Test changed re-ingest.

### Dependencies

- VS-03
- VS-04
- VS-05

### Out of Scope

- FTS5 indexing.
- Vector indexing.
- PDF/HTML support.

---

## VS-07: Add SQLite FTS5 lexical search over child chunks

### Goal

Add lexical search over child chunks using SQLite FTS5.

### Scope

- Add FTS5 virtual table for child chunk text.
- Insert/update/delete FTS rows alongside child chunk storage or through a sync helper.
- Add lexical search function returning ranked `RetrievalCandidate` objects.
- Include chunk ID, rank, score if available, and retriever provenance.

### Acceptance Criteria

- Indexed child chunks are searchable by terms.
- Search returns chunk IDs in rank order.
- Deleted/replaced document chunks are removed from FTS results.
- Search over an empty index returns an empty list.

### TDD Notes

- Test exact term match.
- Test ranking with two chunks.
- Test delete behavior after document replacement.

### Dependencies

- VS-03
- VS-06

### Out of Scope

- Vector search.
- RRF fusion.
- Query analysis.

---

## VS-08: Add deterministic fake vector search

### Goal

Provide a vector search interface with deterministic fake embeddings and fake similarity search for tests.

### Scope

- Define vector index interface.
- Add fake embedding implementation.
- Add in-memory fake vector index.
- Index child chunks by ID and text.
- Return ranked `RetrievalCandidate` objects with vector provenance.

### Acceptance Criteria

- Fake vector index can add child chunks.
- Fake vector search returns deterministic results for a query.
- Results include chunk IDs, ranks, scores, and retriever provenance.
- Tests do not require Chroma or model downloads.

### TDD Notes

- Test deterministic embedding output.
- Test search result order for known fixture text.
- Test empty index behavior.

### Dependencies

- VS-02
- VS-05

### Out of Scope

- Real Chroma.
- Real SentenceTransformers.
- Persistence of vector indexes.

---

## VS-09: Add Reciprocal Rank Fusion

### Goal

Fuse lexical and vector retrieval candidates using Reciprocal Rank Fusion.

### Scope

- Implement RRF.
- Preserve candidate provenance:
  - lexical rank
  - vector rank
  - fused score
  - matched retrievers
- Deduplicate candidates by chunk ID.
- Make RRF `k` configurable.

### Acceptance Criteria

- Candidates from two retrievers are merged by chunk ID.
- A candidate appearing in both retrievers is boosted.
- Fused results are sorted by fused score.
- Provenance remains inspectable.

### TDD Notes

- Test lexical-only candidate.
- Test vector-only candidate.
- Test candidate present in both lists.
- Test stable ordering for ties.

### Dependencies

- VS-02
- VS-07
- VS-08

### Out of Scope

- Reranking.
- Evidence gating.
- Answer generation.

---

## VS-10: Add fake reranker and retrieval service

### Goal

Create a deterministic retrieval service that runs lexical search, fake vector search, RRF, and fake reranking.

### Scope

- Define reranker interface.
- Add fake reranker.
- Add retrieval service that:
  - accepts a query
  - runs FTS5 lexical search
  - runs fake vector search
  - fuses with RRF
  - reranks candidates
  - loads chunk metadata from SQLite
- Return reranked evidence candidates with diagnostics.

### Acceptance Criteria

- Retrieval service returns ordered candidates for a known fixture corpus.
- Diagnostics include lexical, vector, fused, and reranked candidates.
- Fake reranker is deterministic.
- Retrieval service handles no-result queries gracefully.

### TDD Notes

- Build a tiny ingested fixture corpus.
- Assert the expected chunk appears in final reranked results.
- Assert diagnostics include all pipeline stages.

### Dependencies

- VS-07
- VS-08
- VS-09

### Out of Scope

- Real cross-encoder.
- Parent context assembly.
- Generation.

---

## VS-11: Add conservative evidence gating and parent context assembly

### Goal

Select evidence for generation and refuse early when retrieval is weak.

### Scope

- Add evidence gating service.
- Add configurable minimum evidence threshold.
- Add final evidence chunk limit.
- Expand selected child chunks to parent context using SQLite.
- Return `insufficient` status when evidence is missing or below threshold.

### Acceptance Criteria

- Strong retrieved evidence is passed through as selected evidence.
- Empty or weak evidence returns `evidence_status: insufficient`.
- Selected evidence includes parent context and child chunk citation metadata.
- Closest retrieved sources are retained for inspection on insufficient evidence.

### TDD Notes

- Test supported path with a high-scoring candidate.
- Test insufficient path with no candidates.
- Test insufficient path with below-threshold candidates.
- Test parent context lookup.

### Dependencies

- VS-03
- VS-10

### Out of Scope

- Generator calls.
- Citation validation.
- Conflict detection.

---

## VS-12: Add fake generator and structured answer contract

### Goal

Generate deterministic structured answers from selected evidence without calling an LLM.

### Scope

- Define generator interface.
- Add fake generator implementation.
- Produce `AnswerResponse`-compatible draft output.
- Include claims and citation IDs in fake generator output.
- Support `supported`, `insufficient`, and simple `conflicting` draft modes for tests.

### Acceptance Criteria

- Fake generator returns a structured answer using provided evidence.
- Generated citations only reference provided evidence chunk IDs.
- Insufficient evidence path returns the default refusal text.
- Output shape matches the response contract.

### TDD Notes

- Test supported answer generation with one evidence chunk.
- Test insufficient answer generation.
- Test conflicting draft generation with two opposing evidence chunks.

### Dependencies

- VS-02
- VS-11

### Out of Scope

- OpenAI-compatible provider.
- Prompt engineering.
- LangGraph repair routing.

---

## VS-13: Add citation validation

### Goal

Validate that structured generated claims cite evidence chunks that were actually retrieved and selected.

### Scope

- Add citation validator.
- Ensure every non-trivial factual claim has at least one citation ID.
- Ensure citation IDs exist in selected evidence.
- Return validation diagnostics.
- Convert invalid outputs to insufficient fallback for the deterministic slice.

### Acceptance Criteria

- Valid cited claims pass.
- Claims with missing citations fail.
- Claims citing unknown chunk IDs fail.
- Invalid output produces `I don't know based on the provided documents.`
- Conflicting answers require citations for both sides.

### TDD Notes

- Test valid supported answer.
- Test missing citation.
- Test unknown citation ID.
- Test conflicting answer with both sides cited.

### Dependencies

- VS-11
- VS-12

### Out of Scope

- LLM-based claim extraction.
- Repair retry.
- Semantic entailment checks.

---

## VS-14: Add deterministic ask service

### Goal

Wire retrieval, evidence gating, fake generation, and citation validation into one testable ask path.

### Scope

- Add ask service that:
  - accepts a user query
  - runs retrieval
  - gates evidence
  - assembles context
  - calls fake generator
  - validates citations
  - returns final `AnswerResponse`
- Include optional diagnostics.

### Acceptance Criteria

- Supported query returns `evidence_status: supported`.
- Unsupported query returns `evidence_status: insufficient`.
- Conflicting fixture query can return `evidence_status: conflicting`.
- Debug mode includes retrieval and validation diagnostics.
- Prior assistant answers are not used as evidence.

### TDD Notes

- Test a supported known question.
- Test an unanswerable question.
- Test debug diagnostics.

### Dependencies

- VS-10
- VS-11
- VS-12
- VS-13

### Out of Scope

- LangGraph orchestration.
- FastAPI.
- Real generator provider.

---

## VS-15: Add CLI commands for deterministic core slice

### Goal

Expose the deterministic core slice through CLI commands.

### Scope

- Add `typer` CLI.
- Add commands:
  - `askdocs ingest <path>`
  - `askdocs ask <question>`
  - `askdocs ask <question> --debug`
  - `askdocs index list`
  - `askdocs index reset`
- Use local config defaults for data paths.
- Print human-readable output by default.
- Print diagnostics only with `--debug`.

### Acceptance Criteria

- CLI can ingest a sample Markdown or text file.
- CLI can ask a supported question after ingestion.
- CLI can show insufficient evidence for unknown questions.
- CLI debug output includes retrieval diagnostics.
- CLI reset clears local deterministic indexes.

### TDD Notes

- Use Typer's test runner.
- Test ingest command.
- Test ask command.
- Test debug flag.
- Test reset command.

### Dependencies

- VS-06
- VS-14

### Out of Scope

- FastAPI.
- Rich terminal UI.
- Streaming responses.

---

## VS-16: Add first golden eval cases and eval runner

### Goal

Add the first deterministic eval runner and starter golden cases for the vertical slice.

### Scope

- Add sample corpus fixtures.
- Add 2 to 5 initial golden cases:
  - at least one supported question
  - at least one unanswerable question
  - optionally one conflicting evidence question
- Add eval case schema.
- Add eval runner that reports:
  - retrieval hit
  - expected status match
  - citation coverage
  - unsupported answer failures
- Add CLI command:
  - `askdocs eval run`

### Acceptance Criteria

- Eval runner can ingest the sample corpus into a temporary test index.
- Eval runner reports pass/fail for each case.
- Supported case requires expected citation to appear in used evidence.
- Unanswerable case requires `evidence_status: insufficient`.
- CLI eval command runs the starter cases.

### TDD Notes

- Test eval runner with a temporary corpus.
- Test failing eval output.
- Test CLI eval command exits successfully when cases pass.

### Dependencies

- VS-14
- VS-15

### Out of Scope

- Full 20 to 50 case v1 eval suite.
- Real model quality metrics.
- PDF/HTML eval fixtures.

---

## Suggested Follow-On Issues After This Batch

These should wait until the deterministic core slice is green:

1. Add PDF extraction with image-only PDF warning.
2. Add HTML extraction.
3. Add real Chroma vector index behind the fake vector interface.
4. Add local SentenceTransformers embeddings behind the fake embedding interface.
5. Add local cross-encoder reranker behind the fake reranker interface.
6. Add OpenAI-compatible generator provider behind the fake generator interface.
7. Add typed LangGraph orchestration over the deterministic ask service.
8. Add FastAPI endpoints.
9. Expand golden eval suite to 20 to 50 cases.
10. Add repair retry for invalid citation output.

