# Anvil vendors Pocock's skills, pinned to an upstream commit

Anvil used to ship only its own skills and leave Pocock's to the user (ADR 0007). It now carries the Pocock skills it depends on inside `skills/`, so one plugin install is enough. Each carried skill records the commit of `github.com/mattpocock/skills` it was taken from, so an update can compare against what upstream has since changed. A skill Anvil edits becomes Anvil's own; an update reconciles Anvil's edits with upstream's changes using the recorded commit as the common base, instead of overwriting them.

## Considered Options

- **Leave Pocock's skills to the user's own install (ADR 0007).** Dropped: two plugins to install and keep in step, per harness, and Anvil could not rely on the version it had tested against.
- **Take updates from the local weld fork.** Dropped: it is only as fresh as the last merge of upstream and carries weld's own changes. Upstream is the source.
- **Verbatim copies only, overwritten on every update.** Dropped: Anvil needs to adapt some skills, and an overwrite would lose those edits.

## Consequences

- ADR 0007's bullet "Pocock's skills stay the user's to install" is superseded. The README no longer asks for Pocock's plugin, `skills/harnesses.md` no longer says Anvil does not vendor, and doctor's missing-Pocock-skill note goes away.
- The pins and the map from each Anvil skill to its upstream skill live in one lock file, with a table in the README for readers.
- Anvil vendors the skills it calls or ships on purpose: the 16 already copied, plus `wizard`, added later by ISSUES-16 as a skill Anvil ships in its own right; the lock records 17 in all. It does not vendor `pr`: Anvil's `pr` skill (formerly `ship`) opens the pull requests and replaces Pocock's, and `implement` hands off to it instead of calling it. It starts from upstream's current commit for all of them; the copies had no recorded version and the five older ones are replaced, not archaeologised.
- Upstream is read from `github.com/mattpocock/skills` by default; a local clone (for example `~/workspace/lab/mattpocock/skills`) is used only when the maintainer passes its path. Either way `origin` must be that repository. The first baseline is commit `0cf239c`, taken from the local clone.
- A maintainer script outside `skills/` reports status and runs updates. For an Anvil-owned skill it takes the pinned commit as the common base and merges per file with `git merge-file`; conflicts stay as markers and the pin moves only once they are resolved. It ships to no user.
- Pocock's skills are MIT-licensed, so his copyright and permission notice ships with the vendored and adapted skills: his `LICENSE` is kept in the repo and recorded in the lock file, and an update stops if the upstream licence text changes.
- Anvil's own skills refer to vendored skills as `/anvil:<name>`.
- doctor flags a skill the lock marks as upstream-owned whose hash no longer matches, and names the step: mark it Anvil-owned in the lock.
- Every skill the lock records is exempt from the structural checks that enforce Anvil's own harness wording (the capability-map link, the user-only flags across harnesses, the description length, the sidecar rules), whatever its owner, because vendored skills keep Pocock's wording and sidecars even once Anvil edits a line of one. The exemption follows the lock entry, not the owner: marking a skill Anvil-owned does not bring it under those checks; only a skill absent from the lock is checked.
