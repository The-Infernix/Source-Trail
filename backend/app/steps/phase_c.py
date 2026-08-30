from app.domain.phase_c import PhaseCOutput
from app.domain.phase_c_args import PhaseCArgs
from app.domain.source import CandidateSource
from app.interfaces.search_provider import SearchProvider


class SourceDiscoveryStep:
    """Phase C: find candidate sources for a structured claim.

    Builds queries from the structured claim and asks a SearchProvider.
    No judgment about truth here — it only gathers candidates.
    """

    def __init__(self, search_provider: SearchProvider | None = None) -> None:
        self._search = search_provider

    def _queries(self, args: PhaseCArgs) -> list[str]:
        claim = args.phase_b_output.structured_claim
        queries = [q for q in args.suggested_queries if q]
        base = claim.claim.strip()
        # A non-searchable claim (e.g. a media upload with no readable text) is
        # display text only — it must never be turned into a web query, or the
        # internal upload URL / placeholder phrase surfaces unrelated pages.
        if base and base not in queries and claim.searchable:
            queries.append(base)
        if claim.event and claim.event not in base and claim.event not in queries:
            queries.append(claim.event)
        if claim.location and claim.location not in base and claim.location not in queries:
            queries.append(claim.location)
        return queries

    def discover(self, args: PhaseCArgs) -> PhaseCOutput:
        queries = self._queries(args)
        sources: list[CandidateSource] = []
        seen: set[str] = set()
        notes: list[str] = []
        claim = args.phase_b_output.structured_claim
        if not queries and not claim.searchable:
            notes.append(
                "The submitted media carried no readable text or caption, so "
                "no text search was run; only reverse-image search was used."
            )
        for query in queries:
            if self._search is None:
                continue
            try:
                response = self._search.search(query, max_results=10)
            except Exception as exc:
                # A provider outage (timeout, dropped connection, block) must
                # never take down the investigation — record it and move on.
                notes.append(
                    f"Web search for {query!r} failed ({type(exc).__name__}); "
                    "no candidates from that query."
                )
                continue
            notes.extend(response.notes)
            for result in response.results:
                if result.url in seen:
                    continue
                seen.add(result.url)
                sources.append(CandidateSource.from_search_result(result))

        coverage: str = "primary" if sources else "none"
        if self._search is None:
            notes.append("No search provider configured; source discovery is passive.")

        return PhaseCOutput(
            structured_claim=args.phase_b_output.structured_claim,
            queries=queries,
            sources=sources,
            coverage=coverage,
            notes=notes,
        )
