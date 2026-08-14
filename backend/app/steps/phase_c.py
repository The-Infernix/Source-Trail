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
        if base and base not in queries:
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
        for query in queries:
            if self._search is None:
                continue
            response = self._search.search(query, max_results=10)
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
