from src import __version__


def test_version_is_semantic_and_shown_by_the_api():
    assert len(__version__.split(".")) == 3 and all(p.isdigit() for p in __version__.split("."))
    from src.api import create_app
    client = create_app().test_client()
    assert client.get("/api/health").get_json()["version"] == __version__
