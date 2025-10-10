"""Set default values for existing items

Revision ID: f25407aec7a2
Revises: 211d1fe6d912
Create Date: 2025-10-10 02:55:21.896633

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'f25407aec7a2'
down_revision = '211d1fe6d912'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 기존 아이템의 stock이 NULL인 경우 0으로 설정
    op.execute("""
        UPDATE items
        SET stock = 0
        WHERE stock IS NULL
    """)

    # 기존 아이템의 price가 NULL인 경우 1000.00으로 설정 (예시 기본값)
    op.execute("""
        UPDATE items
        SET price = 1000.00
        WHERE price IS NULL
    """)


def downgrade() -> None:
    # downgrade 시에는 데이터를 되돌리지 않음
    # 실제 프로덕션에서는 신중하게 결정해야 함
    pass