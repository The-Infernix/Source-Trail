from app.adapters.deterministic_source_matcher import DeterministicSourceMatcher
from app.domain.claim import StructuredClaim
from app.domain.context import SourceContext
from app.domain.media import MediaIdentity, extract_archive_reference
from app.domain.phase_b import PhaseBOutput
from app.domain.phase_c import PhaseCOutput
from app.domain.phase_d_args import PhaseDArgs
from app.domain.source import CandidateSource, Source
from app.services.phase_d_pipeline import run

ARCHIVE_URL = (
    "https://pictures.reuters.com/archive/USA-MUDSLIDE-WASHINGTONSTATE-GM1EA3V0CJ301.html"
)
ARCHIVE_REF = "GM1EA3V0CJ301"

CLAIM = StructuredClaim(
    claim="A rescue dog saved 10 lives in the Turkey earthquake.",
    entities=["rescue dog", "Turkey"],
    location="Turkey",
    event="Turkey earthquake",
    temporal_reference="2023-02-06",
    claim_type="event_attribution",
)

INPUT_MEDIA = MediaIdentity(
    media_kind="image",
    media_url=ARCHIVE_URL,
    archive_reference=ARCHIVE_REF,
)


def _candidate(url: str, **kwargs) -> CandidateSource:
    return CandidateSource(url=url, **kwargs)


def _build(candidates: list[CandidateSource], input_media=INPUT_MEDIA):
    pb = PhaseBOutput(structured_claim=CLAIM, claims=[CLAIM.claim])
    c_output = PhaseCOutput(structured_claim=CLAIM, queries=["q"], sources=candidates)
    return PhaseDArgs(phase_b_output=pb, phase_c_output=c_output, input_media=input_media)


def test_extract_archive_reference_ignores_slug_words():
    assert extract_archive_reference(ARCHIVE_URL) == ARCHIVE_REF
    assert extract_archive_reference("https://example.com/news/story") is None


def test_normalizes_candidates_into_stable_sources():
    output = run(
        _build(
            [
                _candidate(ARCHIVE_URL, title="Reuters archive", role="origin"),
                _candidate("https://www.reuters.com/fc/1", role="factcheck"),
            ]
        )
    )
    assert len(output.normalized_sources) == 2
    ids = [s.id for s in output.normalized_sources]
    assert len(ids) == len(set(ids))
    reuters = output.normalized_sources[0]
    assert reuters.canonical_url.startswith("https://pictures.reuters.com/archive/")
    assert reuters.domain == "pictures.reuters.com"


def test_deduplicates_identical_candidates():
    output = run(
        _build(
            [
                _candidate(ARCHIVE_URL, role="origin"),
                _candidate(ARCHIVE_URL, role="origin"),
            ]
        )
    )
    assert len(output.normalized_sources) == 1


def test_same_media_edge_requires_shared_fingerprint():
    output = run(
        _build(
            [
                _candidate(ARCHIVE_URL, title="Reuters archive", role="origin", published="2014-03-30"),
                _candidate("https://example.com/blog", title="Random blog"),
            ]
        )
    )
    edges = output.trail.edges
    same_media = [e for e in edges if e.relationship == "SAME_MEDIA"]
    assert len(same_media) == 1
    assert same_media[0].to_id == "src_0001"
    assert "matching_archive_reference" in same_media[0].evidence
    assert "matching_media_url" in same_media[0].evidence

    blog_node = "src_0002"
    assert not any(
        blog_node in (e.from_id, e.to_id) and e.relationship == "SAME_MEDIA"
        for e in edges
    )
    assert "origin" in {n.kind for n in output.trail.nodes}


def test_origin_without_media_match_is_demoted():
    output = run(
        _build(
            [
                _candidate(
                    "https://example.com/similar-story",
                    title="Old article about a similar rescue",
                    role="origin",
                    published="2014-01-01",
                ),
                _candidate("https://example.org/other", title="Unrelated"),
            ],
            input_media=MediaIdentity(
                media_kind="image", media_url="https://example.com/current.jpg"
            ),
        )
    )
    assert "origin" not in {n.kind for n in output.trail.nodes}
    demoted = next(n for n in output.trail.nodes if n.id == "src_0001")
    assert demoted.kind == "article"
    assert output.normalized_sources[0].role == "article"
    assert any("demoted" in o for o in output.observations)


def test_undated_visual_match_is_elevated_to_origin():
    output = run(
        _build(
            [
                _candidate(
                    "https://www.gettyimages.com/detail/news-photo/481319913",
                    title="Getty Images: Oso mudslide rescue photo",
                    perceptual_hash="ec0f5bdb64a4bcb6",
                    context=SourceContext(
                        location="Oso, Washington, United States",
                        event="mudslide",
                    ),
                ),
                _candidate(
                    "https://apnews.com/fc", title="AP Fact Check", role="factcheck"
                ),
            ],
            input_media=MediaIdentity(
                media_kind="image",
                media_url="/uploads/386c19ccda25.png",
                perceptual_hash="ec0f5bdb64a4bcb6",
            ),
        )
    )
    origin = next(n for n in output.trail.nodes if n.kind == "origin")
    assert origin.url == "https://www.gettyimages.com/detail/news-photo/481319913"
    same = [e for e in output.trail.edges if e.relationship == "SAME_MEDIA"]
    assert same and same[0].to_id == origin.id
    origin_source = next(
        s for s in output.normalized_sources if s.id == origin.source_id
    )
    assert origin_source.role == "origin"
    assert any("Origin established" in o for o in output.observations)


def test_contextless_visual_match_is_not_elevated():
    output = run(
        _build(
            [
                _candidate(
                    "https://www.gettyimages.com/detail/news-photo/481319913",
                    title="Getty Images: Oso mudslide rescue photo",
                    perceptual_hash="ec0f5bdb64a4bcb6",
                ),
            ],
            input_media=MediaIdentity(
                media_kind="image",
                media_url="/uploads/386c19ccda25.png",
                perceptual_hash="ec0f5bdb64a4bcb6",
            ),
        )
    )
    # Matched as the same media but carries no context: it cannot anchor a
    # Phase E comparison, so it must not be promoted to origin.
    assert "origin" not in {n.kind for n in output.trail.nodes}
    assert [e for e in output.trail.edges if e.relationship == "SAME_MEDIA"]


def test_unmatched_undated_source_is_not_elevated():
    output = run(
        _build(
            [_candidate("https://example.com/photo-page", title="Undated photo page")],
            input_media=MediaIdentity(
                media_kind="image",
                media_url="/uploads/386c19ccda25.png",
                perceptual_hash="ec0f5bdb64a4bcb6",
            ),
        )
    )
    assert "origin" not in {n.kind for n in output.trail.nodes}
    assert not [
        e for e in output.trail.edges if e.relationship == "SAME_MEDIA"
    ]
    assert any("unattributed" in o for o in output.observations)


def test_pre_tagged_origin_wins_over_undated_visual_match():
    output = run(
        _build(
            [
                _candidate(
                    ARCHIVE_URL,
                    title="Reuters archive",
                    role="origin",
                    published="2014-03-30",
                ),
                _candidate(
                    "https://www.gettyimages.com/detail/news-photo/481319913",
                    title="Getty Images: Oso mudslide rescue photo",
                    perceptual_hash="ec0f5bdb64a4bcb6",
                    context=SourceContext(
                        location="Oso, Washington, United States",
                        event="mudslide",
                    ),
                ),
            ],
            input_media=MediaIdentity(
                media_kind="image",
                media_url=ARCHIVE_URL,
                archive_reference=ARCHIVE_REF,
                perceptual_hash="ec0f5bdb64a4bcb6",
            ),
        )
    )
    origin = next(n for n in output.trail.nodes if n.kind == "origin")
    assert origin.id == "src_0001"
    assert origin.url == ARCHIVE_URL
    getty = next(n for n in output.trail.nodes if n.id == "src_0002")
    assert getty.kind == "source"


def test_quote_origin_without_shared_quote_is_demoted():
    output = run(
        _build(
            [
                _candidate(
                    "https://example.com/quote-source",
                    title="Earlier publication",
                    role="origin",
                    published="2019-01-01",
                    context=None,
                ),
            ],
            input_media=None,
        )
    )
    assert "origin" not in {n.kind for n in output.trail.nodes}


def test_repost_of_when_current_is_later():
    output = run(
        _build([_candidate(ARCHIVE_URL, role="origin", published="2014-03-30")])
    )
    repost = [e for e in output.trail.edges if e.relationship == "REPOST_OF"]
    assert len(repost) == 1
    assert repost[0].evidence == ["same_media", "published_later_than_origin"]


def test_no_relationships_without_evidence():
    output = run(
        _build(
            [
                _candidate("https://example.com/a", title="Unrelated A"),
                _candidate("https://example.org/b", title="Unrelated B"),
            ],
            input_media=None,
        )
    )
    assert not [e for e in output.trail.edges if e.relationship == "SAME_MEDIA"]


def test_claim_edge_connects_current_to_claimed_event():
    output = run(_build([_candidate(ARCHIVE_URL, role="origin")]))
    claim_edges = [e for e in output.trail.edges if e.relationship == "CLAIMS"]
    assert len(claim_edges) == 1
    assert claim_edges[0].to_id == "evt_claim"
    assert any(n.id == "evt_claim" and n.kind == "event" for n in output.trail.nodes)


def test_factchecks_reference_origin_when_they_cite_it():
    output = run(
        _build(
            [
                _candidate(ARCHIVE_URL, role="origin", published="2014-03-30"),
                _candidate(
                    "https://apnews.com/fc",
                    title="AP Fact Check",
                    snippet="Reuters photographer at the 2014 Oso mudslide.",
                    role="factcheck",
                ),
                _candidate(
                    "https://factcheck.afp.com/fc",
                    title="AFP Fact Check",
                    snippet="No relation to any prior event.",
                    role="factcheck",
                ),
            ]
        )
    )
    refs = [e for e in output.trail.edges if e.relationship == "REFERENCES"]
    assert len(refs) == 1
    assert refs[0].from_id == "src_0002"
    assert refs[0].to_id == "src_0001"


def test_groups_by_publisher():
    output = run(
        _build(
            [
                _candidate(ARCHIVE_URL, role="origin"),
                _candidate("https://pictures.reuters.com/archive/USA-MUDSLIDE.html", role="article"),
                _candidate("https://apnews.com/fc", role="factcheck"),
            ]
        )
    )
    reuters = [g for g in output.trail.groups if "reuters" in g.note]
    ap = [g for g in output.trail.groups if "apnews" in g.note]
    assert reuters and len(reuters[0].source_ids) == 2
    assert ap and len(ap[0].source_ids) == 1


def _grouped_sources():
    return DeterministicSourceMatcher()._group_sources


def test_same_publisher_sources_collapse_into_one_group():
    groups = _grouped_sources()(
        [
            Source(
                id="src_1",
                url="https://pictures.reuters.com/a",
                canonical_url="https://pictures.reuters.com/a",
                domain="pictures.reuters.com",
                title="Reuters archive photo",
                source="Reuters Pictures",
                role="origin",
            ),
            Source(
                id="src_2",
                url="https://www.reuters.com/fact-check",
                canonical_url="https://www.reuters.com/fact-check",
                domain="reuters.com",
                title="Reuters fact check",
                source="Reuters Fact Check",
                role="factcheck",
            ),
            Source(
                id="src_3",
                url="https://apnews.com/story",
                canonical_url="https://apnews.com/story",
                domain="apnews.com",
                title="AP reporting",
                source="Associated Press",
            ),
        ]
    )
    by_note = {g.note: g for g in groups}
    assert by_note["Sources from reuters"].source_ids == ["src_1", "src_2"]
    assert by_note["Sources from reuters"].relationship == "same_publisher"
    assert by_note["Sources from associated press"].source_ids == ["src_3"]
    assert len(groups) == 2


def test_social_media_sources_are_excluded_from_publisher_groups():
    groups = _grouped_sources()(
        [
            Source(
                id="src_fb",
                url="https://facebook.com/post",
                canonical_url="https://facebook.com/post",
                domain="social-media",
                title="Facebook repost",
                role="viral",
            )
        ]
    )
    assert groups == []
