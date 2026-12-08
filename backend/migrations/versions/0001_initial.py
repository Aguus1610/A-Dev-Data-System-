"""esquema inicial (NO ejecutado: ver PROJECT_STATUS). Se crea desde los modelos; las siguientes migraciones deben ser explícitas."""
from alembic import op
from app.models import Base

revision, down_revision = "0001", None
def upgrade(): Base.metadata.create_all(bind=op.get_bind())
def downgrade(): Base.metadata.drop_all(bind=op.get_bind())
