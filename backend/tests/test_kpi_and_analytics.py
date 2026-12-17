"""Unit tests for daily KPI aggregation and asset risk scoring."""

from datetime import UTC, datetime, timedelta

import pytest

from app.services.analytics import compute_asset_risk_score
from app.workers.tasks_kpi import compute_daily_kpi_summary


NOW = datetime(2025, 6, 15, 12, 0, tzinfo=UTC)


class TestComputeDailyKpiSummary:
    def test_empty_reports(self) -> None:
        summary = compute_daily_kpi_summary(reports=[])

        assert summary == {
            "total_reports": 0,
            "resolved": 0,
            "resolution_rate": 0.0,
            "sla_breaches": 0,
            "sla_compliance_pct": 100.0,
            "avg_resolve_hours": 0.0,
            "by_status": {},
            "by_category": {},
        }

    def test_mixed_reports(self) -> None:
        reports = [
            {
                "status": "resolved",
                "category": "pothole",
                "created_at": NOW - timedelta(hours=6),
                "resolved_at": NOW - timedelta(hours=4),
                "sla_due_at": NOW - timedelta(hours=3),
            },
            {
                "status": "resolved",
                "category": "streetlight",
                "created_at": NOW - timedelta(hours=8),
                "resolved_at": NOW - timedelta(hours=2),
                "sla_due_at": NOW - timedelta(hours=3),
            },
            {
                "status": "open",
                "category": "pothole",
                "created_at": NOW - timedelta(hours=5),
                "resolved_at": None,
                "sla_due_at": NOW - timedelta(hours=1),
            },
            {
                "status": "open",
                "category": "drainage",
                "created_at": NOW - timedelta(hours=1),
                "sla_due_at": NOW + timedelta(hours=2),
            },
            {
                "status": "in_progress",
                "incident_type": "streetlight",
                "created_at": NOW - timedelta(hours=3),
                "sla_due_at": None,
            },
            {},
        ]

        summary = compute_daily_kpi_summary(reports=reports, now=NOW)

        assert summary == {
            "total_reports": 6,
            "resolved": 2,
            "resolution_rate": 33.33,
            "sla_breaches": 2,
            "sla_compliance_pct": 66.67,
            "avg_resolve_hours": 4.0,
            "by_status": {
                "resolved": 2,
                "open": 2,
                "in_progress": 1,
                "unknown": 1,
            },
            "by_category": {
                "pothole": 2,
                "streetlight": 2,
                "drainage": 1,
                "unknown": 1,
            },
        }

    def test_category_and_status_fallbacks(self) -> None:
        reports = [
            {
                "status": "open",
                "category": "lighting",
                "incident_type": "electrical",
            },
            {"status": "open", "incident_type": "electrical"},
            {"status": None, "category": None, "incident_type": "lighting"},
            {"status": "", "category": ""},
            {},
        ]

        summary = compute_daily_kpi_summary(reports=reports, now=NOW)

        assert summary["by_category"] == {
            "lighting": 2,
            "electrical": 1,
            "unknown": 2,
        }
        assert summary["by_status"] == {"open": 2, "unknown": 3}
        assert summary["sla_breaches"] == 0
        assert summary["sla_compliance_pct"] == 100.0

    def test_average_uses_only_complete_timestamp_pairs(self) -> None:
        reports = [
            {
                "status": "resolved",
                "created_at": NOW - timedelta(hours=2, minutes=30),
                "resolved_at": NOW,
            },
            {
                "status": "resolved",
                "created_at": NOW - timedelta(hours=1, minutes=10),
                "resolved_at": NOW,
            },
            {"status": "resolved", "resolved_at": NOW},
            {"status": "resolved", "created_at": NOW - timedelta(hours=5)},
            {"status": "open", "created_at": NOW - timedelta(hours=10)},
        ]

        summary = compute_daily_kpi_summary(reports=reports, now=NOW)

        assert summary["resolved"] == 4
        assert summary["resolution_rate"] == 80.0
        assert summary["avg_resolve_hours"] == 1.83

    def test_resolution_status_and_duration_are_independent(self) -> None:
        reports = [
            {"status": "resolved"},
            {
                "status": "open",
                "created_at": NOW - timedelta(hours=3),
                "resolved_at": NOW - timedelta(hours=1),
            },
        ]

        summary = compute_daily_kpi_summary(reports=reports, now=NOW)

        assert summary["resolved"] == 1
        assert summary["resolution_rate"] == 50.0
        assert summary["avg_resolve_hours"] == 2.0

    def test_no_complete_resolution_timestamps(self) -> None:
        reports = [
            {"status": "open", "created_at": NOW - timedelta(days=1)},
            {"status": "resolved", "resolved_at": NOW},
        ]

        summary = compute_daily_kpi_summary(reports=reports, now=NOW)

        assert summary["avg_resolve_hours"] == 0.0

    def test_sla_deadline_is_strictly_exceeded(self) -> None:
        reports = [
            {
                "status": "resolved",
                "resolved_at": NOW - timedelta(hours=1),
                "sla_due_at": NOW - timedelta(hours=1),
            },
            {"status": "open", "sla_due_at": NOW},
            {
                "status": "open",
                "sla_due_at": NOW - timedelta(microseconds=1),
            },
            {"status": "open"},
        ]

        summary = compute_daily_kpi_summary(reports=reports, now=NOW)

        assert summary["sla_breaches"] == 1
        assert summary["sla_compliance_pct"] == 75.0

    @pytest.mark.parametrize("naive_created", [False, True])
    @pytest.mark.parametrize("naive_resolved", [False, True])
    @pytest.mark.parametrize("naive_due", [False, True])
    @pytest.mark.parametrize("naive_now", [False, True])
    def test_naive_and_utc_aware_timestamps(
        self,
        naive_created: bool,
        naive_resolved: bool,
        naive_due: bool,
        naive_now: bool,
    ) -> None:
        created_at = NOW - timedelta(hours=5)
        resolved_at = NOW - timedelta(hours=2)
        sla_due_at = NOW - timedelta(hours=1)

        if naive_created:
            created_at = created_at.replace(tzinfo=None)
        if naive_resolved:
            resolved_at = resolved_at.replace(tzinfo=None)
        if naive_due:
            sla_due_at = sla_due_at.replace(tzinfo=None)
        now = NOW.replace(tzinfo=None) if naive_now else NOW

        reports = [
            {
                "status": "resolved",
                "category": "lighting",
                "created_at": created_at,
                "resolved_at": resolved_at,
                "sla_due_at": sla_due_at,
            },
            {
                "status": "open",
                "category": "lighting",
                "created_at": created_at,
                "sla_due_at": sla_due_at,
            },
        ]

        summary = compute_daily_kpi_summary(reports=reports, now=now)

        assert summary == {
            "total_reports": 2,
            "resolved": 1,
            "resolution_rate": 50.0,
            "sla_breaches": 1,
            "sla_compliance_pct": 50.0,
            "avg_resolve_hours": 3.0,
            "by_status": {"resolved": 1, "open": 1},
            "by_category": {"lighting": 2},
        }


class TestComputeAssetRiskScore:
    def test_new_asset_has_zero_risk(self) -> None:
        score = compute_asset_risk_score(
            installed_at=NOW,
            last_maintained_at=NOW,
            recent_reports=0,
            now=NOW,
        )

        assert isinstance(score, float)
        assert score == 0.0

    def test_aged_asset_has_higher_risk_than_new_asset(self) -> None:
        new_score = compute_asset_risk_score(
            installed_at=NOW - timedelta(days=10),
            last_maintained_at=NOW,
            recent_reports=0,
            now=NOW,
        )
        aged_score = compute_asset_risk_score(
            installed_at=NOW - timedelta(days=3650),
            last_maintained_at=NOW,
            recent_reports=0,
            now=NOW,
        )

        assert new_score == 0.01
        assert aged_score == 3.65
        assert aged_score > new_score

    def test_unmaintained_asset_uses_age_as_maintenance_interval(self) -> None:
        installed_at = NOW - timedelta(days=1000)

        unmaintained_score = compute_asset_risk_score(
            installed_at=installed_at,
            last_maintained_at=None,
            recent_reports=0,
            now=NOW,
        )
        maintained_score = compute_asset_risk_score(
            installed_at=installed_at,
            last_maintained_at=NOW,
            recent_reports=0,
            now=NOW,
        )

        assert unmaintained_score == 3.0
        assert maintained_score == 1.0
        assert unmaintained_score > maintained_score

    def test_unknown_installation_date_defaults_to_365_days(self) -> None:
        score = compute_asset_risk_score(
            installed_at=None,
            last_maintained_at=None,
            recent_reports=0,
            now=NOW,
        )

        assert score == 1.095

    def test_overdue_maintenance_increases_risk(self) -> None:
        installed_at = NOW - timedelta(days=2000)

        recent_score = compute_asset_risk_score(
            installed_at=installed_at,
            last_maintained_at=NOW - timedelta(days=10),
            recent_reports=0,
            now=NOW,
        )
        overdue_score = compute_asset_risk_score(
            installed_at=installed_at,
            last_maintained_at=NOW - timedelta(days=730),
            recent_reports=0,
            now=NOW,
        )

        assert recent_score == 2.02
        assert overdue_score == 3.46
        assert overdue_score > recent_score

    def test_high_incident_count_increases_risk(self) -> None:
        installed_at = NOW - timedelta(days=365)
        last_maintained_at = NOW - timedelta(days=30)

        low_score = compute_asset_risk_score(
            installed_at=installed_at,
            last_maintained_at=last_maintained_at,
            recent_reports=1,
            now=NOW,
        )
        high_score = compute_asset_risk_score(
            installed_at=installed_at,
            last_maintained_at=last_maintained_at,
            recent_reports=100,
            now=NOW,
        )

        assert low_score == 0.925
        assert high_score == 50.425
        assert high_score > low_score

    @pytest.mark.parametrize("naive_installed", [False, True])
    @pytest.mark.parametrize("naive_maintained", [False, True])
    @pytest.mark.parametrize("naive_now", [False, True])
    def test_naive_and_utc_aware_timestamps(
        self,
        naive_installed: bool,
        naive_maintained: bool,
        naive_now: bool,
    ) -> None:
        installed_at = NOW - timedelta(days=1000)
        last_maintained_at = NOW - timedelta(days=90)

        if naive_installed:
            installed_at = installed_at.replace(tzinfo=None)
        if naive_maintained:
            last_maintained_at = last_maintained_at.replace(tzinfo=None)
        now = NOW.replace(tzinfo=None) if naive_now else NOW

        score = compute_asset_risk_score(
            installed_at=installed_at,
            last_maintained_at=last_maintained_at,
            recent_reports=4,
            now=now,
        )

        assert score == 3.18

    @pytest.mark.parametrize(
        ("installed_at", "last_maintained_at", "recent_reports", "expected"),
        [
            pytest.param(NOW, NOW, 0, 0.0, id="zero-risk"),
            pytest.param(NOW, NOW, -100, 0.0, id="negative-reports"),
            pytest.param(
                NOW + timedelta(days=365),
                NOW + timedelta(days=30),
                0,
                0.0,
                id="future-dates",
            ),
            pytest.param(
                NOW - timedelta(days=1000),
                NOW,
                -100,
                1.0,
                id="negative-reports-preserve-age-risk",
            ),
            pytest.param(NOW, NOW, 200, 100.0, id="exact-upper-bound"),
            pytest.param(NOW, NOW, 10000, 100.0, id="excessive-reports"),
            pytest.param(
                NOW - timedelta(days=50000),
                None,
                0,
                100.0,
                id="extremely-old-unmaintained-asset",
            ),
        ],
    )
    def test_score_bounds(
        self,
        installed_at: datetime,
        last_maintained_at: datetime | None,
        recent_reports: int,
        expected: float,
    ) -> None:
        score = compute_asset_risk_score(
            installed_at=installed_at,
            last_maintained_at=last_maintained_at,
            recent_reports=recent_reports,
            now=NOW,
        )

        assert isinstance(score, float)
        assert 0.0 <= score <= 100.0
        assert score == expected

    def test_default_now(self) -> None:
        score = compute_asset_risk_score(
            installed_at=None,
            last_maintained_at=None,
            recent_reports=2,
        )

        assert score == 2.095
