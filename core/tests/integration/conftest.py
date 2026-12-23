import os

import pytest
from sqlalchemy import create_engine, delete
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.models import Node, Task


@pytest.fixture
def session_factory():
    database_url = os.environ.get(
        "TEST_DATABASE_URL",
        "mysql+pymysql://platform:platform@127.0.0.1:3306/compute_platform_test",
    )
    engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory.begin() as session:
        session.execute(delete(Task))
        session.execute(delete(Node))
    yield factory
    engine.dispose()


@pytest.fixture
def session(session_factory):
    with session_factory() as session:
        yield session
