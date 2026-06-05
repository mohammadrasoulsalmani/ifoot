"""Seed demo tournament data."""

import asyncio
from datetime import datetime, timedelta

from sqlalchemy import select

from app.core.database import async_session_factory, init_db
from app.models.tournament import Tournament
from app.models.stage import Stage
from app.models.match import Match


async def seed():
    await init_db()
    async with async_session_factory() as session:
        from sqlalchemy import select
        existing = await session.execute(
            select(Tournament).where(Tournament.slug == "world-cup-2026")
        )
        if existing.scalar_one_or_none():
            print("Seed data already exists, skipping.")
            return

        tournament = Tournament(
            id="demo-tournament-id",
            name="FIFA World Cup 2026",
            slug="world-cup-2026",
            league="FIFA",
            description="Demo tournament with group stage and knockout rounds",
            status="active",
        )
        session.add(tournament)

        group_stage = Stage(
            name="Group Stage",
            tournament_id=tournament.id,
            entry_fee=500000,
            status="open",
            is_private=False,
        )
        knockout = Stage(
            name="Round of 16",
            tournament_id=tournament.id,
            entry_fee=750000,
            status="open",
            is_private=True,
            invite_code="KNOCKOUT",
        )
        session.add_all([group_stage, knockout])
        await session.flush()

        now = datetime.utcnow()
        matches = [
            Match(stage_id=group_stage.id, team_a="Brazil", team_b="Serbia", match_time=now + timedelta(days=1)),
            Match(stage_id=group_stage.id, team_a="France", team_b="Germany", match_time=now + timedelta(days=1, hours=3)),
            Match(stage_id=group_stage.id, team_a="Argentina", team_b="Mexico", match_time=now + timedelta(days=2)),
            Match(stage_id=group_stage.id, team_a="Spain", team_b="Japan", match_time=now + timedelta(days=2, hours=3)),
            Match(stage_id=knockout.id, team_a="Winner A", team_b="Runner B", match_time=now + timedelta(days=7)),
        ]
        session.add_all(matches)
        await session.commit()
        print("Seed complete:")
        print(f"  Tournament: {tournament.name} ({tournament.slug})")
        print(f"  Stages: {group_stage.name}, {knockout.name} (invite: KNOCKOUT)")
        print(f"  Matches: {len(matches)}")


if __name__ == "__main__":
    asyncio.run(seed())
