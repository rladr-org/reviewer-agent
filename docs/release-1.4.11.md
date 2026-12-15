# Release notes for 1.4.11

Codex sends its final response directly. Reviewer Agent checks completion through
the native Stop hook after Codex emits the response. Approval ends the turn
silently. A rejection asks Codex to continue the remaining authorized work.

Codex Desktop can collapse earlier or resumed activity after a rejection. The
first answer may stay visible while work continues. Press Escape to cancel a
running Stop review.

Start a fresh Codex session after updating. Review any hooks Codex marks as
modified. The update preserves repository settings and existing risk acceptance.

See the [changelog](../CHANGELOG.md) and [update guide](../AGENT_UPDATE.md).
