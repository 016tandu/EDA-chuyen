import pytest


@pytest.fixture(scope="session", autouse=True)
def portal_database(tmp_path_factory):
    path = tmp_path_factory.mktemp("analytics") / "test.sqlite3"
    with pytest.MonkeyPatch.context() as env:
        env.setenv("FRAUD_DATABASE_URL", "sqlite:///" + path.as_posix())
        yield
