"""Structural checks for every skill: frontmatter is valid and bundled files it names exist."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = sorted(p.parent for p in (ROOT / "skills").glob("*/SKILL.md"))
# Vendored skills (ADR 0008) are carried verbatim from upstream, so the harness-wording checks below
# keep Pocock's wording and sidecars, so the harness-wording checks below skip every skill recorded in
# the lock, whatever its owner; only skills absent from the lock are checked.


def lock_recorded(lock: dict) -> set:
    return set(lock["skills"])


VENDORED = lock_recorded(json.loads((ROOT / "skills.lock.json").read_text()))
OWN_SKILLS = [s for s in SKILLS if s.name not in VENDORED]
# Backticked paths inside a skill dir, e.g. `scripts/ship.py`, `format.md`, `trackers/orbit.md`.
REF = re.compile(r"`((?:[\w-]+/)*[\w.-]+\.(?:md|py|html))`")


def frontmatter(skill: Path) -> dict:
    m = re.match(r"---\n(.*?)\n---\n", (skill / "SKILL.md").read_text(), re.S)
    assert m, f"{skill.name}: missing frontmatter"
    out = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        out[k.strip()] = v.strip().strip('"')
    return out


class SkillStructure(unittest.TestCase):
    def test_exemption_covers_every_lock_entry_whatever_its_owner(self):
        lock = {"skills": {"a": {"owner": "upstream"}, "b": {"owner": "anvil"}}}
        self.assertEqual(lock_recorded(lock), {"a", "b"})

    def test_vendored_folder_has_no_nested_copy_of_itself(self):
        for name in VENDORED:
            with self.subTest(skill=name):
                self.assertFalse((ROOT / "skills" / name / name).exists())

    def test_user_only_lists_name_every_user_only_skill(self):
        user_only = {s.name for s in OWN_SKILLS if frontmatter(s).get("disable-model-invocation") == "true"}
        for doc in ("CODING_STANDARDS.md", "CONTRIBUTING.md"):
            line = next(l for l in (ROOT / doc).read_text().splitlines() if "`setup-project`" in l and "`ask`" in l)
            listed = set(re.findall(r"`([\w-]+)`", line.split("(", 1)[1].split(")", 1)[0]))
            self.assertEqual(listed, user_only, doc)

    def test_skills_found(self):
        self.assertGreaterEqual(len(SKILLS), 10)

    def test_user_only_flags_match_across_harnesses(self):
        # ADR 0007: a user-only skill carries every harness's user-only flag at once —
        # Claude's disable-model-invocation, Devin's triggers: [user], and a Codex
        # agents/openai.yaml sidecar that turns implicit invocation off.
        for s in OWN_SKILLS:
            fm = frontmatter(s)
            user_only = fm.get("disable-model-invocation") == "true"
            sidecar = s / "agents" / "openai.yaml"
            triggers = fm.get("triggers", "")
            with self.subTest(skill=s.name):
                if user_only:
                    self.assertIn("user", triggers)
                    self.assertNotIn("model", triggers)
                    self.assertTrue(sidecar.exists(), f"{s.name}: missing agents/openai.yaml")
                    self.assertIn("allow_implicit_invocation: false",
                                  sidecar.read_text())
                else:
                    self.assertNotIn("disable-model-invocation", fm,
                                     f"{s.name}: model-invocable skill has Claude's flag")
                    self.assertNotIn("triggers", fm, f"{s.name}: model-invocable skill has triggers")
                    self.assertFalse(sidecar.exists(),
                                     f"{s.name}: model-invocable skill has agents/openai.yaml")

    def test_frontmatter(self):
        for s in SKILLS:
            with self.subTest(skill=s.name):
                fm = frontmatter(s)
                self.assertEqual(fm.get("name"), s.name)
                if s.name not in VENDORED:
                    self.assertGreater(len(fm.get("description", "")), 40)

    def test_bundled_references_exist(self):
        for s in SKILLS:
            text = (s / "SKILL.md").read_text()
            for ref in set(REF.findall(text)):
                head = ref.split("/")[0]
                # only check paths that look bundled with this skill
                if (s / head).exists():
                    with self.subTest(skill=s.name, ref=ref):
                        self.assertTrue((s / ref).exists())

    def test_plugin_manifests(self):
        import json
        manifests = {
            harness: json.loads((ROOT / folder / "plugin.json").read_text())
            for harness, folder in {
                "claude": ".claude-plugin",
                "codex": ".codex-plugin",
                "devin": ".devin-plugin",
            }.items()
        }
        for field in ("name", "version", "description"):
            values = {h: m.get(field) for h, m in manifests.items()}
            self.assertEqual(len(set(values.values())), 1, f"{field} differs across manifests: {values}")
        for harness, m in manifests.items():
            with self.subTest(harness=harness):
                self.assertEqual(m["name"], "anvil")
                self.assertRegex(m["version"], r"^\d+\.\d+\.\d+$")
                self.assertGreater(len(m.get("description", "")), 40)

    def test_claude_manifest_stop_hook_calls_a_bundled_script(self):
        import json
        hooks = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["hooks"]["Stop"]
        command = hooks[0]["hooks"][0]["command"]
        self.assertTrue((ROOT / command.split("${CLAUDE_PLUGIN_ROOT}/")[1].rstrip('"')).is_file(), command)

    def test_codex_marketplace(self):
        import json
        market = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        entry = next(p for p in market["plugins"] if p["name"] == "anvil")
        plugin_root = (ROOT / entry["source"]["path"]).resolve()
        self.assertTrue((plugin_root / ".codex-plugin/plugin.json").exists())


CAPABILITY_MAP = ROOT / "skills" / "harnesses.md"


class CapabilityMap(unittest.TestCase):
    """skills/harnesses.md is a plain file beside the skill folders, linked once by every skill."""

    def test_map_exists_and_is_not_a_skill(self):
        self.assertTrue(CAPABILITY_MAP.is_file())
        # a skill is a directory holding SKILL.md; the map is a bare file at the skills root
        self.assertFalse((CAPABILITY_MAP.parent / CAPABILITY_MAP.stem).is_dir())

    def test_every_skill_links_the_map_exactly_once(self):
        for s in OWN_SKILLS:
            text = (s / "SKILL.md").read_text()
            with self.subTest(skill=s.name):
                self.assertEqual(text.count("harnesses.md"), 1)
                self.assertIn("](../harnesses.md)", text)

    def test_map_covers_every_fallback(self):
        text = CAPABILITY_MAP.read_text()
        low = text.lower()
        for needle in ("skill tool", "multiple-choice", "sub-agent", "refus", "pocock", "degraded"):
            with self.subTest(needle=needle):
                self.assertIn(needle, low)
        # the skill-call fallback resolves a namespaced name and stops on an ambiguous bare name
        self.assertIn("namespaced", low)
        self.assertIn("ambiguous", low)
        # numbered text-block questions carry a recommendation
        self.assertIn("numbered text blocks", low)
        self.assertIn("recommendation", low)
        # spec mode without parallel sub-agents dispatches one Implementer at a time
        self.assertIn("one at a time", low)
        # the refusal rule: inferring a script's output is a forbidden workaround
        self.assertIn("workaround", low)
        # the reported result comes from a real run, never an inferred one
        self.assertIn("real run", low)
        # the ban on workarounds names its scope: the skill itself and a dispatched subagent
        self.assertIn("another way around", low)
        self.assertIn("in a subagent it dispatches", low)

    def test_refused_action_rule_is_stated_only_in_the_capability_map(self):
        sentence = "a refused action ends the step as a blocker"
        self.assertIn(sentence, CAPABILITY_MAP.read_text().lower())
        for name in ("implement", "implementer"):
            files = [f for f in (ROOT / "skills" / name).rglob("*") if f.is_file()]
            self.assertTrue(files)
            for f in files:
                with self.subTest(file=str(f.relative_to(ROOT))):
                    self.assertNotIn(sentence, f.read_text().lower())
            with self.subTest(skill=name):
                text = (ROOT / "skills" / name / "SKILL.md").read_text()
                self.assertEqual(text.count("(../harnesses.md)"), 1)


AGENTS = ROOT / "agents"


def agent(name: str) -> tuple:
    """Return (frontmatter dict, body) of agents/<name>.md; a list value is a comma-separated string."""
    m = re.match(r"---\n(.*?)\n---\n(.*)", (AGENTS / f"{name}.md").read_text(), re.S)
    assert m, f"{name}: missing frontmatter"
    fields = {k.strip(): v.strip().strip('"') for k, _, v in (l.partition(":") for l in m.group(1).splitlines())}
    return fields, m.group(2)


def listed(fields: dict, key: str) -> list:
    return [t.strip() for t in fields.get(key, "").split(",") if t.strip()]


class ClaudeAgents(unittest.TestCase):
    """Three thin Claude agent definitions at the plugin root (ADR 0009); other harnesses keep prose dispatches."""

    def test_exactly_three_definitions_and_no_code_reviewer(self):
        self.assertEqual(sorted(p.stem for p in AGENTS.glob("*.md")), ["checker", "implementer", "merger"])

    def test_each_sets_name_description_model_and_tools(self):
        for name in ("implementer", "checker", "merger"):
            with self.subTest(agent=name):
                fields, _ = agent(name)
                self.assertEqual(fields["name"], name)
                self.assertTrue(fields["description"] and fields["model"] and listed(fields, "tools"))

    def test_checker_has_no_edit_or_write_tool(self):
        tools = listed(agent("checker")[0], "tools")
        self.assertFalse({"Edit", "Write", "NotebookEdit"} & set(tools), tools)

    def test_merger_lists_git_only(self):
        # the format cannot narrow Bash to git, so Bash alone is the whole list
        self.assertEqual(listed(agent("merger")[0], "tools"), ["Bash"])

    def test_implementer_preloads_implementer_and_not_implement(self):
        self.assertEqual(listed(agent("implementer")[0], "skills"), ["anvil:implementer"])

    def test_definitions_are_thin_and_restate_no_steps(self):
        for name in ("implementer", "checker", "merger"):
            with self.subTest(agent=name):
                body = agent(name)[1]
                self.assertLess(len(body.strip().splitlines()), 8)
                self.assertNotRegex(body, r"(?m)^\s*(\d+\.|[-*]) ")

    def test_codex_and_devin_manifests_do_not_reference_the_definitions(self):
        for folder in (".codex-plugin", ".devin-plugin"):
            with self.subTest(folder=folder):
                self.assertNotIn("agents", (ROOT / folder / "plugin.json").read_text())


WORKFLOW = ROOT / "workflows" / "implement-loop.js"
SPEC_MODE = ROOT / "skills" / "implement" / "spec-mode.md"


class ClaudeWorkflowDriver(unittest.TestCase):
    """The Claude driver (ADR 0009): a plugin Dynamic Workflow in workflows/, with spec mode's prose as the fallback."""

    def test_workflow_file_starts_with_a_literal_meta_block(self):
        text = WORKFLOW.read_text()
        self.assertRegex(text, r"\Aexport const meta = \{\n  name: 'implement-loop',\n  description: '[^'\n]+',\n\}")

    def test_script_obeys_the_runtime_limits(self):
        text = WORKFLOW.read_text()
        for banned in ("import(", "Date.now", "Math.random", "new Date()", "require("):
            with self.subTest(banned=banned):
                self.assertNotIn(banned, text)
        self.assertNotRegex(text, r"(?m)^import ")

    def test_script_runs_no_verify_command_and_only_the_gate_judges_done(self):
        text = WORKFLOW.read_text()
        for verify in ("--verify", "unittest", "npm test", "pytest"):
            with self.subTest(verify=verify):
                self.assertNotIn(verify, text)
        self.assertRegex(text, r"""the `implementer` skill\\'s "Gate" section""")
        self.assertRegex(text, r"gate\.verdict === 'passed'")
        self.assertRegex(text, r"merged\.verdict === 'passed'")

    def test_script_never_reviews_by_the_builder(self):
        text = WORKFLOW.read_text()
        self.assertRegex(text, r"const review = [^\n]*\n[^\n]*code-review skill")
        self.assertNotRegex(text, r"const review = [^\n]*\n[^\n]*implementer")

    def test_script_writes_the_dispatch_marker_and_always_removes_it(self):
        text = WORKFLOW.read_text()
        self.assertRegex(text, r"\.scratch/dispatch\.json[^\n]*removes_tests")
        self.assertRegex(text, r"finally \{\n\s+off = await marker\(t, false\)")
        self.assertRegex(text, r"marker_removed: !!off && off\.done === true")

    def test_a_failed_marker_write_runs_nothing(self):
        text = WORKFLOW.read_text()
        self.assertRegex(text, r"const on = await marker\(t, true\)\n  if \(!on \|\| on\.done !== true\) \{\n[^\n]*nothing ran[^\n]*\n    continue")

    def test_open_review_findings_after_the_last_round_are_a_stop(self):
        text = WORKFLOW.read_text()
        self.assertRegex(text, r"if \(!stop && \(pending \|\|[^\n]*\n[^\n]*review findings were still open")
        self.assertRegex(text, r"    pending = true\n")

    def test_fix_rounds_follow_the_setting_and_a_gate_without_result_file_is_a_stop(self):
        text = WORKFLOW.read_text()
        self.assertRegex(text, r"One build, then at most maxAttempts fix rounds[^\n]*\n[^\n]*\n  let[^\n]*\n  for \(let fixes = 0; fixes <= maxAttempts")
        self.assertRegex(text, r"const judged = g => [^\n]*result_file\.trim\(\) !== ''")
        self.assertRegex(text, r"if \(!judged\(gate\)\) \{ stop = 'gate agent returned no result_file'")
        self.assertRegex(text, r"const done = judged\(merged\) && merged\.verdict === 'passed'")

    def test_spec_mode_prose_writes_and_removes_the_marker(self):
        text = SPEC_MODE.read_text()
        self.assertRegex(text, r"Before the first implementer of a ticket starts, a subagent writes `<repo>/\.scratch/dispatch\.json`")
        self.assertRegex(text, r"\.scratch/dispatch\.json`[^\n]*and removes it when the ticket ends, whatever the outcome")

    def test_capability_map_names_the_workflow_and_its_prose_fallback(self):
        text = CAPABILITY_MAP.read_text()
        self.assertRegex(text, r"(?i)\| Dynamic Workflow[^\n]*spec mode[^\n]*\|")
        self.assertRegex(text, r"(?m)^## Spec mode without Dynamic Workflows\n\n[^\n]*`driver: native`[^\n]*`workflows/implement-loop\.js`[^\n]*\n")


if __name__ == "__main__":
    unittest.main()
