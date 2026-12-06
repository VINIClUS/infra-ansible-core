import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_version", ROOT / "tools/release/check_version.py")
check_version = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_version)


def make_repo(tmp_path: Path, version: str, changelog: str) -> Path:
    (tmp_path / "galaxy.yml").write_text(f"namespace: viniclus\nname: infra_core\nversion: {version}\n")
    (tmp_path / "CHANGELOG.md").write_text(changelog)
    return tmp_path


CHANGELOG = "# Changelog\n\n## 1.1.0 - 2026-12-10\n\n- nova coisa\n\n## 1.0.0 - 2026-12-06\n\n- inicial\n"


def test_matching_tag_returns_only_its_changelog_section(tmp_path):
    root = make_repo(tmp_path, "1.1.0", CHANGELOG)
    assert check_version.check(root, "1.1.0") == "- nova coisa"


def test_last_section_is_read_to_the_end_of_the_file(tmp_path):
    root = make_repo(tmp_path, "1.0.0", CHANGELOG)
    assert check_version.check(root, "1.0.0") == "- inicial"


@pytest.mark.parametrize("tag", ["v1.1.0", "1.1", "1.1.0-rc1", "01.1.0", "main"])
def test_tag_must_be_plain_semver(tmp_path, tag):
    root = make_repo(tmp_path, "1.1.0", CHANGELOG)
    with pytest.raises(ValueError, match="not X.Y.Z"):
        check_version.check(root, tag)


def test_tag_must_match_galaxy_version(tmp_path):
    root = make_repo(tmp_path, "1.0.0", CHANGELOG)
    with pytest.raises(ValueError, match="does not match galaxy.yml"):
        check_version.check(root, "1.1.0")


def test_changelog_needs_a_section_for_the_version(tmp_path):
    root = make_repo(tmp_path, "1.2.0", CHANGELOG)
    with pytest.raises(ValueError, match="no '## 1.2.0' section"):
        check_version.check(root, "1.2.0")


def test_main_writes_release_notes_and_refuses_mismatch(tmp_path, capsys):
    root = make_repo(tmp_path, "1.1.0", CHANGELOG)
    notes = tmp_path / "notes.md"
    assert check_version.main(["1.1.0", "--root", str(root), "--notes-out", str(notes)]) == 0
    assert notes.read_text() == "- nova coisa\n"
    assert check_version.main(["1.0.0", "--root", str(root)]) == 1
    assert "release refused" in capsys.readouterr().err


def test_repository_release_metadata_is_consistent():
    version = check_version.galaxy_version(ROOT)
    assert check_version.check(ROOT, version)
