import pytest
from pydantic import ValidationError

from app.ingestion.sources import get_sources_for_config
from app.services.report_service import _apply_report_configuration
from app.schemas.client_configuration import (
    ClientConfiguration,
    ReportConfiguration,
    RiskConfiguration,
)


def make_config(name: str, alias: str, topic: str, *, critical: int) -> ClientConfiguration:
    return ClientConfiguration(
        company_id=1,
        company_name=name,
        aliases=[name, alias],
        monitoring_topics=[topic],
        competitors=["Configured Competitor"],
        geographies=["United States"],
        regulators=["SEC"],
        sources={"official_sources": ["https://example.com/feed.xml"]},
        risk={"medium_threshold": 35, "high_threshold": 55, "critical_threshold": critical},
        alerts={},
        reports={},
        features={},
        branding={},
    )


def test_defaults_are_safe_and_validate_known_report_sections():
    config = make_config("Demo Client A", "Demo A", "regulation", critical=80)

    assert config.risk.medium_threshold == 35
    assert config.features.risk_enabled is True
    assert "risk" in config.reports.enabled_sections
    assert len(get_sources_for_config(config)) == 3


def test_different_clients_produce_different_source_queries():
    client_a = make_config("Demo Client A", "Alpha", "regulation", critical=80)
    client_b = make_config("Demo Client B", "Beta", "cybersecurity", critical=70)

    sources_a = get_sources_for_config(client_a)
    sources_b = get_sources_for_config(client_b)

    assert sources_a[0].url != sources_b[0].url
    assert "Alpha" in sources_a[0].url
    assert "Beta" in sources_b[0].url
    assert sources_a[1].query != sources_b[1].query


def test_risk_thresholds_require_strict_order():
    with pytest.raises(ValidationError):
        RiskConfiguration(medium_threshold=60, high_threshold=60, critical_threshold=80)


@pytest.mark.parametrize(("score", "expected"), [
    (56.99, "low"), (57, "medium"), (57.01, "medium"),
    (98.99, "medium"), (99, "high"), (99.01, "high"),
    (99.99, "high"), (100, "critical"),
])
def test_custom_risk_boundaries(score, expected):
    from app.services.risk_rule_service import risk_level_from_score

    from app.schemas.client_configuration import StoredRiskConfiguration
    settings = StoredRiskConfiguration(medium_threshold=57, high_threshold=99, critical_threshold=100)
    assert risk_level_from_score(score, settings) == expected


def test_report_sections_reject_unknown_keys():
    with pytest.raises(ValidationError):
        ReportConfiguration(enabled_sections=["unsupported"])


def test_report_renderer_input_honors_disabled_sections():
    report = {
        "articles": [{"article_id": 1}],
        "sentiment": {"negative": 1},
        "risk": {"high": 1},
        "metrics": [{"label": "Articles", "value": 1}],
        "executive_summary": "summary",
        "report_configuration": {
            "enabled_sections": ["executive_summary", "risk"],
        },
    }

    configured = _apply_report_configuration(report)

    assert configured["executive_summary"] == "summary"
    assert configured["risk"] == {"high": 1}
    assert configured["articles"] == []
    assert configured["sentiment"] == {}
    assert configured["metrics"] == []


@pytest.mark.parametrize("values", [(17,65,85),(40,65,93),(40,40,80),(45,44,80),(40,65,65),
                                     (98,99,100),(40,65.5,80),("40",65,80)])
def test_unreachable_threshold_write_rejected(values):
    from app.schemas.client_configuration import ClientConfigurationUpdate
    with pytest.raises(ValidationError):
        ClientConfigurationUpdate(risk=dict(zip(("medium_threshold","high_threshold","critical_threshold"),values)))


def test_attainable_risk_range():
    from app.services.risk_rule_service import calculate_risk, PRIORITY_SCORES, URGENCY_SCORES
    scores = {calculate_risk(event_type="other",topic_priority=p,urgency=u,confidence=c/100).risk_score
              for p in PRIORITY_SCORES for u in URGENCY_SCORES for c in range(101)}
    assert (min(scores),max(scores))==(18,92)
    assert set(range(18,93)) <= scores
    RiskConfiguration(medium_threshold=18,high_threshold=65,critical_threshold=92)


def test_partial_threshold_write_rejected():
    from app.schemas.client_configuration import ClientConfigurationUpdate
    with pytest.raises(ValidationError):
        ClientConfigurationUpdate(risk={"high_threshold": 70})


@pytest.mark.parametrize(("score","level"),[(39.99,"low"),(40,"medium"),(64.99,"medium"),
                                         (65,"high"),(84.99,"high"),(85,"critical"),(92,"critical")])
def test_approved_policy_boundaries(score, level):
    from app.services.risk_rule_service import risk_level_from_score
    from app.schemas.client_configuration import ClientConfigurationUpdate
    policy=ClientConfigurationUpdate(risk={"medium_threshold":40,"high_threshold":65,"critical_threshold":85})
    assert risk_level_from_score(score, policy.risk)==level


@pytest.mark.asyncio
@pytest.mark.parametrize("version", [None, "stale"])
async def test_stale_policy_cannot_mutate_or_audit(version):
    from datetime import datetime, timezone
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from app.services.client_configuration_service import ConfigurationConflict, update_client_config
    from app.schemas.client_configuration import ClientConfigurationUpdate

    db = AsyncMock()
    row = SimpleNamespace(updated_at=datetime.now(timezone.utc), risk=None)
    db.scalar.side_effect = [object(), row]
    patch = ClientConfigurationUpdate(expected_version=version, risk={
        "medium_threshold": 45, "high_threshold": 65, "critical_threshold": 85
    })
    with pytest.raises(ConfigurationConflict):
        await update_client_config(db, 3, patch, actor="fixture")
    assert row.risk is None
    db.execute.assert_not_awaited()
    db.commit.assert_not_awaited()


def test_saved_cutoffs_with_attainable_scores():
    from app.services.risk_rule_service import calculate_risk, PRIORITY_SCORES, URGENCY_SCORES
    policy = RiskConfiguration(medium_threshold=45, high_threshold=70, critical_threshold=90)
    levels = {}
    for priority in PRIORITY_SCORES:
        for urgency in URGENCY_SCORES:
            for step in range(101):
                result = calculate_risk(event_type="other", topic_priority=priority, urgency=urgency,
                                        confidence=step/100, risk_configuration=policy)
                levels[result.risk_score] = result.risk_level
    assert [levels[s] for s in (18,44,45,60,70,80,90,92)] == [
        "low", "low", "medium", "medium", "high", "high", "critical", "critical"
    ]
