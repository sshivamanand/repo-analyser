from app.services.parser_service import _is_included, language_for, walk_source_files


def test_language_for_known_extensions():
    assert language_for("app/main.py") == "python"
    assert language_for("src/App.jsx") == "javascript"
    assert language_for("src/App.tsx") == "typescript"
    assert language_for("README.md") == "markdown"


def test_language_for_unknown_or_missing_extension_is_none():
    assert language_for("LICENSE") is None
    assert language_for("Makefile") is None
    assert language_for("image.psd") is None


def test_ignores_binary_and_asset_suffixes():
    assert _is_included("assets/logo.png") is False
    assert _is_included("dist/bundle.min.js") is False
    assert _is_included("fonts/icon.woff2") is False


def test_ignores_lockfiles_by_suffix_and_by_exact_filename():
    assert _is_included("yarn.lock") is False  # suffix match
    assert _is_included("frontend/package-lock.json") is False  # filename match, not suffix
    assert _is_included("backend/poetry.lock") is False


def test_includes_normal_source_files():
    assert _is_included("app/services/parser_service.py") is True
    assert _is_included("frontend/src/App.jsx") is True
    assert _is_included("README.md") is True


def test_walk_source_files_skips_ignored_directories(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("print('hi')\n")

    (tmp_path / "node_modules" / "pkg").mkdir(parents=True)
    (tmp_path / "node_modules" / "pkg" / "index.js").write_text("module.exports = {}\n")

    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text("[core]\n")

    files = walk_source_files(str(tmp_path))
    paths = {f.path for f in files}

    assert paths == {"src/main.py"}


def test_walk_source_files_skips_empty_files(tmp_path):
    (tmp_path / "empty.py").write_text("   \n\n")
    (tmp_path / "real.py").write_text("x = 1\n")

    files = walk_source_files(str(tmp_path))
    paths = {f.path for f in files}

    assert paths == {"real.py"}
