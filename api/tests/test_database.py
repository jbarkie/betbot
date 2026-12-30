from shared.database import connect_to_db


def test_sessions_share_one_engine():
    """A new engine per session would mean a new database connection per session."""
    first, second = connect_to_db(), connect_to_db()
    try:
        assert first is not second
        assert first.get_bind() is second.get_bind()
    finally:
        first.close()
        second.close()
