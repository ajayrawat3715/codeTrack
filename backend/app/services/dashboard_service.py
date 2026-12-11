"""Read-only dashboard aggregation service.

Reads exclusively from PostgreSQL/SQLite; never triggers live platform HTTP calls.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.tables import (
    Contest,
    DailyActivity,
    PlatformAccount,
    Snapshot,
    Submission,
)
from app.schemas.dashboard import (
    ContestPoint,
    DashboardResponse,
    DifficultySummary,
    HeatmapDay,
    PlatformRatingSeries,
    PlatformStatusCard,
    RecentSubmissionItem,
    StreakSummary,
    TopicStat,
)


def compute_streaks(activity_counts: dict[date, int], today: date) -> StreakSummary:
    """Compute current and longest active day streaks from daily submission counts."""
    active_days = sorted(day for day, count in activity_counts.items() if count > 0)
    if not active_days:
        return StreakSummary(current_streak=0, longest_streak=0)

    # Longest streak across all recorded activity days
    longest = 1
    run = 1
    for i in range(1, len(active_days)):
        if active_days[i] == active_days[i - 1] + timedelta(days=1):
            run += 1
            if run > longest:
                longest = run
        else:
            run = 1

    # Current streak: active today, or active yesterday (streak still alive today)
    active_set = set(active_days)
    cursor = today if today in active_set else (today - timedelta(days=1))
    current = 0
    while cursor in active_set:
        current += 1
        cursor -= timedelta(days=1)

    return StreakSummary(current_streak=current, longest_streak=longest)


async def build_dashboard(db: AsyncSession, user_id: str) -> DashboardResponse:
    """Assemble the aggregated dashboard strictly from persisted database rows."""
    settings = get_settings()
    now = datetime.now(tz=UTC)
    today = now.date()
    stale_cutoff = now - timedelta(hours=settings.STALE_AFTER_HOURS)

    accounts = list(
        (
            await db.execute(
                select(PlatformAccount)
                .where(PlatformAccount.user_id == user_id)
                .order_by(PlatformAccount.platform.asc())
            )
        ).scalars()
    )

    total_solved = 0
    diff_easy = 0
    diff_medium = 0
    diff_hard = 0
    diff_unknown = 0

    platform_cards: list[PlatformStatusCard] = []
    rating_series: list[PlatformRatingSeries] = []
    aggregated_activity: dict[date, int] = {}
    recent_subs: list[RecentSubmissionItem] = []
    tag_buckets: dict[str, dict[str, int | list[int]]] = {}
    start_date = today - timedelta(days=364)

    account_ids = [acc.id for acc in accounts]
    latest_snap_by_acc: dict[str, Snapshot] = {}
    contests_by_acc: dict[str, list[Contest]] = {}
    subs_by_acc: dict[str, list[Submission]] = {}

    if account_ids:
        all_snaps = (
            await db.execute(
                select(Snapshot)
                .where(Snapshot.account_id.in_(account_ids))
                .order_by(Snapshot.account_id.asc(), desc(Snapshot.date))
            )
        ).scalars()
        for snap in all_snaps:
            if snap.account_id not in latest_snap_by_acc:
                latest_snap_by_acc[snap.account_id] = snap

        all_contests = (
            await db.execute(
                select(Contest)
                .where(Contest.account_id.in_(account_ids))
                .order_by(Contest.date.asc())
            )
        ).scalars()
        for contest in all_contests:
            contests_by_acc.setdefault(contest.account_id, []).append(contest)

        all_days = (
            await db.execute(
                select(DailyActivity).where(
                    DailyActivity.account_id.in_(account_ids),
                    DailyActivity.activity_date >= start_date,
                )
            )
        ).scalars()
        for day_row in all_days:
            aggregated_activity[day_row.activity_date] = (
                aggregated_activity.get(day_row.activity_date, 0) + day_row.submission_count
            )

        all_subs_rows = (
            await db.execute(
                select(Submission)
                .where(Submission.account_id.in_(account_ids))
                .order_by(desc(Submission.solved_at))
            )
        ).scalars()
        for sub in all_subs_rows:
            subs_by_acc.setdefault(sub.account_id, []).append(sub)

    for acc in accounts:
        latest_snap = latest_snap_by_acc.get(acc.id)

        solved = latest_snap.solved_count if latest_snap else 0
        rating = latest_snap.rating if latest_snap else None
        max_rating = latest_snap.max_rating if latest_snap else None

        if latest_snap:
            total_solved += latest_snap.solved_count
            diff_easy += latest_snap.easy_count
            diff_medium += latest_snap.medium_count
            diff_hard += latest_snap.hard_count
            known_sum = latest_snap.easy_count + latest_snap.medium_count + latest_snap.hard_count
            diff_unknown += max(0, latest_snap.solved_count - known_sum)

        last_synced = acc.last_synced_at
        if last_synced and last_synced.tzinfo is None:
            last_synced = last_synced.replace(tzinfo=UTC)

        is_stale = acc.sync_status in ("stale", "error") or (
            acc.verified and last_synced is not None and last_synced < stale_cutoff
        )

        platform_cards.append(
            PlatformStatusCard(
                account_id=acc.id,
                platform=acc.platform,
                username=acc.username,
                verified=acc.verified,
                solved_count=solved,
                rating=rating,
                max_rating=max_rating,
                sync_status=acc.sync_status,
                is_stale=is_stale,
                last_synced_at=last_synced,
                last_error=acc.last_error,
            )
        )

        # Contest rating history per platform
        contests = contests_by_acc.get(acc.id, [])
        rating_series.append(
            PlatformRatingSeries(
                platform=acc.platform,
                username=acc.username,
                current_rating=rating,
                max_rating=max_rating,
                history=[
                    ContestPoint(
                        contest_name=c.contest_name,
                        date=c.date,
                        rating=c.rating_after,
                        rating_change=c.rating_change,
                        rank=c.rank,
                    )
                    for c in contests
                ],
            )
        )

        # All submissions for recent list + topic tag analytics
        all_subs = subs_by_acc.get(acc.id, [])
        for sub in all_subs[:10]:
            recent_subs.append(
                RecentSubmissionItem(
                    platform=acc.platform,
                    problem_id=sub.problem_id,
                    problem_title=sub.problem_title,
                    problem_url=sub.problem_url,
                    difficulty=sub.difficulty,
                    platform_rating=sub.platform_rating,
                    tags=sub.tags,
                    solved_at=sub.solved_at,
                )
            )
        for sub in all_subs:
            for raw_tag in sub.tags:
                tag = raw_tag.strip().lower()
                if not tag:
                    continue
                bucket = tag_buckets.setdefault(
                    tag,
                    {"solved": 0, "easy": 0, "medium": 0, "hard": 0, "ratings": []},
                )
                bucket["solved"] = int(bucket["solved"]) + 1
                if sub.difficulty in ("easy", "medium", "hard"):
                    bucket[sub.difficulty] = int(bucket[sub.difficulty]) + 1
                if sub.platform_rating is not None:
                    ratings_list = bucket["ratings"]
                    assert isinstance(ratings_list, list)
                    ratings_list.append(sub.platform_rating)

    # Full 365-day calendar series (oldest -> today)
    start_date = today - timedelta(days=364)
    heatmap = [
        HeatmapDay(
            date=start_date + timedelta(days=offset),
            count=aggregated_activity.get(start_date + timedelta(days=offset), 0),
        )
        for offset in range(365)
    ]

    streaks = compute_streaks(aggregated_activity, today)
    recent_subs.sort(key=lambda s: s.solved_at, reverse=True)

    topic_analytics: list[TopicStat] = []
    for tag, b in tag_buckets.items():
        solved_cnt = int(b["solved"])
        ratings = b["ratings"]
        assert isinstance(ratings, list)
        avg_r = round(sum(ratings) / len(ratings)) if ratings else None
        if solved_cnt >= 10 or (solved_cnt >= 5 and (avg_r or 0) >= 1400):
            strength: str = "strong"
        elif solved_cnt >= 4:
            strength = "developing"
        else:
            strength = "weak"
        topic_analytics.append(
            TopicStat(
                tag=tag,
                solved_count=solved_cnt,
                easy_count=int(b["easy"]),
                medium_count=int(b["medium"]),
                hard_count=int(b["hard"]),
                avg_rating=avg_r,
                strength=strength,  # type: ignore[arg-type]
            )
        )
    topic_analytics.sort(key=lambda t: (-t.solved_count, t.tag))

    return DashboardResponse(
        total_solved=total_solved,
        difficulty_breakdown=DifficultySummary(
            easy=diff_easy,
            medium=diff_medium,
            hard=diff_hard,
            unknown=diff_unknown,
            total=total_solved,
        ),
        platforms=platform_cards,
        rating_series=rating_series,
        heatmap=heatmap,
        streaks=streaks,
        recent_submissions=recent_subs[:15],
        topic_analytics=topic_analytics[:24],
    )
