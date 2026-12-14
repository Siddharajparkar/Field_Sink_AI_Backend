from sqlalchemy.engine import make_url

from tests.support import database_url_for_role


def test_database_url_for_role_preserves_connection_options():
    url = database_url_for_role(
        "postgresql://admin:secret@localhost:5432/scratch?sslmode=require",
        "app",
    )

    parsed = make_url(url)
    assert parsed.username == "app"
    assert parsed.password == "x"
    assert parsed.host == "localhost"
    assert parsed.port == 5432
    assert parsed.database == "scratch"
    assert parsed.query == {"sslmode": "require"}
