# SPDX-License-Identifier: MPL-2.0
"""Unit tests for the (C) commit helpers in reviewer_git: staged_tree, run_commit, and
commit_confirmation_command.

These are the primitives the gate relies on for the "digest-compare + normal commit" design:
`staged_tree` is git's own write-tree digest of the staged set, and `run_commit` runs an ordinary
`git commit` (hooks and all) while resolving publication status safely -- a timeout or a nonzero
exit is ambiguous, so it returns an explicit committed / failed / unknown result, deciding by
whether HEAD advanced (and, when HEAD is unreadable, by whether git exited cleanly) rather than
ever assuming nothing was committed.
"""
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

_BASE = Path(__file__).resolve().parent.parent
ROOT = _BASE / "scripts" if (_BASE / "scripts").is_dir() else _BASE
sys.path.insert(0, str(ROOT))

import reviewer_git as rg  # noqa: E402


def _git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True
    ).stdout.strip()


def _repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    (repo / "base.py").write_text("base = 0\n")
    _git(repo, "add", "base.py")
    _git(repo, "commit", "-q", "-m", "init")
    return repo


def _hook(repo, name, body):
    hooks = Path(_git(repo, "rev-parse", "--absolute-git-dir")) / "hooks"
    path = hooks / name
    path.write_text(body)
    path.chmod(0o755)


def test_staged_tree_is_the_write_tree_digest(tmp_path):
    repo = _repo(tmp_path)
    (repo / "f.py").write_text("x = 1\n")
    _git(repo, "add", "f.py")
    assert rg.staged_tree(str(repo)) == _git(repo, "write-tree")


def test_staged_tree_changes_with_the_staged_set(tmp_path):
    repo = _repo(tmp_path)
    (repo / "f.py").write_text("x = 1\n")
    _git(repo, "add", "f.py")
    before = rg.staged_tree(str(repo))
    (repo / "f.py").write_text("x = 2\n")
    _git(repo, "add", "f.py")
    assert rg.staged_tree(str(repo)) != before


def test_run_commit_makes_a_normal_commit_and_runs_hooks(tmp_path):
    repo = _repo(tmp_path)
    marker = repo / "HOOK_RAN"
    _hook(repo, "pre-commit", "#!/bin/sh\ntouch '{}'\n".format(marker))
    (repo / "f.py").write_text("x = 1\n")
    _git(repo, "add", "f.py")
    parent = _git(repo, "rev-parse", "HEAD")

    status, sha, note = rg.run_commit(str(repo), "feature", [])

    assert status == "committed"
    assert note == ""
    assert sha == _git(repo, "rev-parse", "HEAD")
    assert sha != parent
    assert marker.exists()  # the repository's own hook ran
    assert _git(repo, "log", "-1", "--format=%s") == "feature"


def test_run_commit_carries_options_like_signoff(tmp_path):
    repo = _repo(tmp_path)
    (repo / "f.py").write_text("x = 1\n")
    _git(repo, "add", "f.py")
    status, sha, note = rg.run_commit(str(repo), "feature", ["--signoff"])
    assert status == "committed" and note == "" and sha
    assert "Signed-off-by:" in _git(repo, "log", "-1", "--format=%B")


def test_run_commit_reports_publication_when_a_post_commit_hook_hangs(tmp_path):
    # git moves the ref BEFORE running post-commit. If that hook hangs past the timeout, the commit
    # is already published, so run_commit must report it as committed -- never "failed" (which would
    # prompt a duplicate) -- while still tearing the hung hook down and surfacing a warning.
    repo = _repo(tmp_path)
    _hook(repo, "post-commit", "#!/bin/sh\nsleep 30\n")
    (repo / "f.py").write_text("x = 1\n")
    _git(repo, "add", "f.py")
    parent = _git(repo, "rev-parse", "HEAD")

    status, sha, note = rg.run_commit(str(repo), "feature", [], timeout=1)

    assert status == "committed"
    assert sha and sha != parent  # the ref moved -> published despite the timeout
    assert note  # a warning is carried (git did not exit cleanly)
    assert _git(repo, "log", "-1", "--format=%s") == "feature"


def test_run_commit_reports_failure_when_a_hook_blocks_the_commit(tmp_path):
    # A pre-commit hook that fails leaves nothing published -> ("failed", None, error), HEAD unmoved.
    repo = _repo(tmp_path)
    _hook(repo, "pre-commit", "#!/bin/sh\nexit 1\n")
    (repo / "f.py").write_text("x = 1\n")
    _git(repo, "add", "f.py")
    parent = _git(repo, "rev-parse", "HEAD")

    status, sha, error = rg.run_commit(str(repo), "feature", [])

    assert status == "failed"
    assert sha is None
    assert error
    assert _git(repo, "rev-parse", "HEAD") == parent  # HEAD did not move


def test_run_commit_reports_committed_when_head_is_unreadable_after_success(tmp_path, monkeypatch):
    # git exited cleanly, so a commit WAS made; if HEAD cannot be read back, that must still be
    # reported as committed (id unknown), never as "failed" -- reporting failure would invite a
    # duplicate.
    repo = _repo(tmp_path)
    (repo / "f.py").write_text("x = 1\n")
    _git(repo, "add", "f.py")
    monkeypatch.setattr(rg, "git_head", lambda path: None)  # HEAD unreadable

    status, sha, detail = rg.run_commit(str(repo), "feature", [])

    assert status == "committed"
    assert sha == ""  # a commit was made but its id could not be read
    assert detail
    # a real commit did land (observed without the patched reader)
    assert _git(repo, "log", "-1", "--format=%s") == "feature"


def test_run_commit_reports_unknown_when_state_is_unreadable_after_failure(tmp_path, monkeypatch):
    # git did not exit cleanly AND HEAD is unreadable -> publication is genuinely undetermined.
    repo = _repo(tmp_path)
    _hook(repo, "pre-commit", "#!/bin/sh\nexit 1\n")
    (repo / "f.py").write_text("x = 1\n")
    _git(repo, "add", "f.py")
    monkeypatch.setattr(rg, "git_head", lambda path: None)  # HEAD unreadable

    status, sha, detail = rg.run_commit(str(repo), "feature", [])

    assert status == "unknown"
    assert sha is None
    assert "unknown" in detail.lower()


def test_run_commit_terminates_a_timed_out_hook_process_tree(tmp_path):
    # A pre-commit hook that outlives the timeout must be TORN DOWN, not left running to write
    # (mutate / re-stage) after the gate has already reported failure and the caller may retry.
    repo = _repo(tmp_path)
    started = repo / "HOOK_STARTED"
    done = repo / "HOOK_DONE"
    _hook(repo, "pre-commit",
          "#!/bin/sh\ntouch '{}'\nsleep 3\ntouch '{}'\n".format(started, done))
    (repo / "f.py").write_text("x = 1\n")
    _git(repo, "add", "f.py")
    parent = _git(repo, "rev-parse", "HEAD")

    status, sha, error = rg.run_commit(str(repo), "feature", [], timeout=1)

    assert status == "failed"  # timed out during pre-commit -> nothing published
    assert sha is None
    assert "timed out" in error.lower()
    assert started.exists()  # the hook did start
    assert _git(repo, "rev-parse", "HEAD") == parent  # HEAD did not move
    time.sleep(4)  # past the hook's 3s sleep
    assert not done.exists()  # the hook tree was killed before its late side effect could land


_TEMP_VARIABLES = ("TMPDIR", "TMP", "TEMP")


@pytest.mark.parametrize("cache_inherited_temp", (False, True), ids=("uncached", "cached"))
def test_run_commit_signs_after_the_inherited_temp_directory_is_removed(
    tmp_path, monkeypatch, cache_inherited_temp
):
    # With commit signing on, Git or its signing helper writes a buffer under TMPDIR. The hook's
    # environment can still name a temp directory that has since been removed, and Python may
    # have cached that directory too. An approved commit must still be created, and signed.
    repo = _repo(tmp_path)
    signer = tmp_path / "signer"
    # Git 2.25 accepts the signature only when a line precedes SIG_CREATED in the status output,
    # as gpg's own output has, so the stub writes BEGIN_SIGNING first.
    signer.write_text(
        "#!/bin/sh\n"
        '[ "$TMP" = "$TMPDIR" ] && [ "$TEMP" = "$TMPDIR" ] || exit 1\n'
        'buffer=$(mktemp "$TMPDIR/sign.XXXXXX") || exit 1\n'
        "trap 'rm -f \"$buffer\"' EXIT\n"
        'cat >"$buffer" || exit 1\n'
        "printf '%s\\n' '[GNUPG:] BEGIN_SIGNING' '[GNUPG:] SIG_CREATED ' >&2\n"
        "printf '%s\\n' '-----BEGIN PGP SIGNATURE-----' 'test' '-----END PGP SIGNATURE-----'\n"
    )
    signer.chmod(0o755)
    _git(repo, "config", "gpg.format", "openpgp")
    _git(repo, "config", "gpg.program", str(signer))
    _git(repo, "config", "commit.gpgsign", "true")
    (repo / "f.py").write_text("x = 1\n")
    _git(repo, "add", "f.py")

    inherited_temp = tmp_path / "inherited-temp"
    inherited_temp.mkdir()
    for name in _TEMP_VARIABLES:
        monkeypatch.setenv(name, str(inherited_temp))
    monkeypatch.setattr(tempfile, "tempdir", None)
    if cache_inherited_temp:
        assert tempfile.gettempdir() == str(inherited_temp)
    inherited_temp.rmdir()

    status, sha, note = rg.run_commit(str(repo), "feature", [])

    assert (status, note) == ("committed", ""), (status, sha, note)
    assert sha == _git(repo, "rev-parse", "HEAD")
    assert "-----BEGIN PGP SIGNATURE-----" in _git(repo, "cat-file", "commit", "HEAD")


def test_run_commit_keeps_an_inherited_temp_directory_that_exists(tmp_path, monkeypatch):
    # The repository's own hooks run in the environment they are configured for: a temp directory
    # that exists is passed through unchanged.
    repo = _repo(tmp_path)
    configured_temp = tmp_path / "configured-temp"
    configured_temp.mkdir()
    for name in _TEMP_VARIABLES:
        monkeypatch.setenv(name, str(configured_temp))
    seen = tmp_path / "seen"
    _hook(repo, "pre-commit",
          "#!/bin/sh\nprintf '%s %s %s' \"$TMPDIR\" \"$TMP\" \"$TEMP\" > '{}'\n".format(seen))
    (repo / "f.py").write_text("x = 1\n")
    _git(repo, "add", "f.py")

    status, _sha, note = rg.run_commit(str(repo), "feature", [])

    assert (status, note) == ("committed", "")
    assert seen.read_text() == " ".join([str(configured_temp)] * 3)


def test_commit_confirmation_command_is_a_harmless_echo_naming_the_id():
    # The gate substitutes this (via updatedInput) for the agent's `git commit` after committing
    # itself: it must NEVER run git (or it could re-commit / re-enter the gate) and must name the id.
    cmd = rg.commit_confirmation_command("abc123def456abc123def456abc123def456abcd")
    assert cmd.startswith("echo ")
    assert "git" not in cmd
    assert "abc123def456abc123def456abc123def456abcd" in cmd


def test_commit_confirmation_command_handles_a_missing_id():
    cmd = rg.commit_confirmation_command("")
    assert cmd.startswith("echo ")
    assert "id unavailable" in cmd
