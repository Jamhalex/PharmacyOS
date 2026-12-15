from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import database_url

engine = create_engine(
    database_url(),
    pool_pre_ping=True,
    hide_parameters=True,
    connect_args={
        "options": "-c timezone=UTC -c lock_timeout=5000 -c statement_timeout=15000"
    },
)
Session = sessionmaker(engine)
