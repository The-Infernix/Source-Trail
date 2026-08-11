from app.domain.context import SourceContext
from app.domain.phase_d import PhaseDOutput, SourceTrail, TrailNode
from app.domain.phase_e import ContextComparison, ContextPair, PhaseEOutput
from app.domain.phase_f_args import PhaseFArgs
from app.domain.source import SourceGroup
from app.services.phase_f_pipeline import run

ORIGINAL = SourceContext(
    date="2014-03-30",
    location="Oso, Washington, United States",
    event="Oso (SR 530) mudslide",
    caption="Rescue dog Tryon at the Oso decontamination area.",
    publisher="Reuters Pictures",
    photographer="Rick Wilking (Reuters)",
)


def _trail(with_origin=True):
    nodes = []
    if with_origin:
        nodes.append(
            TrailNode(
                id="src_origin",
                label="Reuters archive",
                kind="origin",
                domain="pictures.reuters.com",
                source_id="src_origin",
                context=ORIGINAL,
            )
        )
    nodes += [
        TrailNode(
            id="src_reuters_fc",
            label="Reuters Fact Check",
            kind="factcheck",
            domain="reuters.com",
            source_id="src_reuters_fc",
        ),
        TrailNode(
            id="src_ap",
            label="AP Fact Check",
            kind="factcheck",
            domain="apnews.com",
            source_id="src_ap",
        ),
    ]
    groups = [
        SourceGroup(id="g_reuters", source_ids=["src_origin", "src_reuters_fc"], note="reuters"),
        SourceGroup(id="g_ap", source_ids=["src_ap"], note="ap"),
    ]
    return SourceTrail(nodes=nodes, groups=groups)


def _comparisons():
    return [
        ContextComparison(
            dimension="date",
            original="2014-03-30",
            current="2023-02-06",
            change_type="mismatch",
        ),
        ContextComparison(
            dimension="caption",
            original="Rescue dog Tryon at the Oso decontamination area.",
            current="This hero dog saved 10 lives.",
            change_type="reframing",
        ),
        ContextComparison(
            dimension="publisher",
            original="Reuters Pictures",
            current="Viral social-media post",
            change_type="same",
        ),
    ]


def _args():
    return PhaseFArgs(
        phase_d_output=PhaseDOutput(trail=_trail()),
        phase_e_output=PhaseEOutput(
            original=ContextPair(),
            current=ContextPair(),
            comparisons=_comparisons(),
        ),
    )


def test_only_changed_dimensions_become_findings():
    output = run(_args())
    assert [f.dimension for f in output.findings] == ["date", "caption"]
    assert all(f.change_type != "same" for f in output.findings)


def test_origin_is_primary_strong_evidence():
    output = run(_args())
    date_finding = next(f for f in output.findings if f.dimension == "date")
    origin = date_finding.evidence[0]
    assert origin.evidence_type == "PRIMARY"
    assert origin.strength == "STRONG"
    assert origin.source_id == "src_origin"


def test_factchecks_are_supporting_evidence():
    output = run(_args())
    date_finding = next(f for f in output.findings if f.dimension == "date")
    supporting = [e for e in date_finding.evidence if e.evidence_type == "SUPPORTING"]
    assert len(supporting) == 2
    assert all(e.strength == "MODERATE" for e in supporting)


def test_same_publisher_factcheck_is_not_independent():
    output = run(_args())
    date_finding = next(f for f in output.findings if f.dimension == "date")
    independent_groups = {
        e.group_id
        for e in date_finding.evidence
        if e.group_id and e.group_id != "g_reuters"
    }
    assert independent_groups == {"g_ap"}


def test_evidence_points_to_real_nodes():
    output = run(_args())
    node_ids = {n.id for n in _trail().nodes}
    for finding in output.findings:
        for item in finding.evidence:
            assert item.source_id in node_ids


def test_unsupported_findings_remain_unsupported():
    output = run(_args())
    for finding in output.findings:
        assert finding.evidence
        assert "independent publisher group" in finding.evidence_summary


def test_no_origin_yields_unsupported_findings():
    trail = SourceTrail(nodes=[], groups=[])
    output = run(
        PhaseFArgs(
            phase_d_output=PhaseDOutput(trail=trail),
            phase_e_output=_args().phase_e_output,
        )
    )
    assert output.findings
    for finding in output.findings:
        assert finding.evidence == []
        assert finding.evidence_summary == "No supporting evidence found for this change."
    assert any("No origin node" in note for note in output.notes)


def test_no_verdict_field():
    output = run(_args())
    dump = output.model_dump()
    assert "assessment" not in dump
    assert "verdict" not in dump


def test_deterministic_except_timestamp():
    a = run(_args())
    b = run(_args())
    assert a.model_dump(exclude={"verified_at"}) == b.model_dump(exclude={"verified_at"})
