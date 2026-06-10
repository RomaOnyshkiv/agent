import pytest


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch):
    import urllib.request

    def _blocked(*args, **kwargs):
        raise RuntimeError(
            "Real network call attempted in test. Mock the relevant tool or client."
        )

    monkeypatch.setattr(urllib.request, "urlopen", _blocked)
