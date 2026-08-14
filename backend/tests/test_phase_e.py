from app.adapters.deterministic_context_analyzer import DeterministicContextAnalyzer
from app.domain.claim import StructuredClaim
from app.domain.context import SourceContext
from app.domain.phase_b import PhaseBOutput
from app.domain.phase_d import PhaseDOutput, SourceTrail, TrailEdge, TrailNode
from app.domain.phase_e_args import PhaseEArgs
from app.services.phase_e_pipeline import run

CLAIM = StructuredClaim(
    claim="This rescue dog worked all night and saved 10 lives in the Turkey earthquake.",
    entities=["rescue dog", "Turkey"],
    location="Turkey",
    event="Turkey earthquake",
    temporal_reference="2023-02-06",
    claim_type="event_attribution",
)

ORIGINAL = SourceContext(
    date="2014-03-30",
    location="Oso, Washington, United States",
    event="Oso (SR 530) mudslide",
    caption="Rescue dog Tryon at the Oso decontamination area.",
    publisher="Reuters Pictures",
    photographer="Rick Wilking (Reuters)",
)

CURRENT = SourceContext(
    date="2023-02-06",
    location="Turkey",
    event="Turkey earthquake",
    caption="This rescue dog worked all night and saved 10 lives in the Turkey earthquake.",
    publisher="Viral social-media post",
)


def _trail(original: SourceContext | None, current: SourceContext | None) -> SourceTrail:
    return SourceTrail(
        nodes=[
            TrailNode(id="src_origin", label="Original", kind="origin", context=original),
            TrailNode(id="src_current", label="Current", kind="social", context=current),
        ],
        edges=[
            TrailEdge(
                from_id="src_current",
                to_id="src_origin",
                relationship="SAME_MEDIA",
                confidence=0.95,
                evidence=["matching_quote_text"],
            )
        ],
    )


def _args(original: SourceContext | None = ORIGINAL, current: SourceContext | None = CURRENT):
    pb = PhaseBOutput(structured_claim=CLAIM, claims=[CLAIM.claim])
    return PhaseEArgs(
        phase_b_output=pb,
        phase_d_output=PhaseDOutput(trail=_trail(original, current)),
    )


def _args_with(claim: StructuredClaim, original: SourceContext, current: SourceContext):
    pb = PhaseBOutput(structured_claim=claim, claims=[claim.claim])
    return PhaseEArgs(
        phase_b_output=pb,
        phase_d_output=PhaseDOutput(trail=_trail(original, current)),
    )


def _comparisons(output):
    return {c.dimension: c for c in output.comparisons}


def test_detects_date_mismatch():
    output = run(_args())
    c = _comparisons(output)["date"]
    assert c.change_type == "mismatch"
    assert c.original == "2014-03-30"
    assert c.current == "2023-02-06"


def test_detects_location_mismatch():
    c = _comparisons(run(_args()))["location"]
    assert c.change_type == "mismatch"
    assert c.original == "Oso, Washington, United States"
    assert c.current == "Turkey"


def test_detects_event_mismatch():
    c = _comparisons(run(_args()))["event"]
    assert c.change_type == "mismatch"
    assert c.original == "Oso (SR 530) mudslide"
    assert c.current == "Turkey earthquake"


def test_detects_caption_reframing():
    c = _comparisons(run(_args()))["caption"]
    assert c.change_type == "reframing"
    assert "hero" not in c.original
    assert "saved 10 lives" in c.current


def test_unchanged_dimensions_are_same():
    current = CURRENT.model_copy(update={"location": ORIGINAL.location})
    c = _comparisons(run(_args(current=current)))["location"]
    assert c.change_type == "same"


def test_dropped_photographer_is_missing_not_mismatch():
    c = _comparisons(run(_args()))["photographer"]
    assert c.change_type == "missing"
    assert c.original == "Rick Wilking (Reuters)"
    assert c.current is None


def test_identifies_original_and_current_context():
    output = run(_args())
    assert output.original.date == "2014-03-30"
    assert output.original.publisher == "Reuters Pictures"
    assert output.current.date == "2023-02-06"
    assert output.current.location == "Turkey"


def test_missing_context_yields_no_comparisons():
    output = run(_args(original=None, current=None))
    assert output.comparisons == []
    assert output.origin_found is False
    assert output.notes


def test_origin_without_media_match_is_not_compared():
    pb = PhaseBOutput(structured_claim=CLAIM, claims=[CLAIM.claim])
    trail = SourceTrail(
        nodes=[
            TrailNode(id="src_origin", label="Related article", kind="origin", context=ORIGINAL),
            TrailNode(id="src_current", label="Current", kind="social", context=CURRENT),
        ]
    )
    output = run(PhaseEArgs(phase_b_output=pb, phase_d_output=PhaseDOutput(trail=trail)))
    assert output.comparisons == []
    assert output.origin_found is False
    assert any("same media" in note for note in output.notes)


def test_origin_found_when_media_matched():
    output = run(_args())
    assert output.origin_found is True
    assert output.comparisons


def test_no_verdict_field():
    output = run(_args())
    dump = output.model_dump()
    assert "assessment" not in dump
    assert "verdict" not in dump


def test_analyzer_is_deterministic():
    a = run(_args())
    b = DeterministicContextAnalyzer().analyze(
        _args().model_copy(deep=True)
    )
    assert a.model_dump() == b.model_dump()


def test_narrative_context_reports_reframing_when_story_changes():
    c = _comparisons(run(_args()))["narrative_context"]
    assert c.change_type == "reframing"
    assert c.original and c.current
    assert "mudslide" in c.original
    assert "earthquake" in c.current


def test_narrative_context_is_same_when_story_is_consistent():
    claim = StructuredClaim(
        claim=(
            "This 2007 photo shows Lionel Messi bathing a baby Lamine Yamal during "
            "a UNICEF charity calendar photoshoot at Camp Nou, Barcelona."
        ),
        entities=["Lionel Messi", "Lamine Yamal", "UNICEF", "FC Barcelona", "Camp Nou"],
        location="Barcelona",
        event="charity calendar photoshoot",
        temporal_reference="2007",
        claim_type="event_attribution",
    )
    original = SourceContext(
        date="2007-12",
        location="Visitors' dressing room, Camp Nou stadium, Barcelona, Spain",
        event="2008 charity calendar photoshoot pairing FC Barcelona players with children",
        caption=(
            "20-year-old Lionel Messi bathing six-month-old Lamine Yamal, "
            "December 2007, Camp Nou dressing room, Barcelona"
        ),
        publisher="Joan Monfort (freelance)",
        photographer="Joan Monfort",
    )
    current = SourceContext(
        date="2007",
        location="Barcelona",
        event="charity calendar photoshoot",
        caption=claim.claim,
        publisher="Viral social-media post",
    )
    c = _comparisons(run(_args_with(claim, original, current)))["narrative_context"]
    assert c.change_type == "same"


def test_narrative_context_detects_re_attribution():
    quote = "'Our world is not divided by race, color, gender, or religion.'"
    claim = StructuredClaim(
        claim=f"{quote} - Nelson Mandela",
        entities=["Nelson Mandela"],
        location=None,
        event="quote meme",
        temporal_reference="2020-09",
        claim_type="quote_attribution",
    )
    original = SourceContext(
        date="2020-08-06",
        location="Lebanon",
        event="Safa's personal reflections on divisions",
        caption=f"{quote} - Mohamad Safa, in his own words",
        publisher="Original words by Mohamad Safa",
    )
    current = SourceContext(
        date="2020-09",
        location=None,
        event="quote meme",
        caption=claim.claim,
        publisher="Viral social-media post",
    )
    c = _comparisons(run(_args_with(claim, original, current)))["narrative_context"]
    assert c.change_type == "reframing"


def test_narrative_context_is_same_for_accurate_quote():
    quote = (
        "'Ask not what your country can do for you - ask what you can do for "
        "your country.'"
    )
    claim = StructuredClaim(
        claim=f"{quote} - John F. Kennedy, inaugural address, January 20, 1961.",
        entities=["John F. Kennedy"],
        location="Washington, D.C.",
        event="inauguration",
        temporal_reference="1961-01-20",
        claim_type="quote_attribution",
    )
    original = SourceContext(
        date="1961-01-20",
        location="United States Capitol, Washington, D.C.",
        event="Inauguration of John F. Kennedy as 35th President",
        caption=(
            "'And so, my fellow Americans: ask not what your country can do for "
            "you - ask what you can do for your country.'"
        ),
        publisher="John F. Kennedy's inaugural address, delivered at the U.S. Capitol",
    )
    current = SourceContext(
        date="1961-01-20",
        location="Washington, D.C.",
        event="inauguration",
        caption=claim.claim,
        publisher="Viral social-media post",
    )
    c = _comparisons(run(_args_with(claim, original, current)))["narrative_context"]
    assert c.change_type == "same"


def test_narrative_context_detects_hypothetical_reframing():
    claim = StructuredClaim(
        claim=(
            "Hillary Clinton's Open Plea To China: 'Since Russia is clearly "
            "backing Republicans, why don't we ask China to back us?' She "
            "actually said this on live television."
        ),
        entities=["Hillary Clinton", "China", "Russia", "Republicans"],
        location="China",
        event="election discourse",
        temporal_reference="2026-07-16",
        claim_type="quote_attribution",
    )
    original = SourceContext(
        date="2019-05-01",
        location="United States (television interview)",
        event="2019 interview on the Mueller investigation",
        caption=(
            "Hypothetical riff mocking Robert Mueller: 'Imagine ... Since Russia "
            "is clearly backing Republicans, why don't we ask China to back us?'"
        ),
        publisher="MSNBC - The Rachel Maddow Show (interview with Hillary Clinton)",
    )
    current = SourceContext(
        date="2026-07-16",
        location="China",
        event="election discourse",
        caption=claim.claim,
        publisher="Viral social-media post",
    )
    c = _comparisons(run(_args_with(claim, original, current)))["narrative_context"]
    assert c.change_type == "reframing"
