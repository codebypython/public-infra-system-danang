"""Pure asset risk scoring helpers (zero DB/GIS dependencies)."""

from __future__ import annotations

from datetime import UTC, datetime


def _as_utc(value: datetime) -> datetime:
    """Normalize timestamps to UTC, treating naive timestamps as UTC."""
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _asset_age_and_maintenance_days(
    installed_at: datetime | None,
    last_maintained_at: datetime | None,
    now: datetime,
) -> tuple[int, int]:
    """Calculate non-negative asset age and days since maintenance."""
    current_time = _as_utc(now)
    age_days = (
        max(0, (current_time - _as_utc(installed_at)).days)
        if installed_at is not None
        else 365
    )
    since_maint = (
        max(0, (current_time - _as_utc(last_maintained_at)).days)
        if last_maintained_at is not None
        else age_days
    )
    return age_days, since_maint


def compute_asset_risk_score(
    installed_at: datetime | None,
    last_maintained_at: datetime | None,
    recent_reports: int,
    now: datetime | None = None,
) -> float:
    """Compute a UTC-aware asset risk score bounded between 0.0 and 100.0."""
    current_time = _as_utc(now) if now is not None else datetime.now(UTC)
    age_days, since_maint = _asset_age_and_maintenance_days(
        installed_at,
        last_maintained_at,
        current_time,
    )
    report_count = max(0, int(recent_reports))
    risk = age_days * 0.001 + report_count * 0.5 + since_maint * 0.002
    return round(min(100.0, max(0.0, risk)), 3)
