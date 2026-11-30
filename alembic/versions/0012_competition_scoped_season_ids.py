"""Make football-data.org season identifiers competition-scoped.

Revision ID: 0012_season_comp_scope
Revises: 0011_partner_campaign_compliance
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0012_season_comp_scope"
down_revision: str | None = "0011_partner_campaign_compliance"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    mappings = sa.Table("external_id_mappings", sa.MetaData(), autoload_with=bind)
    seasons = sa.Table("seasons", sa.MetaData(), autoload_with=bind)
    competition_mapping = mappings.alias("competition_mapping")
    rows = list(
        bind.execute(
            sa.select(
                mappings.c.id,
                competition_mapping.c.external_id.label("competition_external_id"),
                seasons.c.start_date,
            )
            .select_from(
                mappings.join(seasons, mappings.c.entity_id == seasons.c.id).join(
                    competition_mapping,
                    sa.and_(
                        competition_mapping.c.provider == mappings.c.provider,
                        competition_mapping.c.entity_type == "competition",
                        competition_mapping.c.entity_id == seasons.c.competition_id,
                    ),
                )
            )
            .where(
                mappings.c.provider == "football-data-org",
                mappings.c.entity_type == "season",
            )
        ).mappings()
    )
    for row in rows:
        start_date = row["start_date"]
        year = start_date.year if hasattr(start_date, "year") else int(str(start_date)[:4])
        bind.execute(
            sa.update(mappings)
            .where(mappings.c.id == row["id"])
            .values(external_id=f"{row['competition_external_id']}:{year}")
        )


def downgrade() -> None:
    # Reverting to year-only identifiers would reintroduce cross-competition collisions.
    pass
