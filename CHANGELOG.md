# Changelog

All notable changes to this project are documented here. Versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html); the Python package inside the Codex
plugin spells the same version in [PEP 440](https://peps.python.org/pep-0440/) form
(`1.2.1-beta.1` and `1.2.1b1` are the same release).

## [Unreleased]

## [1.4.11]

### Changed

- Codex stopContinue reviews the final response through the native Stop hook after Codex emits it.
  The agent sends its answer directly. A rejection can trigger a visible continuation.

## [1.4.10]

### Fixed

- Codex: an approved commit is created when the turn's temporary directory has been removed.
  With commit signing on, Git's signing step writes a buffer under `TMPDIR`, and the reviewed
  commit ran with the turn's environment. When that directory was gone, the commit failed with
  `could not create temporary file` after the review had approved it. Python could also reuse
  the removed directory from its `tempfile` cache and fail to open Git's output files before Git
  started. The reviewed commit and its output files now use the reviewer's stable temporary root.
- Claude Code: the same signed-commit failure, which needed the temporary directory Claude Code
  was started with to be removed during the session. For the reviewed commit, each of `TMPDIR`,
  `TMP` and `TEMP` that names a missing directory is replaced with one that exists. A directory
  that exists is passed through unchanged, so the repository's own commit hooks see the
  environment they are configured for.
- Claude Code: with the `codex` backend, a temporary directory removed during a review no longer
  blocks the commit with "commit gate crashed". The reviewer's verdict file is created in a
  directory that is checked to exist first.

## [1.4.9]

### Fixed

- Claude Code: the stop supervisor no longer sees the agent's `ok` answers to watchdog ticks as
  part of the conversation. Its context lists the agent's earlier replies, and a bare `ok`
  listed right after the agent's request for approval read like the operator's answer; the
  supervisor then directed work the operator had not approved. Those acknowledgements are left
  out. Any other reply to a tick is marked as a reply to an automatic check, and the section
  states that operator approval appears only under OPERATOR MESSAGES.

## [1.4.8]

### Fixed

- Claude Code: the commit gate works in a repository with a long path. State files are written
  through a temporary file beside the target, and that file's name embedded the target's name
  plus 38 bytes. For a repository whose path exceeded about 139 bytes the temporary name passed
  the 255-byte file name limit, the write failed with `File name too long`, and the gate blocked
  every commit with "commit gate crashed". Temporary files are now named `.<32 hex>.tmp`
  whatever the target is called. Existing state files keep their names.
- Claude Code: the fallback lookup of the session transcript answers "no transcript" for a long
  working directory, where it used to raise the same error.
- Claude Code: when a state file name or path does exceed the filesystem's limit, the gate's
  message says so and names the file. The gate still blocks the commit.
- Codex: the same fixed-length temporary names. The project part of a Codex state file name is
  trimmed to 165 bytes of the repository folder name (`_STEM_READABLE_BYTES` in the plugin's
  `reviewer_codex/state.py`), so every Codex state name fits the limit. A
  repository whose own folder name is longer than 165 bytes gets new state names: turn the
  reviewer and stop features on again and accept the risk notice again there. Its earlier
  review history stays on disk under the old name and is left unread.

### Changed

- CI runs both suites a second time under a temporary directory whose path is at least 200
  bytes, on Linux and macOS, so long-path failures show up before a release.

## [1.4.7]

### Added

- Claude Code: `/reviewer-agent:stopContinueDirective <text>` records a standing rule for the stop
  supervisor alone, about when the agent may stop or must keep working (for example, "items on
  HANDOVER.md's approved list are approved; do not stop between them"). It reaches every stop review
  and never a commit audit. It supports `list`, `remove <n>` and `clear`, and like
  `/reviewerDirective` it is handled by the `UserPromptSubmit` hook, so its text never reaches a
  shell. `/reviewerDirective` text still reaches the stop supervisor too.

### Changed

- Codex omits completed reviewer directives from future completion inputs while preserving
  draft/outcome evidence and the stored audit history. Unresolved feedback remains available;
  developer guidance also guards against repeating satisfied or superseded steps.
- Completion supervision now distinguishes standalone discussion from unresolved defects in
  assigned implementation or validation, and reconciles each continuation with current scope.
  Old reviewer directives cannot add chores or revive superseded test procedures. Codex labels
  the latest recorded operator message separately from earlier context near the final draft.
- Codex completion reviews now read visible current-turn commentary through the local
  app-server API, so promises and progress can be evaluated alongside the proposed answer.
  The bounded snapshot excludes reasoning/tool contents and reports unavailable data explicitly.
- Codex retains task context across SessionEnd/resume and supplies bounded prior completion
  evidence to fresh and resumed reviews. Approval and observed publication are distinguished.
  The shared completion policy clarifies that status questions do not cancel active work.
- Codex stopContinue now asks the agent to check its complete final draft through a blocking
  `review_completion` tool before publishing. Rejected drafts return ordinary tool results,
  keeping retries inside the active turn and avoiding the desktop Stop-continuation path that
  can hide resumed output. Approval covers one exact draft and turn; new work or input invalidates
  it. Native Stop remains the fallback; desktop rendering itself is unchanged.

### Fixed

- Claude Code: the API-drop watcher also exits when the Claude Code process that started it moves
  on to another session without writing the `continued-in` handoff that 1.4.6 watches for. This
  was seen live in interactive processes and in background hosts, and is the likely result of
  `/clear` or `/resume`. Each such switch left one more watcher polling, and a stale watcher could
  resume an old dropped turn into the session that replaced it. The watcher reads the process's
  own entry in Claude Code's session registry (`sessions/<pid>.json` under `$CLAUDE_CONFIG_DIR`,
  by default `~/.claude`). If that entry is missing or unreadable, the watcher keeps waiting.
- Claude Code: a starting API-drop watcher ends every other watcher whose Claude Code process has
  exited, so watchers left by 1.4.5 and 1.4.6 no longer need killing by hand after an update. A
  watcher's process is the `CLAUDE_PID` in its environment (from `/proc` or `ps eww`); without
  one, a watcher whose shell was reparented to pid 1 counts as orphaned. Only `python` processes
  running `api_drop_watch.py` with `--session` and owned by the same user are considered, never
  the starting watcher itself, and each one ended is logged. A watcher inside a running Claude
  Code process is left alone, since ending it would start a turn in that process's current
  session. `REVIEWER_API_DROP_REAP=0` turns the cleanup off.
- Claude Code: a stopContinue watchdog tick with nothing to do no longer costs a model call. Every
  tick is a full turn that re-sends the whole conversation, about 300K tokens in a long session
  for an idle `ok`. The `UserPromptSubmit` hook now answers the tick itself, by blocking it, when
  the operator has the turn or the session is waiting on background work. Claude Code shows a
  short notice for each blocked tick (`UserPromptSubmit operation blocked by hook: Watchdog: no
  API failure detected`), at most about once per idle period; no hook output can hide it. The log records
  which case blocked the tick. Every other tick still
  reaches the model as before. That includes the tick that deletes the cron (after a full idle
  interval, or once stopContinue or the watchdog is off), a tick that resumes unfinished work, and
  any tick the hook cannot decide, such as when the transcript cannot be read. Only the exact
  armed tick counts. A message that mentions or quotes the tick used to stamp watchdog liveness,
  which held off the re-arm of a dead cron; now it is treated as the operator's prompt.

## [1.4.6]

### Fixed

- Claude Code: a stopContinue watchdog tick that replies `ok` while the agent is parked on
  background work now pauses the watchdog, and the idle teardown removes the cron as usual. A
  background shell that never exits, such as a webhook forwarder, used to keep the ticks running
  every interval until the cron expired after seven days. The turn a background completion starts
  still clears the pause and re-arms the cron.
- Claude Code: the API-drop watcher exits once its session is gone, that is, when the Claude Code
  process that started it has exited (Claude Code does not kill background shells on exit) or
  when the conversation has continued under a new session id. Leftover watchers used to keep
  running indefinitely. A leftover also held its session's lease, so a resumed session's watcher
  stopped at once, and it could resume an old dropped turn into the conversation that took over
  its process.

## [1.4.5]

### Added

- Claude Code: an API-drop watcher resumes a turn that ended on a dropped API connection
  within about 20 seconds, instead of at the next watchdog tick (up to about ten minutes).
  Claude Code runs no Stop hook after such a turn and does not retry it itself. While the
  watchdog is on, the first prompt in a session asks the agent to start the watcher as a
  background command; it reads the transcript, makes no model calls, and exits when a turn ends
  on `Connection lost mid-response`, `The response stopped arriving`, `No response from API`, a
  500 or a 529 with nothing since. That exit starts the resume turn. It leaves login, limit,
  safeguard and proxy or gateway configuration errors alone, lets Claude Code's own "Waiting for
  API response · will retry" loop run (resuming only if that loop gives up), waits while background work is outstanding or the operator has the
  turn, and backs off to one resume per five minutes during an outage. The stop review does not
  count the watcher as background work. `REVIEWER_API_DROP_WATCH=0` turns it off; the cron tick
  is unchanged and still the backstop.

### Fixed

- Claude Code: the stopContinue watchdog stops once the agent is idle, even when a background
  task finished while the agent was still working. Such a completion is queued into the running
  turn instead of starting a new one, and it was not recognized, so the task still counted as
  running. Every watchdog tick then skipped the stop review, and the idle teardown never came:
  the tick repeated every seven minutes for as long as the session stayed open.
- Claude Code: the stop supervisor yields to a reply typed while the agent was still working.
  A reply submitted before the agent's final message waited in the input queue unseen, so the
  supervisor reviewed the stop and could push the agent on; the reply was only delivered after
  pressing Escape. A queued reply now ends the stop at once, and a queue pulled back with
  Escape is not mistaken for a reply.

## [1.4.4]

The first public release. Functionally identical to 1.4.3.

### Changed

- Git ignores working handover logs (`HANDOVER*.md`), and the release export excludes any file
  whose name contains "handover", in either case.

## [1.4.3]

### Changed

- **Claude Code codex-backend defaults: `gpt-6-luna` at `xhigh`, and an 1800-second commit
  review budget** (was 900). With no model or effort set, the reviewer previously inherited
  whatever `~/.codex/config.toml` said; it now passes these defaults itself. Saved choices,
  `config.json` and environment overrides still win.
- **Claude Code stops now wait 60 seconds before the supervisor reviews them**, so the
  supervisor no longer pushes the agent on while you are still reading its reply.
  Replying during the wait skips the review, so it spends no reviewer tokens. Claude Code
  previously had no wait by default, and its optional delay ran after the review, holding back
  approved stops too. Now
  the wait comes first and an approved stop ends at once.
- Codex: remove the blocking Stop reading window. Completion reviews start immediately;
  legacy delay config/environment values are ignored and old delay commands report removal
  without changing settings. The host provides no documented post-display signal, and the
  wait added a silent minute in a captured desktop incident. The Stop-hook timeout returns to
  360 seconds; trust the modified hook and restart after updating. Intermittent disappearing
  text remains unresolved. Escape is still required to interrupt a running completion review.
- Claude Code: `/reviewer-agent:stopContinue delay [<0..300>|status|clear]` shows or sets the
  wait for every project. `REVIEWER_STOPCONTINUE_DELAY_SECS` overrides it, and it overrides
  `stopContinueDelaySecs` in `config.json`. `0` turns the wait off. While a stop waits or is
  reviewed, Claude Code's spinner reads "stopContinue supervisor (reply to skip the review)"
  instead of "running Stop hook". The same fixed label also introduces blocking feedback.
- Stop supervisor, both hosts: an operator reply is read as the answer to the agent message just
  before it. "X first" after "Shall I start step 1?" approves step 1 once X is done, but never an
  action under the authority limits. A handover's next steps are not approved by a general
  "continue", and when the request was a question or a discussion, the answer is the
  deliverable. A request to prepare for compaction or a new session is complete once the
  handover is written. Claude Code also shows the supervisor the approved message the operator's
  newest reply answers, when no later agent reply exists.

### Added

- Complete configuration references for both hosts, including transcript/logging controls,
  environment overrides, command clear forms and the remaining Linux acceptance status.
- Claude Code: session start warns when the plugin runs from a temporary directory such as
  `/tmp`. The OS can delete those files, and every hook then fails open, the commit gate
  included.
- Install, update and uninstall guides (both hosts) walk through settings and enablement one
  screen at a time in the restarted session, check that the hooks' `python3` is 3.9 or newer,
  and verify the installed files against the release commit. Rewritten from Ubuntu 20.04 runs,
  where 1.4.3 was verified on Claude Code (`codex` backend) and the Codex CLI.

### Fixed

- Claude Code: `/reviewerModel timeout clear` reports the effective timeout and its source
  after clearing the command override, including an environment or config-file value that
  still applies, instead of always reporting the built-in 900-second default.
- `/reviewerDirective` output now starts with `reviewerDirective SUCCEEDED` or
  `reviewerDirective FAILED:`. Claude Code titles every hook-handled prompt "UserPromptSubmit
  operation blocked by hook", which made a recorded directive look like an error.
- Claude Code: a background shell listening on a port (a dev server) no longer skips the stop
  review. A server never exits, so the stop was treated as waiting on background work forever.
  The supervisor is now told which servers are running.
- Both hosts: the commit gate no longer crashes on a large stage. It passed every staged path to
  `git ls-files`, which failed with "Argument list too long" past about 8,800 files. It now reads
  the staged index from one `git diff --cached --raw` call.
- Tests: the suite no longer creates folders in the real reviewer scratch directory
  (`$TMPDIR/reviewer-agent-scratch`), which the install and update guides' test runs left
  behind. Every test now gets its own scratch root.

### Upgrade

- `DISCLAIMER.md` now says the software can run commands in your repository, or have your
  development agent run them, with any backend (previously "on one backend"). Accepting the risk
  is tied to the disclaimer's text, so after updating, re-accept it with `on acceptRisk` or turn
  the feature off.
- Codex: the Stop hook changed (its timeout returns to 360 seconds). Trust it with `/hooks` in an
  interactive Codex CLI, then restart the host.

## [1.4.2]

### Added

- Codex: a 15-second reading delay before native stop supervision. Configure integer seconds
  from 0 through 300 with `stopContinueDelaySecs`, `REVIEWER_STOPCONTINUE_DELAY_SECS`, or
  `$reviewer-agent-codex:stop-continue delay 30`. `delay status` reports the effective value
  and `delay clear` removes the saved setting. Escape cancels the delay or active review.
- Codex: submitting a message cancels the previous stop review once the host delivers
  `UserPromptSubmit`, suppressing stale continuation prompts while completing the hook response.
  Cancellation is scoped to that repository and session and leaves no bypass for the new task.
  Unsent typing is not exposed by the host hooks; commit reviews are unaffected.

### Upgrade

- The Stop-hook timeout increases from 360 to 630 seconds to accommodate the maximum reading
  delay and review budget. Codex marks the changed hook as modified: after installation, run
  `/hooks` in an interactive Codex CLI and trust the Stop hook, then restart the host to load
  the new reviewer code. Supervision cannot resume on an untrusted hook. Existing `STOP_WAIT`
  behavior for arranged background notifications is preserved.

## [1.4.1]

### Added

- Codex: the stop supervisor accepts `STOP_WAIT`, a temporary yield while background work
  continues or a scheduled wake-up is pending. It applies only when a concrete way to resume is
  already arranged and no other authorized work can proceed now, or when the operator asked for
  the pause. Task markers are kept instead of the work being declared complete; a missing
  wake-up arrangement or actionable foreground work still prompts continuation.

### Fixed

- Codex: the commit gate reads the verdict from the reviewer's first nonempty line. An approval
  followed by explanatory prose that mentions a rejection, such as a prior finding's disposition
  saying an input "is rejected", was read as a rejection and blocked the commit. A rejection token
  on the approval line itself, or a separate explicit REJECTED verdict line or heading, still
  blocks, and a missing or invalid verdict still fails closed.

## [1.4.0]

### Changed

- Claude Code: a reply the operator submits while a stop review is running wins over the
  supervisor. Claude Code queues it and records the submit in the transcript; the Stop hook
  watches for that and skips the review, kills the reviewer within about half a second, or drops
  a continue directive that arrives with or after it (also during the pre-enactment delay), then
  allows the stop. The operator had to press Escape as well, or the directive won anyway.
  Watchdog ticks and task notifications in the queue do not count.

- Claude Code: the stop supervisor also sees the agent's own text replies since it last approved
  a stop (no tool calls or output), each trimmed to its last 1,500 characters and 8,000 in all
  (`stopAgentReplyChars`, `stopAgentRepliesMaxChars`). It reviews only the turn that is ending,
  so a to-do announced in an earlier turn was invisible whenever that turn's review was cut off
  by an interrupt. The block says these are the agent's words, never operator authorization.
  The shared stop prompt counts work promised there as remaining work, but only on evidence that
  it is unfinished and not redirected; unclear cases do not block.

### Fixed

- Claude Code: a `stopContinueWatchdog` tick no longer starts work while the operator has the
  turn. It resumed unfinished work even when the operator had paused to read a long reply. The
  tick now reads the disarm marker, which an approved stop writes and the operator's next message
  removes, and replies `ok` while it exists; a tick arriving right after an operator interrupt
  writes it first, also when Claude Code put its own filler reply (model `<synthetic>`, "No
  response requested.") between the interrupt and the tick. A stalled turn that was never approved is still recovered. The paused tick's
  `ok` is not sent to the stop supervisor either (on the test build it reviewed that `ok` and
  pushed the agent back to work); the idle teardown still advances. The tick that removes the
  cron is not reviewed either.
- The stop supervisor's prompt (shared by both hosts) says only the agent reads a directive. A
  supervisor that judged a decision to be the operator's sometimes wrote the question or a status
  summary to the operator ("Should the agent …? … still needs your decision"), and the hook
  relayed that to the agent as a keep-working directive. Anything addressed to the operator is
  now a STOP_OK, since the agent's own message already carries it.
- The git 2.25 CI job runs its container with an init process, so killed orphans are reaped
  instead of lingering as zombies that the process-tree cancellation tests saw as survivors.

## [1.3.3]

### Changed

- Codex: one hook or tool call asks git for the project root and key once, not ~44 times
  (~35 ms each); the answers are kept for two seconds per process, and a failed lookup is never
  kept. A stop review's slowest test went from 1.9 s to under 0.3 s.
- Claude Code: the hooks likewise ask git for the canonical project key once per two-second
  window instead of ~44 times per hook run; the non-repo fallback is never kept. The root test
  suite went from ~9.5 to ~5.7 minutes.
- Inline-script and pipeline checks distinguish `merge-base` and `commit-graph` from
  commit-producing commands; the Claude inline-script check also covers `am` and `pull`.
- The Codex installer selects and remembers a compatible Python for both hooks and MCP, so
  Codex can start with a different PATH. It checks MCP startup before writing configuration.
- The Ubuntu 20.04 CI runner puts its Python 3.9 virtual environment on PATH for child commands.

- The commit gate finds a commit by reading the command the way a shell does: real command
  positions, `cd` it can be sure ran, wrappers (`env`, `sudo`, `nohup`, `timeout`, `xargs`), `bash
  -c`, `eval`, heredocs, aliases and variables assigned earlier in the same command. `merge`,
  `cherry-pick`, `revert`, `am`, `pull` and `commit-tree` are refused when they would commit. The
  README's new "What the gate cannot see" section lists what reading a command's text cannot catch.
- A command whose name is a variable the gate cannot resolve (`"$PYTHON" -m pytest`) is refused
  only when its visible text names a commit-producing subcommand or code that runs one.
- An inline `python -c`/`node -e`/perl/ruby script is refused only when it can run a command and
  mentions a commit; one that only prints or writes the words is not.
- The stop supervisor's session is retired every `stopRotateEvery` completed reviews (default 6,
  `REVIEWER_STOP_ROTATE_EVERY`), so its per-stop cost no longer grows through a long session.
- `/reviewerModel` changes (model or effort, set or clear) retire this project's reviewer sessions
  for the current Claude session, so codex does not resume a session begun on another model.
- `/stopContinueWatchdog status` prints `stopContinueWatchdog: ON|OFF for <root> ...`, like the
  other watchdog commands, instead of a bare `ACTIVE`/`INACTIVE`.
- `pytest -m smoke` runs a sub-minute install-time subset; `AGENT_INSTALL.md` step 3 uses it.
- `reviewerAgent.md.template` no longer starts with setup notes, which were sent to the reviewer
  as part of the brief; `/reviewerAgent on` warns about an untouched `(edit me)` placeholder or the
  old preamble.

### Fixed

- Codex blocks review responses admitting that staged files could not be inspected, including
  contradictory `APPROVED` suggestions. Reviewers now have a distinct `REVIEW_FAILED:` outcome;
  operational failure preserves the previous verdict and review cursor instead of committing.
- The Claude Code gate does the same on every backend: a `REVIEW_FAILED:` answer, or an `APPROVED`
  admitting the staged set went uninspected, blocks the commit as an operational failure and leaves
  the saved ruling and retry state untouched. The codex verdict schema gains `REVIEW_FAILED`.
- Codex native Interrupt now cancels pending commit reviews owned by the interrupted developer
  session, including reviews targeting another worktree, when the host omits MCP cancellation.
- The Codex gate now classifies executable commands using its independently packaged shell
  parser; quoted reports and data heredocs no longer trigger commit review. An earlier inactive
  target cannot hide a later protected target in a compound command.
- Both parsers detect commits in Bash's `function name { ...; }` form and honor backslash or
  mixed quoting in heredoc delimiters.
- `/reviewerDirective` works again: Claude Code passes the UserPromptSubmit hook the typed command
  (`/reviewer-agent:reviewerDirective list`), not the expanded skill text the hook looked for, so
  directives were never recorded or listed. The hook now recognizes the typed command.
- The stop hook honors a supervisor verdict that ends with STOP_OK as its own final sentence
  (`...nothing is left. STOP_OK`) on both hosts, instead of relaying it as a keep-working directive.
  The supervisor prompt now says any other reply keeps the agent working, so a verdict that stopping
  is appropriate must be STOP_OK.
- Claude Code: the stop supervisor can no longer loop an agent that is waiting on an operator
  decision. It reworded each push (so the repeat check never matched) and cited its own earlier
  directive as the operator's, until Claude Code overrode the hook at 9 blocks. Now, once the agent
  has answered two consecutive directives without a tool call, a fresh reviewer session shown only
  the agent's reply decides whether it is waiting on the operator; if so the stop is allowed and
  starts the watchdog's idle countdown. The nudge cap default drops from 10 to 8, below the host's
  9-block limit, so the plugin's own cap ends a runaway loop first.
- Claude Code: a retry that stages only a file-mode fix (an executable bit) is reported to the
  reviewer as `MODE CHANGED` with the old and new mode, instead of "NOTHING MOVED ... reject
  again". A retry record written before modes were kept gets a full review.
- Codex: `$reviewer-agent-codex:reviewer-agent on` works in a linked worktree whose
  `reviewerAgent.md` exists only in the main checkout (an untracked brief). It checks the same
  brief every review from that worktree reads, instead of refusing with "brief not found".
- A heredoc delimiter with an unquoted `$` or backtick (`<<$'EOF'`, `<<$(echo EOF)`) no longer hides
  a later commit from either gate: Bash ends it at a different line than the parser did, so every
  line after it had been read as data.
- Codex Stop supervision treats a misplaced commit-gate `APPROVED` response as a failed review
  and allows the stop, instead of relaying the verdict as a continuation instruction.
- Codex reviewers in linked worktrees use the main checkout's project brief when the worktree
  has no brief of its own; a worktree's own brief still takes precedence.
- The stop supervisor no longer gets the commit reviewer's standing reminder. Framed as the commit
  auditor, it had answered `APPROVED`, and each answer was relayed as a keep-working directive. A
  commit-gate `APPROVED` reply now allows the stop and says why.
- Hooks start through a POSIX launcher that finds `python3`; without it the gate fails closed.
  A crash in the commit gate now denies the commit instead of letting it run.
- `git add … && git commit` is refused with the real reason (staging in the same call).
- Tests no longer need git newer than 2.25 or a host with less than 1 PB free; CI runs both suites
  on git 2.25.
- Codex plugin: fixes for the locally reproducible issues in the Codex Linux report.
- The stop supervisor judges the turn's real final message: a transcript that has not yet flushed
  the closing summary is re-read, and Claude Code's `last_assistant_message` is used when present.
- A final message that asks the operator to run a slash command, restart, or log in may end the
  turn, and a directive that repeats the one the agent just answered no longer loops.
- `/reviewerHistory clear` also removes the project's audit log and the stored prompt parts no
  other project uses; a prompt part can contain a diff of reviewed code.
- `codex` is found on `PATH` when `~/.local/bin/codex` does not exist (an npm-global install on
  Linux).
- `AGENT_INSTALL.md`: asks which repository to protect when started outside one, checks for a Git
  identity, persists `codexBin` when hooks would not find codex, lists the full suite's three
  expected skips, and moves the optional settings rules into a step 5b of their own.
- `AGENT_INSTALL.md`: the documented allow rule for the manual commands never matched. It mixed a
  mid-rule `*` (the version segment) with the legacy trailing `:*`, and Claude Code matches
  everything before a trailing `:*` literally, so the `*` was never expanded and the host warned at
  startup that the rule "mixes * with the trailing :* prefix syntax". The rule now ends in ` *`.
  The doc also wrongly said a `*` matches one path segment; it matches any text, including `/` and
  `..`, so the doc now pairs the rule with a `..` deny rule that keeps it from approving a
  same-named script outside the plugin cache. `tests/test_reviewer_cmd_allow_rule.py` guards both.

## [1.3.1]

### Fixed

- Re-arm the `stopContinueWatchdog` recovery cron from tick liveness, so a host restart
  cannot leave it silently absent. The cron lives only in the host session's memory and is
  destroyed by a restart; recreating it needs an instruction delivered to the agent, and on a
  resumed session the host does not deliver the `SessionStart` hook's `additionalContext` — so
  nothing re-armed it while every flag still reported healthy. The `UserPromptSubmit` hook now
  records a timestamp each time a tick actually arrives and asks for a re-arm when none has been
  seen for two intervals. Detecting the missing ticks rather than the specific host behaviour also
  covers a hand-deleted cron, the seven-day auto-expiry and a crashed scheduler.
- Clear the watchdog markers when *either* half of `stopContinue` + watchdog is disabled, and
  before the Stop hook's `stopContinue`-off early return rather than after it. With `stopContinue`
  off the tick tears its own cron down, so a marker left behind made a cron that no longer existed
  look alive and suppressed the re-arm for up to two intervals after re-enabling.

## [1.3.0]

First release without a prerelease label. It carries the Codex stopContinue work developed across
the `1.2.1` betas, the last of which (`1.2.1-beta.7`) was never published. Every declared version
across both packages moves to `1.3.0` in lockstep (checked by `tools/release_versions.py`); the
Codex plugin's `+codex.<timestamp>` build metadata is refreshed so the Codex host notices the
reinstall. As with every local (directory-source) release, the version bump is what lets an
installed copy pick the changes up: the plugin is compared by version *string*, so
`claude plugin update` is a no-op until the version changes.

### Changed

- Run Codex completion supervision from its automatic Stop event; remove the early
  review tool, request-time instructions, and pre-final binding.
- Use one canonical stop-supervisor prompt in both Codex and Claude Code, with no
  route-specific instruction variants.
- Check automatic rejection and continuation with the live CLI harness. Visible
  rejection feedback and desktop history expansion remain controlled by Codex.

### Added

- An opt-in live CLI completion check covering automatic Stop rejection and continuation. It records actual MCP hook verdicts and CLI
  output, rejects missing hooks and fail-open results, and leaves saved configuration unchanged.

### Documentation

- Clarify the Codex stopContinue release behavior: automatic continuation after premature stops,
  with possible visible rejected responses. Record the limited macOS CLI smoke coverage and its
  repeatable procedure. The early-review path is removed in 1.3.0; rejection can still produce visible feedback.

## [1.2.1-beta.6]

Ships the Codex reviewer-launch fix committed after `1.2.1-beta.5`. Every declared version across
both packages moves to `1.2.1-beta.6` in lockstep (checked by `tools/release_versions.py`); the
Codex plugin's `+codex.<timestamp>` build metadata is refreshed so the Codex host notices the
reinstall.

### Fixed

- Codex review launches retain the process guard and its process-tree helper in memory when the
  MCP backend starts. A later plugin update can park or remove the original cache without causing
  a missing `_process_guard.py` failure. This covers the documented installer's temporary parking
  window as well as cache eviction; cancellation and parent-death cleanup remain covered by
  subprocess tests. Already-running older servers require a restart to load the fix.

## [1.2.1-beta.5]

Ships the commit-gate and stopContinue-supervisor hardening committed after `1.2.1-beta.4`. Every
declared version across both packages moves to `1.2.1-beta.5` in lockstep (checked by
`tools/release_versions.py`); the Codex plugin's `+codex.<timestamp>` build metadata is refreshed so
the Codex host notices the reinstall. As with every local (directory-source) release, the version
bump is what lets an installed copy pick the changes up: the plugin is compared by version *string*,
so `claude plugin update` is a no-op until the version changes.

### Changed

- Commit gate: a `git -C "$VAR" commit` whose repository path is a shell variable no longer slips
  the gate. The `-C` target is parsed lexically, so an unexpandable `$VAR`/`$(...)`/backtick was
  joined onto the cwd as a fabricated path (`cwd/$VAR`), making `is_active` false and silently
  skipping the fail-closed review (a fail-OPEN). Such a target now falls back to the session cwd.
  The Codex host already fail-closed on this case. See `tests/test_commit_hook.py`.
- `AGENT_INSTALL.md`: the single allow rule for the manual commands is now version-independent —
  wildcard the plugin cache's version segment (`.../reviewer-agent/*/reviewer_cmd.py`) so it
  survives `claude plugin update`, plus an `autoMode.allow` exception (also version-independent)
  that clears the state-changing `on` the classifier flags regardless of the permission rule. New
  regression guard `tests/test_reviewer_cmd_allow_rule.py`.
- `stopContinue` (Codex host): the stop-permit fast-path is now revocation-safe under concurrency.
  `consume_stop_permit` and `invalidate_stop_permits` serialize their compare-and-mutate under the
  shared mutation lock, so an invalidation from new operator input, a tool call, or a subagent start
  can no longer interleave with a permit consumption and let a stale approval through. A failed
  generation-file write during invalidation now deletes the generation instead of leaving it stale,
  so a review already running cannot regrant a permit from its pre-review snapshot (a missing
  generation reads as empty, which no snapshot matches, so the stop is re-reviewed). Generation
  reads and claim cleanup fail open to the supervisor's failure path rather than escaping as a bare
  exception. See `plugins/reviewer-agent-codex/tests/test_stop_permit_regressions.py`.

## [1.2.1-beta.4]

Opens the `1.2.1` pre-release line. Every declared version across both packages moves to
`1.2.1-beta.4` in lockstep (checked by `tools/release_versions.py`); the Codex plugin's
`+codex.<timestamp>` build metadata is refreshed so the Codex host notices the reinstall. The
version bump is what lets an installed copy pick the changes up: a local (directory-source) plugin
is compared by version *string*, so `claude plugin update` is a no-op until the version changes.

### Changed

- `stopContinue` supervisor prompt-hardening + a configurable pre-enactment delay. The stop
  supervisor now classifies a polite go-ahead request for named in-scope work ("say the word,"
  "shall I," "let me know," "I'll do that next," "ready when you are") as authorized remaining
  work rather than a request for operator input, and verifies a *claimed* approval requirement
  (genuinely needed, and not already granted in a message or plan) instead of taking it at face
  value — closing a case where a premature stop was approved. The same hardening is applied to the
  native Codex `STOP_BRIEF` (parity pinned by tests). A new `REVIEWER_STOPCONTINUE_DELAY_SECS`
  (or `stopContinueDelaySecs`, default 0, max 300) pauses before enacting EITHER verdict — a
  continue directive or a stop approval — announcing on stderr first so an operator can Escape; it
  is capped against the remaining Stop-hook budget (whose host timeout is raised to 630 s) so it
  can never overrun cancellation (which would fail the stop open). See
  `docs/plans/stopcontinue_delay_and_prompt_hardening.md`.
- `AskUserQuestion` answering moved off the host `askUserQuestionTimeout` auto-close onto a
  `stopContinue` reroute. The old `PostToolUse` answerer (`askq_answer_hook.py`) depended on the
  host auto-closing an unanswered question and returning an `afkTimeoutMs` tool response; that
  stopped firing (last observed 2026-08-21), so an unanswered `AskUserQuestion` blocked
  indefinitely and the reviewer was never invited. It is replaced by a `PreToolUse` hook
  (`askq_reroute_hook.py`) that -- only while `stopContinue` is active -- denies `AskUserQuestion`
  and directs the agent to re-ask it as a plain-prose message; the existing stop supervisor then
  answers it from established operator context or defers it to the operator. `/reviewerAgent on`
  no longer writes `askUserQuestionTimeout` to user settings (`setup_timeout.py` removed). The
  reroute is independent of `afkTimeoutMs`: if the host auto-close ever returns, restore
  `askq_answer_hook.py` and its `posttool_context_output` helper from git history to re-answer
  timed-out questions for `stopContinue`-off users. See `docs/plans/askq_stopcontinue_reroute.md`.
- `stopContinueWatchdog` tick prompt is smaller and Read-based. The tick now names the two
  per-project flag files by absolute path and directs the model to Read them, instead of
  shelling into `python3 stopcontinue_watchdog_toggle.py status`. Healthy ticks contract to a
  two-character `ok` reply; the "resume unfinished work" recovery branch is preserved. See
  `docs/plans/watchdog_tick_visibility.md`.
- `stopContinueWatchdog` tick prompt now directs a PER-PATH check (Read each path on its own, not
  one batched `ls`) and states that the session-scoped `teardown_ready` marker is normally absent,
  so a merely-missing path is not a read failure. A batched `ls` of all three paths exits non-zero
  on every healthy session -- a spurious error that also risked the fail-safe misreading an absent
  marker as an unreadable filesystem. See `docs/plans/watchdog_auto_shutoff.md`.
- `stopContinueWatchdog` now auto-shuts-off on idle and auto-rearms on the next prompt (Claude
  Code), so an idle session goes quiet instead of ticking every N minutes indefinitely. When a
  session genuinely stops (a STOP_OK verdict), the Stop hook records a session-scoped disarm
  timestamp; after a full interval of idle ticks it writes a `teardown_ready` marker and the tick
  — now a pure, fail-safe presence check that never does clock arithmetic — deletes its own cron.
  The next operator prompt re-arms via a new `UserPromptSubmit` hook. All timing is decided in
  Python (never by the tick model); disarm is written only on a genuine completion, so an
  incomplete or background-parked strand keeps the watchdog armed to recover it. The arm/reconcile
  is prompt-aware so a changed tick replaces a stale cron. See
  `docs/plans/watchdog_auto_shutoff.md`.
- Re-review prompts reframe the prior verdict's language across every re-review branch, so a
  reviewer that already ruled is less likely to anchor on its own previous wording on the next
  pass (measure 1 of the anti-stuck reviewer work).

### Added — reviewer skim mechanism

- `reviewerAgent-ignore.md` at a repository's root now names paths whose content is
  auto-generated data (dataset rows, generated manifests, captured HTML) so the reviewer
  skims their diffs rather than judging individual records. Optional — no file means today's
  baseline. Fenced blocks tagged ```reviewer-ignore``` carry the glob patterns; free-form
  prose around them explains the rationale to the reviewer. Two delivery channels: prompt
  guidance for all backends, and (codex only in v1) byte-level exclusion from the retry
  inline set. Loaded from git objects, never the working tree; delayed application means
  new ignore rules take effect on the next commit, not the one that introduces them; the
  root ignore file is always self-exempted from its own patterns; parse errors block the
  commit fail-closed. See `docs/plans/reviewer_ignore_guidance.md` and the "Skimmed paths"
  section of README.md.

### Fixed

- `stopContinue` no longer discards a `STOP_OK` verdict that is not the first line. A supervisor
  that explains itself and then answers puts the sentinel last; the first-line-only parser read
  that permit-the-stop verdict as a continue directive, nudged a finished task to the cap (six
  false rounds observed, ~45 s each), and relayed reasoning that said there was nothing to do as
  the "keep working" instruction — failing *closed* on the one path documented as fail-open. The
  sentinel now counts as the opening whole word of the first non-empty line (a trailing clause
  is still fine; `STOP_OKAY`, which the old prefix match accepted, is not) or as the bare token on
  the last non-empty line (markdown emphasis and trailing punctuation tolerated; quote wrappers
  and a sentence that merely mentions `STOP_OK` are not). A bare `STOP_OK` in the *middle* of a
  reply, followed by more directive, is contradictory and still resolves to continue — but the
  `[stop]` log line now records `stop_ok=first|last|mid|none` so that case is visible rather than
  silently inverted. The native Codex stop supervisor's ruling parser gets the same rule.
  See `docs/plans/stopcontinue_trailing_stop_ok.md`.
- Actionable model-rejection and usage-limit diagnostics now fire for the streaming `codex` commit
  audit, not only the brief. codex (0.149.x) exits nonzero **silently** under `--json` when the
  provider refuses the configured model or reasoning effort, or the account is out of quota —
  nothing on stdout or stderr — so the audit saw an empty error and reported a bare "review failed
  (exit N)" for the one case the diagnostic exists to name. On an opaque, non-timeout audit failure
  carrying no diagnosable stderr, the audit now re-probes the same turn **once without `--json`**
  (read-only, trivial prompt, short timeout) to recover the provider's own sentence, which the
  `/reviewerModel` rejection/usage-limit diagnostics then surface. Best-effort: the commit is
  already blocked fail-closed, and a probe that yields nothing leaves the previous generic message.
  Surfaced and verified by the live release matrix (`claude-codex`).
- The live release matrix (`tools/release_matrix.py`) exercises the Claude Code scenarios again.
  They enabled the reviewer with `toggle.py on` (which the acceptance gate refuses without a
  receipt) and drove the stubbed codex verdict through the pre-streaming `FAKE_CODEX_STDOUT`
  instead of `FAKE_CODEX_VERDICT`, so every Claude scenario failed at setup; the runner now enables
  with `acceptRisk`, derives the stub verdict knob, and reads the release identity from
  `release_versions.RELEASE` instead of a hard-coded literal.

## [1.2.0-beta.1]

**First public release.** Earlier versions were developed privately, so this tag points at a
repository with no public ancestry: there are no `1.0.x` or `1.1.x` tags to compare against, and
none are missing.

It also unifies two version lines that were previously independent. The Claude Code plugin was at
`1.1.3` and the Codex plugin at `0.1.0`; both are now `1.2.0-beta.1`, and every declared version
across both packages is checked against that one identity by `tools/release_versions.py`. The
Codex plugin additionally carries `+codex.<timestamp>` build metadata, which is a cachebuster the
Codex host needs in order to notice a reinstall — it is not part of the release identity.

### Added

- Project-scoped reviewer state on both hosts. Reviewer sessions, stop-supervisor sessions,
  operator-message watermarks and nudge counters are keyed by canonical project, host session,
  role and backend, so one developer session that moves between repositories no longer reuses the
  first repository's reviewer, brief or accumulated findings. Linked worktrees of one repository
  still share state, because they are one project.
- Process-tree termination for Claude Code reviews. A timeout, an Escape cancellation, or the
  death of the hook process now terminates the reviewer and every process it started, including
  test runners that created their own process groups.
- Retention of every terminal review outcome. Timeouts, cancellations, operational failures and
  discarded rulings are recorded in the bounded per-project history as labelled `OUTCOME:`
  entries. None of them overwrites the saved latest ruling, which the next reviewer is shown as
  its own previous findings.
- `/reviewerHistory` (Claude Code) and `$reviewer-agent-codex:reviewer-history` (Codex): report
  or purge one project's retained reviews and saved rulings without uninstalling the plugin.
- Actionable diagnostics when a provider or account refuses a configured model or reasoning
  effort. The failure now names the selection, where it came from, and the command that changes
  it, instead of surfacing as a bare exit code on a permanently blocked repository.
- A reproducible development baseline: a tracked root `.gitignore`, root pytest configuration so
  a bare `pytest` runs only the root suite, and `requirements-dev.txt`.
- A third Claude Code reviewer backend, `claude`, so a Claude Code user can run an independent
  reviewer without installing a second vendor's CLI. **Beta**, like the `pi` backend: both pass
  the automated live matrix, but the combinations with months of daily use behind them are Claude
  Code with the `codex` backend and native Codex. It is opt-in and never the default: the
  review runs on the operator's own Claude subscription quota. The reviewer is a `claude` child
  restricted to `Read`, `Grep` and `Glob` under `--permission-mode dontAsk`, run with
  `--safe-mode` so the operator's hooks, plugins, MCP servers and `CLAUDE.md` cannot load into
  it. It has no git access, so the staged patch is included in its prompt and a patch too large
  to include blocks the commit rather than being truncated. It carries its own model and effort
  slots, its own per-project session slots for the reviewer and stop-supervisor roles, and an
  exhausted-quota diagnostic that names what actually helps instead of reporting a bare exit
  code.
- `/stopContinueWatchdog on [interval]|off|status` (Claude Code): a per-project recovery loop for
  the failure mode where the stop supervisor's API times out, the Stop hook fails open, and the
  agent is left idle with nothing to re-fire supervision. Arms a `CronCreate` cron (interval 1–59
  min, default 3) whose tick re-invokes the idle session so the existing Stop hook supervises it
  again; `CronList` is the source of truth, so arming is idempotent, liveness-correct and
  interval-correct, and a stale cron self-cancels on its next tick once the flag is off. Requires
  `stopContinue` active — the tick relies on the Stop hook, which is inert otherwise. The initial
  design ships the minimal feature (toggle, interval, mid-session and SessionStart arming); a
  block-until-armed cap, fail-open decision markers, and an opt-in alert are documented as deferred
  refinements in `docs/plans/stopcontinue_watchdog.md`.
- Streamed, schema-constrained commit audits (Claude Code, `codex` backend only — not the `pi` or
  `claude` backends, and not the separate native-Codex host plugin). The codex backend runs the
  commit audit as `codex exec … resume --json --output-schema`, so the reviewer returns a strict JSON verdict
  (`verdict`/`findings`/`suggestions`) that the hook reconstructs into the canonical
  `APPROVED`/`REJECTED` text (`is_approved` is unchanged). The `--json` event stream is watched
  against two idle thresholds — first-output (default 30 s) and between-output (default 600 s, which
  must exceed the longest legitimate silence such as a test run) — so a hung reviewer is killed and
  retried once instead of only hitting the total timeout, while a missing or malformed verdict fails
  closed (nonzero, empty), preserving any saved ruling. Set with
  `/reviewerModel firstOutputTimeout|idleTimeout <secs>|clear`,
  `REVIEWER_FIRST_OUTPUT_TIMEOUT_SECS`/`REVIEWER_IDLE_TIMEOUT_SECS`, or `firstOutputTimeoutSecs`/
  `idleTimeoutSecs` in `config.json`.
- Session-scoped reviewer scratch with automatic cleanup (Claude Code, `codex` backend only). Each
  codex-backend audit runs with `TMPDIR` scoped to a per-reviewer-generation scratch dir under the
  system temp base (`REVIEWER_SCRATCH_ROOT`); the dir is removed when the reviewer session rotates,
  and an unconditional `SessionStart` sweep reclaims dirs whose mtime lease is older than
  `REVIEWER_SCRATCH_TTL_S` (default 12 h) for sessions that ended without rotating. This contains and
  reclaims scratch that honors `$TMPDIR` (e.g. `mktemp` with no explicit path). It does **not** reach
  scratch a reviewer or its tooling writes to a hardcoded absolute path outside `$TMPDIR` (for example
  under `/tmp` directly) — that is not under `REVIEWER_SCRATCH_ROOT` and is not reclaimed by the sweep.
  The commit-audit prompt asks the reviewer to keep its scratch under `$TMPDIR` to mitigate that, and
  the low-disk warning is the backstop for whatever still escapes.
- Warn-only low-disk reporting (Claude Code, `codex` backend only). Before each codex-backend audit
  the hook checks free space on the scratch volume and prints a `[reviewerAgent] low disk …` line
  below `REVIEWER_DISK_WARN_BYTES` (default
  2 GiB; `0` disables). It never blocks a commit or changes a verdict.
- Automatic reviewer-session rotation (Claude Code, all backends) after a configured number of
  completed non-retry audits, so a long-lived reviewer thread is periodically re-briefed with the
  current standing brief. Set with
  `/reviewerSession limit <N|off|clear>` or `REVIEWER_SESSION_AUDIT_LIMIT` (the stop-supervisor
  session is left untouched).

### Changed

- Reviewer session inspection and rotation act on the current project only and report the
  canonical project root.
- Unscoped legacy session files are retired rather than resumed. A thread whose originating
  repository cannot be established is not adopted; the next gated action briefs a fresh reviewer.
- The retention cap applies to all history entries, verdicts and outcomes alike.
