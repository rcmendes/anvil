# Work tracking

Read only when `docs/agents/work-tracking.md` exists, in both modes. Use its operations by name, with one agent identity `<name>` for the whole run (in spec mode, the dispatcher gives each implementer its own).

- **Implementer side.** Claim, heartbeat, checkpoint, blocked, submit and failure handling are written in the `implementer` skill (ADR 0004); this file covers only the dispatcher side. Give each implementer its own `<name>`, and keep that `<name>` for every re-dispatch on the same ticket: its plain "claim" then renews its own lease, live or stale, with no takeover.
- **Gate result.** When the project's copy has "record gate", run it yourself after each gate run you accept (the implementer's, in ticket mode, once you have its report); the implementer never does.
- When the input is a spec, also read "Work tracking (spec mode)" in [spec-mode.md](spec-mode.md).
