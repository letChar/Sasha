"""History timestamp index, reversible without data loss."""
from alembic import op

revision = '002'
down_revision = '001'


def upgrade():
    op.create_index('ix_operations_created_at', 'operations', ['created_at'])


def downgrade():
    op.drop_index('ix_operations_created_at', table_name='operations')
