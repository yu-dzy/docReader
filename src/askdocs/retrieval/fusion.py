from __future__ import annotations

from askdocs.models import RetrievalCandidate


def reciprocal_rank_fusion(
    lexical_candidates: list[RetrievalCandidate],
    vector_candidates: list[RetrievalCandidate],
    k: int = 60,
) -> list[RetrievalCandidate]:
    fused_by_chunk: dict[str, dict[str, object]] = {}
    next_seen_order = 0

    for candidate in lexical_candidates:
        next_seen_order = _add_candidate(
            fused_by_chunk,
            candidate,
            rank_field="lexical_rank",
            k=k,
            next_seen_order=next_seen_order,
        )

    for candidate in vector_candidates:
        next_seen_order = _add_candidate(
            fused_by_chunk,
            candidate,
            rank_field="vector_rank",
            k=k,
            next_seen_order=next_seen_order,
        )

    sorted_entries = sorted(
        fused_by_chunk.values(),
        key=lambda entry: (-float(entry["fused_score"]), int(entry["seen_order"])),
    )

    return [
        RetrievalCandidate(
            chunk_id=str(entry["chunk_id"]),
            rank=index + 1,
            score=float(entry["fused_score"]),
            retriever="rrf",
            metadata={
                "lexical_rank": entry["lexical_rank"],
                "vector_rank": entry["vector_rank"],
                "fused_score": entry["fused_score"],
                "matched_retrievers": entry["matched_retrievers"],
            },
        )
        for index, entry in enumerate(sorted_entries)
    ]


def _add_candidate(
    fused_by_chunk: dict[str, dict[str, object]],
    candidate: RetrievalCandidate,
    rank_field: str,
    k: int,
    next_seen_order: int,
) -> int:
    if candidate.chunk_id not in fused_by_chunk:
        fused_by_chunk[candidate.chunk_id] = {
            "chunk_id": candidate.chunk_id,
            "fused_score": 0.0,
            "lexical_rank": None,
            "vector_rank": None,
            "matched_retrievers": [],
            "seen_order": next_seen_order,
        }
        next_seen_order += 1

    entry = fused_by_chunk[candidate.chunk_id]
    entry["fused_score"] = float(entry["fused_score"]) + (
        1 / (k + candidate.rank)
    )
    entry[rank_field] = candidate.rank
    matched_retrievers = list(entry["matched_retrievers"])
    if candidate.retriever not in matched_retrievers:
        matched_retrievers.append(candidate.retriever)
    entry["matched_retrievers"] = matched_retrievers

    return next_seen_order
