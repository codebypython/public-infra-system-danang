"""Daily KPI rollup and pure report aggregation helpers."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any, TypeVar

from app.core.logging import get_logger

try:
    from app.workers.celery_app import celery_app
except ImportError:
    _Task = TypeVar("_Task", bound=Callable[..., Any])

    class _FallbackCeleryApp:
        """Preserve task functions when Celery is unavailable in unit tests."""

        @staticmethod
        def task(**options: Any) -> Callable[[_Task], _Task]:
            def decorator(func: _Task) -> _Task:
                return func

            return decorator

    celery_app = _FallbackCeleryApp()


logger = get_logger(__name__)


def _as_utc(value: datetime) -> datetime:
    """Normalize timestamps to UTC, treating naive timestamps as UTC."""
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def compute_daily_kpi_summary(
    reports: Sequence[Mapping[str, Any]],
    now: datetime | None = None,
) -> dict[str, Any]:
    """Compute KPI metrics for an already-selected reporting period.

    Resolution counts follow the resolved status. Resolution durations use
    reports with both created_at and resolved_at timestamps. An SLA breach
    occurs when the resolution time, or the current time for an unresolved
    report, is strictly later than sla_due_at.

    Percentages use all reports as their denominator, matching the analytics
    KPI endpoint. Reports without an SLA deadline do not count as breaches.
    """
    current_time = _as_utc(now) if now is not None else datetime.now(UTC)
    total_reports = len(reports)
    resolved = 0
    sla_breaches = 0
    total_resolve_hours = 0.0
    resolve_duration_count = 0
    by_status: Counter[str] = Counter()
    by_category: Counter[str] = Counter()

    for report in reports:
        status = str(report.get("status") or "unknown")
        category = str(
            report.get("category") or report.get("incident_type") or "unknown"
        )
        by_status[status] += 1
        by_category[category] += 1

        if status == "resolved":
            resolved += 1

        created_at = report.get("created_at")
        resolved_at = report.get("resolved_at")
        sla_due_at = report.get("sla_due_at")

        resolved_time = (
            _as_utc(resolved_at) if resolved_at is not None else None
        )

        if created_at is not None and resolved_time is not None:
            duration = resolved_time - _as_utc(created_at)
            total_resolve_hours += duration.total_seconds() / 3600.0
            resolve_duration_count += 1

        if sla_due_at is not None:
            effective_time = resolved_time or current_time
            if effective_time > _as_utc(sla_due_at):
                sla_breaches += 1

    resolution_rate = (
        round(resolved / total_reports * 100, 2) if total_reports else 0.0
    )
    sla_compliance_pct = (
        round((total_reports - sla_breaches) / total_reports * 100, 2)
        if total_reports
        else 100.0
    )
    avg_resolve_hours = (
        round(total_resolve_hours / resolve_duration_count, 2)
        if resolve_duration_count
        else 0.0
    )

    return {
        "total_reports": total_reports,
        "resolved": resolved,
        "resolution_rate": resolution_rate,
        "sla_breaches": sla_breaches,
        "sla_compliance_pct": sla_compliance_pct,
        "avg_resolve_hours": avg_resolve_hours,
        "by_status": dict(by_status),
        "by_category": dict(by_category),
    }


@celery_app.task(name="app.workers.tasks_kpi.rollup_daily_kpi")
def rollup_daily_kpi() -> int:
    """Stub: in production this writes to `analytics_daily` table for fast dashboards."""
    logger.info("kpi.rollup.placeholder")
    return 0
