"""Phase G tests: responsible guidance from the A->F evidence trail.

Covers the four behaviors the design requires: statements for detected
context changes, the benign-consistency path, the insufficient-origin path,
and the evidence-strength -> confidence ladder — plus traceability and the
no-verdict invariant.
"""

from app.domain.claim import StructuredClaim
from app.domain.context import SourceContext
from app.domain.phase_b import PhaseBOutput
from app.domain.phase_d import PhaseDOutput, SourceTrail, TrailNode
from app.domain.phase_e import ContextComparison, ContextPair, PhaseEOutput
from app.domain.phase_f import PhaseFOutput
from app.domain.phase_g_args import PhaseGArgs
from app.domain.verification_result import EvidenceItem, VerificationFinding
from app.services.phase_g_pipeline import run

CLAIM = PhaseBOutput(
    structured_claim=StructuredClaim(
        claim="This photo shows the 2023 Turkey earthquake.",
        entities=["Turkey"],
        location="Turkey",
        claim_type="claim_about_media",
    ),
    claims=["This photo shows the 2023 Turkey earthquake."],
)

ORIGINAL = SourceContext(
    date="2015-04-25",
    location="Kathmandu, Nepal",
    event="April 2015 Nepal earthquake",
    caption="Nepal earthquake footage",
    publisher="Reuters Pictures",
)


def _trail() -> SourceTrail:
    nodes = [
        TrailNode(
            id="src_origin",
            label="Reuters archive",
            kind="origin",
            domain="pictures.reuters.com",
            source_id="src_origin",
            context=ORIGINAL,
        ),
        TrailNode(
            id="src_fc1",
            label="AP Fact Check",
            kind="factcheck",
            domain="apnews.com",
            source_id="src_fc1",
        ),
        TrailNode(
            id="src_fc2",
            label="AFP Fact Check",
            kind="factcheck",
            domain="factcheck.afp.com",
            source_id="src_fc2",
        ),
    ]
    return SourceTrail(nodes=nodes, groups=[])


def _comparisons():
    return [
        ContextComparison(
            dimension="date",
            original="2015-04-25",
            current="2023-02-06",
            change_type="mismatch",
        ),
        ContextComparison(
            dimension="location",
            original="Kathmandu, Nepal",
            current="Turkey",
            change_type="mismatch",
        ),
        ContextComparison(
            dimension="caption",
            original="Nepal earthquake footage",
            current="Moment of the 2023 Turkey earthquake",
            change_type="reframing",
        ),
    ]


def _finding(dimension, evidence=None) -> VerificationFinding:
    return VerificationFinding(
        dimension=dimension,
        original="2015-04-25",
        current="2023-02-06",
        change_type="mismatch",
        evidence=evidence or [],
        evidence_summary="summary",
    )


def _primary(source_id="src_origin", domain="pictures.reuters.com") -> EvidenceItem:
    return EvidenceItem(
        source_id=source_id,
        source_label="Reuters archive",
        domain=domain,
        evidence_type="PRIMARY",
        strength="STRONG",
        group_id="g_origin",
    )


def _supporting(source_id, domain) -> EvidenceItem:
    return EvidenceItem(
        source_id=source_id,
        source_label="Fact check",
        domain=domain,
        evidence_type="SUPPORTING",
        strength="MODERATE",
        group_id=f"g_{source_id}",
    )


def _args(
    *,
    origin_found: bool = True,
    findings: list[VerificationFinding] | None = None,
) -> PhaseGArgs:
    return PhaseGArgs(
        phase_b_output=CLAIM,
        phase_d_output=PhaseDOutput(trail=_trail()),
        phase_e_output=PhaseEOutput(
            original=ContextPair(),
            current=ContextPair(),
            comparisons=_comparisons(),
            origin_found=origin_found,
        ),
        phase_f_output=PhaseFOutput(findings=findings or []),
    )


# --- no verdict ------------------------------------------------------------


def test_g_output_has_no_verdict_fields():
    output = run(_args(findings=[_finding("date", [_primary()])]))
    dump = output.model_dump()
    assert "assessment" not in dump
    assert "verdict" not in dump


def test_boundary_is_fixed_and_present():
    output = run(_args(findings=[_finding("date", [_primary()])]))
    assert "does not declare whether this claim is true or false" in output.boundary.no_verdict
    assert "wanted to deceive" in output.boundary.no_intent
    assert "for you to judge" in output.boundary.significance_is_yours


# --- context changes -------------------------------------------------------


def test_context_changes_produce_one_statement_per_finding():
    findings = [
        _finding("date", [_primary()]),
        _finding("location", [_primary(), _supporting("src_fc1", "apnews.com")]),
    ]
    output = run(_args(findings=findings))
    assert [s.kind for s in output.statements] == ["context_change", "context_change"]
    assert all("changed from" in s.text for s in output.statements)
    assert output.statements[0].text == (
        "The date changed from '2015-04-25' to '2023-02-06'."
    )


def test_guided_question_names_the_changed_dimensions():
    findings = [_finding("date", [_primary()]), _finding("location", [_primary()])]
    output = run(_args(findings=findings))
    assert "date, location" in output.guidedQuestion
    assert "matter for what this media is being used to say" in output.guidedQuestion


def test_uncertainties_flag_unsupported_changes():
    output = run(_args(findings=[_finding("date", [])]))
    assert output.uncertainties == ["No evidence supports the date change."]


def test_uncertainties_flag_conflicting_evidence():
    evidence = [_primary(), _supporting("src_fc1", "apnews.com")]
    evidence.append(
        EvidenceItem(
            source_id="src_fc3",
            source_label="Disputed blog",
            domain="blog.example.com",
            evidence_type="CONFLICTING",
            strength="WEAK",
        )
    )
    output = run(_args(findings=[_finding("date", evidence)]))
    assert output.uncertainties == ["Conflicting evidence exists for the date change."]


# --- benign reuse ----------------------------------------------------------


def test_benign_path_reports_consistent_context():
    output = run(_args(findings=[]))
    assert len(output.statements) == 1
    statement = output.statements[0]
    assert statement.kind == "context_consistent"
    assert "context is consistent" in statement.text
    assert output.guidedQuestion == "Is the claim itself accurate?"
    assert "does not verify the claim's accuracy" in output.uncertainties[0]


# --- insufficient origin ---------------------------------------------------


def test_insufficient_origin_path():
    output = run(_args(origin_found=False, findings=[]))
    assert len(output.statements) == 1
    statement = output.statements[0]
    assert statement.kind == "provenance"
    assert statement.confidence == "LOW"
    assert "could not" in statement.text
    assert statement.basis == "E origin_found=False"
    assert "reliable earlier version" in output.uncertainties[0]
    assert "first appeared" in output.guidedQuestion


# --- evidence-strength -> confidence ---------------------------------------


def test_confidence_high_requires_two_primary_domains():
    evidence = [_primary("src_o1", "pictures.reuters.com"), _primary("src_o2", "gettyimages.com")]
    output = run(_args(findings=[_finding("date", evidence)]))
    assert output.statements[0].confidence == "HIGH"


def test_confidence_moderate_with_primary_plus_supporting():
    evidence = [_primary(), _supporting("src_fc1", "apnews.com")]
    output = run(_args(findings=[_finding("date", evidence)]))
    assert output.statements[0].confidence == "MODERATE"


def test_confidence_moderate_with_two_supporting_domains():
    evidence = [_supporting("src_fc1", "apnews.com"), _supporting("src_fc2", "factcheck.afp.com")]
    output = run(_args(findings=[_finding("date", evidence)]))
    assert output.statements[0].confidence == "MODERATE"


def test_confidence_low_with_single_supporting():
    evidence = [_supporting("src_fc1", "apnews.com")]
    output = run(_args(findings=[_finding("date", evidence)]))
    assert output.statements[0].confidence == "LOW"


def test_confidence_low_with_conflicting_evidence():
    evidence = [
        _primary(),
        _supporting("src_fc1", "apnews.com"),
        EvidenceItem(
            source_id="src_fc3",
            source_label="Disputed blog",
            domain="blog.example.com",
            evidence_type="CONFLICTING",
            strength="WEAK",
        ),
    ]
    output = run(_args(findings=[_finding("date", evidence)]))
    assert output.statements[0].confidence == "LOW"


# --- traceability ----------------------------------------------------------


def test_statements_are_traceable_to_findings():
    findings = [
        _finding("date", [_primary()]),
        _finding("location", [_primary(), _supporting("src_fc1", "apnews.com")]),
    ]
    output = run(_args(findings=findings))
    for statement, finding in zip(output.statements, findings):
        assert finding.dimension in statement.basis
        assert "primary" in statement.basis
        assert "supporting" in statement.basis
        assert "domains" in statement.basis


def test_benign_and_insufficient_statements_carry_basis():
    benign = run(_args(findings=[]))
    assert "E:" in benign.statements[0].basis
    insufficient = run(_args(origin_found=False, findings=[]))
    assert insufficient.statements[0].basis == "E origin_found=False"


# --- determinism -----------------------------------------------------------


def test_g_is_deterministic():
    findings = [_finding("date", [_primary(), _supporting("src_fc1", "apnews.com")])]
    first = run(_args(findings=findings))
    second = run(_args(findings=findings))
    assert first.model_dump() == second.model_dump()
