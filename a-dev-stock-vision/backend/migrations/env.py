import os
from alembic import context
from sqlalchemy import create_engine
from app.models import Base
url = os.getenv("DATABASE_URL", "sqlite:///./asv.db")
def run():
    with create_engine(url).connect() as c:
        context.configure(connection=c, target_metadata=Base.metadata)
        with context.begin_transaction(): context.run_migrations()
run()
