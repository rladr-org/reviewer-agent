# Stable temporary storage for reviewed Codex commits

An approved commit can fail when the parent turn's temporary directory has been removed. The reviewer child already uses a stable root. Git inherits the stale environment, and Python can also reuse the deleted directory from its `tempfile` cache when opening Git's output captures.

1. Add a reviewed-commit regression with a local OpenPGP signer stub. Exercise a deleted parent directory with and without Python's temp directory cache primed. The stub checks the three temp variables, removes its temporary file, and supplies a signature that the test checks in the commit object. Run both cases to confirm they fail before the fix, then commit the tests.
2. Resolve `backend.stable_temp_root()` once per commit. Use it for both capture files and set `TMPDIR`, `TMP`, and `TEMP` in the Git subprocess environment. Run the focused tests and commit the fix.
3. Run both canonical Python suites. Repeat the Codex suite with SSH signing enabled using a disposable key and isolated Git configuration. Push the three commits after verification.
