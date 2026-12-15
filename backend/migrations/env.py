from alembic import context
from sqlalchemy import create_engine

from app.config import database_url

with create_engine(database_url()).begin() as connection:
    context.configure(connection=connection)
    context.run_migrations()
