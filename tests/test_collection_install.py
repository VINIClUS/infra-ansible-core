"""Install the collection the way consumers do: from a git tag, through requirements.yml."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_ROLES = {
    "backup_client",
    "cloudflare_access_application",
    "cloudinit_guest",
    "common_base",
    "container_runtime",
    "firewall_base",
    "github_actions_runner",
    "monitoring_agent",
    "network_router",
    "proxmox_backup_storage",
    "proxmox_change_guard",
    "proxmox_firewall",
    "proxmox_guest_network",
    "proxmox_guest_nic",
    "proxmox_guest_routes",
    "proxmox_lxc_guest",
    "proxmox_node_routes",
    "proxmox_readonly",
    "proxmox_router_vm",
    "proxmox_sdn",
    "ssh_hardening",
}
PUBLISHED = {"CHANGELOG.md", "FILES.json", "LICENSE", "MANIFEST.json", "README.md", "meta", "roles"}
DEFAULT_COLLECTION_PATHS = [str(Path.home() / ".ansible/collections"), "/usr/share/ansible/collections"]
GIT_ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, env=GIT_ENV, check=True, capture_output=True, text=True).stdout


def set_version(repo: Path, version: str) -> None:
    galaxy = repo / "galaxy.yml"
    text, count = re.subn(r"(?m)^version: .*$", f"version: {version}", galaxy.read_text(encoding="utf-8"))
    assert count == 1
    galaxy.write_text(text, encoding="utf-8")


def release(repo: Path, version: str, tag: str | None = None) -> None:
    """Commit galaxy.yml at version and tag it (the tag may deliberately differ)."""
    set_version(repo, version)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", f"release {version}")
    git(repo, "tag", tag or version)


def hermetic_env(tmp: Path, collections: str) -> dict:
    config = tmp / "empty.cfg"
    config.touch()
    (tmp / "no-roles").mkdir(exist_ok=True)
    # The external dependencies come from the CI lock, after the collection
    # under test, so that only this checkout can provide viniclus.infra_core.
    dependencies = os.environ.get("ANSIBLE_COLLECTIONS_PATH")
    return {
        **os.environ,
        "ANSIBLE_CONFIG": str(config),
        "ANSIBLE_COLLECTIONS_PATH": f"{collections}:{dependencies}" if dependencies else collections,
        "ANSIBLE_ROLES_PATH": str(tmp / "no-roles"),
    }


def install(tmp: Path, source: Path, version: str, dest: Path) -> dict:
    requirements = tmp / f"requirements-{version}.yml"
    requirements.write_text(
        f"collections:\n  - name: file://{source}\n    type: git\n    version: {version}\n", encoding="utf-8"
    )
    result = subprocess.run(
        ["ansible-galaxy", "collection", "install", "-r", str(requirements), "-p", str(dest), "--no-deps"],
        cwd=tmp, env=hermetic_env(tmp, str(dest)), capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    manifest = dest / "ansible_collections/viniclus/infra_core/MANIFEST.json"
    return json.loads(manifest.read_text(encoding="utf-8"))["collection_info"]


@pytest.fixture
def source(tmp_path) -> Path:
    """A git repository holding the current working tree, tagged 9.9.9."""
    repo = tmp_path / "infra-ansible-core"
    listed = git(ROOT, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0")
    for relative in filter(None, listed):
        path = ROOT / relative
        if path.is_file():
            (repo / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, repo / relative)
    git(repo, "init", "-q", "-b", "main")
    release(repo, "9.9.9")
    return repo


def test_expected_roles_match_the_repository():
    assert {path.name for path in (ROOT / "roles").iterdir() if path.is_dir()} == EXPECTED_ROLES


def test_tag_installs_exactly_the_published_roles(tmp_path, source):
    collections = tmp_path / "collections"
    info = install(tmp_path, source, "9.9.9", collections)
    installed = collections / "ansible_collections/viniclus/infra_core"

    assert (info["namespace"], info["name"], info["version"]) == ("viniclus", "infra_core", "9.9.9")
    assert {path.name for path in (installed / "roles").iterdir()} == EXPECTED_ROLES
    assert {path.name for path in installed.iterdir()} <= PUBLISHED
    assert not list(installed.rglob("test_*.py"))


def test_fqcn_playbook_resolves_every_role_without_roles_path(tmp_path, source):
    collections = tmp_path / "collections"
    install(tmp_path, source, "9.9.9", collections)
    playbook = tmp_path / "consumer.yml"
    roles = "".join(
        f"    - role: viniclus.infra_core.{role}\n      tags: [{role}]\n" for role in sorted(EXPECTED_ROLES)
    )
    playbook.write_text(f"---\n- name: Consume the core\n  hosts: localhost\n  gather_facts: false\n  roles:\n{roles}")
    env = hermetic_env(tmp_path, os.pathsep.join([str(collections), *DEFAULT_COLLECTION_PATHS]))

    for flag in ("--syntax-check", "--list-tags"):
        result = subprocess.run(
            ["ansible-playbook", "-i", "localhost,", str(playbook), flag],
            cwd=tmp_path, env=env, capture_output=True, text=True, check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr

    listed = set(re.findall(r"TASK TAGS: \[([^\]]*)\]", result.stdout)[0].replace(" ", "").split(","))
    assert EXPECTED_ROLES <= listed


def test_version_bump_reinstalls_without_force(tmp_path, source):
    collections = tmp_path / "collections"
    install(tmp_path, source, "9.9.9", collections)
    release(source, "9.9.10")

    assert install(tmp_path, source, "9.9.10", collections)["version"] == "9.9.10"


def test_mismatched_tag_installs_the_galaxy_version(tmp_path, source):
    """Why the release checks tag == galaxy.yml and consumers read MANIFEST.json."""
    release(source, "9.9.10", tag="9.9.11")

    assert install(tmp_path, source, "9.9.11", tmp_path / "collections")["version"] == "9.9.10"
