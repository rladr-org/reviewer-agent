# Release notes for 1.4.10

Reviewer Agent provides separate commit review and stop supervision for Claude Code and Codex:
an independent reviewer audits each `git commit` before it lands, and a supervisor reviews each
stop so the agent does not quit before the request is done.

1.4.10 is a fix release for both hosts. With commit signing on, an approved commit could fail
when the temporary directory it inherited had been removed.

## Fixed

- **Signed commits succeed after the temporary directory is removed (Codex).** Git's signing step
  writes a buffer under `TMPDIR`. The reviewed commit ran with the turn's environment, and when
  that directory was gone the commit failed with `could not create temporary file` after the
  review had approved it. Python could also reuse the removed directory and fail to open Git's
  output files before Git started. The reviewed commit and its output files now use the
  reviewer's stable temporary root.
- **The same failure is fixed in Claude Code.** It needed the temporary directory Claude Code was
  started with to be removed during the session. For the reviewed commit, each of `TMPDIR`, `TMP`
  and `TEMP` that names a missing directory is replaced with one that exists. A directory that
  exists is passed through unchanged, so your repository's own commit hooks see the environment
  they are configured for.
- **A temporary directory removed during a review no longer blocks the commit (Claude Code,
  `codex` backend).** The gate reported "commit gate crashed" and a retry succeeded. The
  reviewer's verdict file is now created in a directory that is checked to exist first.

See the [CHANGELOG](https://github.com/rladr-org/reviewer-agent/blob/main/CHANGELOG.md) for
details.

## Install

Follow the [install instructions](https://github.com/rladr-org/reviewer-agent#documentation)
for your host. Claude Code and Codex are installed independently; their configuration files and
some key names differ.

## Upgrade and verify

Update as usual ([AGENT_UPDATE](https://github.com/rladr-org/reviewer-agent/blob/main/AGENT_UPDATE.md)).
Hooks load per session, so restart Claude Code sessions and start fresh Codex sessions after
updating.

- Settings, risk acceptance, reviewer sessions and review history carry over. `DISCLAIMER.md` is
  unchanged since 1.4.7.

Restart into the installed release and confirm its version and source. Make a gated commit and
confirm that its review ran.

## Known limitations

The hook launcher checks only that a `python3` exists. A Python older than 3.9 first on the PATH
Claude Code starts with is not rejected; the install and update guides check the version.

In Codex, interruption currently requires Escape. Typing or submitting a reply does not interrupt
the completion review. If the native fallback rejects an answer, that answer may already be
visible, and continuation can still collapse desktop history.

Stop supervision depends partly on the model and the prompt, and its judgments can be wrong.
Escape returns control, and `stopContinue off` turns supervision off without affecting commit
review.

macOS has daily use and automated coverage. On Ubuntu 20.04, 1.4.3 was verified with Claude Code
(`codex` backend) and the Codex CLI. Releases since then change Claude Code hook and watcher code
and Codex completion review; neither has been verified on Linux by hand. Other distributions and
WSL2 are unverified. No platform or model configuration is guaranteed to work.

Reviewer calls send project context to the selected provider and may consume quota. Read
[SECURITY](https://github.com/rladr-org/reviewer-agent/blob/main/SECURITY.md),
[PRIVACY](https://github.com/rladr-org/reviewer-agent/blob/main/PRIVACY.md) and
[DISCLAIMER](https://github.com/rladr-org/reviewer-agent/blob/main/DISCLAIMER.md) before enabling.
