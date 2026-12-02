"""Initial immutable relational schema."""
from alembic import op
import sqlalchemy as sa

revision = '001'
down_revision = None


def upgrade():
    op.create_table('users', sa.Column('id', sa.Integer, primary_key=True),
                    sa.Column('name', sa.String(100), nullable=False, unique=True),
                    sa.Column('sort_order', sa.String(4), nullable=False),
                    sa.CheckConstraint("sort_order IN ('asc', 'desc')"))
    op.create_table('matrices', sa.Column('id', sa.Integer, primary_key=True),
                    sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id'), nullable=False),
                    sa.Column('title', sa.String(100), nullable=False),
                    sa.Column('rows', sa.Integer, nullable=False),
                    sa.Column('columns', sa.Integer, nullable=False),
                    sa.CheckConstraint('rows > 0 AND columns > 0'))
    op.create_index('ix_matrices_user_id', 'matrices', ['user_id'])
    op.create_table('cells',
                    sa.Column('matrix_id', sa.Integer, sa.ForeignKey('matrices.id', ondelete='CASCADE'), primary_key=True),
                    sa.Column('row_no', sa.Integer, primary_key=True),
                    sa.Column('col_no', sa.Integer, primary_key=True),
                    sa.Column('value', sa.Float, nullable=False),
                    sa.CheckConstraint('row_no >= 0 AND col_no >= 0'))
    op.create_table('operations', sa.Column('id', sa.Integer, primary_key=True),
                    sa.Column('matrix_id', sa.Integer, sa.ForeignKey('matrices.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('min_row', sa.Integer, nullable=False),
                    sa.Column('max_row', sa.Integer, nullable=False),
                    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False))
    op.create_index('ix_operations_matrix_id', 'operations', ['matrix_id'])


def downgrade():
    for table in ('operations', 'cells', 'matrices', 'users'):
        op.drop_table(table)
