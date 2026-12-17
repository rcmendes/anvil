# Coding standards

Anvil's code is prose: `skills/<name>/SKILL.md`. These are the rules `code-review`'s Standards axis checks a change against.

## Skill files

- One folder per skill, one `SKILL.md` inside. The folder name equals the frontmatter `name`.
- Frontmatter has `name` and a quoted `description`. The description says what the skill does and when to use it, in one or two sentences.
- Set `disable-model-invocation: true` on skills the user starts on purpose (`setup-project`, `specify`, `decompose`, `implement`, `ship`, `standards-review`, `ask`, `shape`, `retro`, `config`, `walkthrough`). Leave it off for skills a model should reach for on its own (`boot`, `grill`, `doctor` (called by `boot`)).
- Start the body with `# <Name>` and a one-line statement of the job.
- A skill adapted from another source says so right after that line: `Adapted from <source> (<skill>), <licence>.`
- Steps are numbered, imperative, and name the exact file, command or skill they use. No step says "as appropriate" without saying who decides.

## Wrapper skills

A wrapper (`grill`) adds anvil context to another skill and nothing else.

- It states what it adds and what stays with the wrapped skill.
- It adds no interview rules, question formats or file formats. If a rule is needed, it belongs in the wrapped skill.
- It points at the wrapped skill by name and never copies its text.

## Reading project context

- Read `docs/agents/layout.md` for topology and `docs/agents/issue-tracker.md` for tracker operations. Never hard-code a tracker, a repo path or a verify command.
- When `layout.md` is missing, say so, point at `/anvil:setup-project`, and stop or fall back as the skill defines.
- Glossary terms and ADRs go to the repo that owns them, per `GLOSSARY-MAP.md`, never to a single root file in multi-repo workspaces.

## Agents and context

- Facts from the codebase come from a sub-agent that returns a summary. Raw file contents stay out of the main context.
- Decisions belong to the user. A skill asks and waits; it never answers for them.
- Work that outlives the conversation is recorded in the tracker, not in the chat.

## Writing

- Plain, direct sentences. Define a term once, then keep using it.
- No instruction a skill cannot act on, and no text repeated across skills when one skill can point at the other.
- Shortcuts with a known limit say so in the file: what the limit is and when to upgrade.
