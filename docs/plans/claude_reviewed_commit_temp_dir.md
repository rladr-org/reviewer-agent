# Usable temporary storage for reviewed Claude Code commits

The Claude Code gate depends in two places on a temporary directory that can be removed while the hook's environment still names it.

- `reviewer_git.run_commit` starts `git commit` with the hook's inherited environment. With commit signing on, Git or its signing helper writes a buffer under `TMPDIR`. When that directory is gone, the approved commit fails with `could not create temporary file`.
- `reviewer_backends.run_codex_streaming_audit` creates the reviewer's verdict file with `tempfile.mkstemp()`. Python caches its temporary directory on first use, and the scratch directory lookup primes that cache before the audit. A directory removed later in the same hook run raises `FileNotFoundError`, and the gate blocks the call as a crash before the review runs.

The Codex plugin always uses its stable root. The Claude Code hook keeps an inherited temporary directory that still exists, so the repository's own commit hooks see the environment they are configured for, and replaces only a directory that is gone.

1. Add regressions and confirm the signing and audit cases fail before the fix, then commit the tests.
   - `tests/test_commit_git_helpers.py`: a reviewed commit signed by a local OpenPGP signer stub, with the inherited temporary directory removed, with and without Python's temp directory cache primed. The stub checks that the three temp variables agree, writes its buffer under `TMPDIR`, and supplies a signature that the test checks in the commit object.
   - `tests/test_commit_git_helpers.py`: a pre-commit hook records the `TMPDIR` it receives when the inherited directory exists. This case passes before the fix and pins the behaviour the fix keeps.
   - `tests/test_streaming_audit.py`: the audit returns its verdict when the cached temporary directory is removed before the verdict file is created.
2. Add `reviewer_base.usable_temp_dir()`. It returns Python's temporary directory when that directory exists, and otherwise clears the `tempfile` cache and resolves again. `run_commit` gives Git an environment in which each of `TMPDIR`, `TMP` and `TEMP` that names a missing directory is replaced by that result, and inherits the environment unchanged when none is missing. The verdict file is created in `usable_temp_dir()`. Run the focused tests and commit the fix.
3. Run both canonical Python suites. Repeat the removed-directory commit with real SSH signing, using a disposable key and isolated Git configuration. Push the three commits after verification.
