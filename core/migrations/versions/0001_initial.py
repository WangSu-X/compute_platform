import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.mysql import DATETIME

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "nodes",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("gpu_count", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "tasks",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("gpu_count", sa.Integer(), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("status", sa.Enum("QUEUED", "RUNNING", "COMPLETED", "CANCELED", name="taskstatus", native_enum=False), nullable=False),
        sa.Column("node_id", sa.BigInteger(), nullable=True),
        sa.Column("gpu_indices", sa.JSON(), nullable=True),
        sa.Column("created_at", DATETIME(fsp=3), nullable=False),
        sa.Column("started_at", DATETIME(fsp=3), nullable=True),
        sa.Column("finished_at", DATETIME(fsp=3), nullable=True),
        sa.ForeignKeyConstraint(["node_id"], ["nodes.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_status_created", "tasks", ["status", "created_at", "id"])
    op.bulk_insert(sa.table("nodes", sa.column("name", sa.String), sa.column("gpu_count", sa.Integer)),
                   [{"name": "node-a", "gpu_count": 4}, {"name": "node-b", "gpu_count": 2}])


def downgrade() -> None:
    op.drop_index("idx_status_created", table_name="tasks")
    op.drop_table("tasks")
    op.drop_table("nodes")
