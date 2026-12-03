from pathlib import Path


def test_version_051_and_changelog():
    from bifrost_app import __version__

    root = Path(__file__).resolve().parent.parent
    assert __version__ >= "0.51.0"
    log = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [0.51.0] – 2026-12-03" in log
    assert log == (root / "bifrost" / "CHANGELOG.md").read_text(encoding="utf-8")
    docs = (root / "bifrost" / "DOCS.md").read_text(encoding="utf-8")
    assert "### New in 0.51" in docs and "### Neu in 0.51" in docs
    return  # 0.52: the card version moved on
    card = (root / "custom_components" / "bifrost_bridge" / "frontend" / "bifrost-floor-card.js").read_text(encoding="utf-8")
    assert 'const CARD_VERSION = "0.51.0"' in card
