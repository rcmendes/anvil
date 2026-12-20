"""`doctor` diagnoses the project and the machine config and writes nothing.

Every test builds its project and its Library in a temp folder and passes the Library path
explicitly: nothing here reads or writes the real machine config (`~/.anvil`, `ANVIL_HOME`).
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "doctor" / "scripts"))
import doctor  # noqa: E402

TRACKERS = ROOT / "skills" / "setup-project" / "trackers"
SHIPPED = ROOT / "skills" / "config" / "library"

SINGLE = """---
topology: single
isolation: worktree
max_attempts: 3
verify_timeout_minutes: 30
reviewer: claude:opus
driver: native
verify: python3 -m unittest discover -s tests
glossary: GLOSSARY.md
adr: docs/adr/
standards:
  - language: kotlin
    source: preset
design: [hexagonal]   # a comment
---
One repo.
"""
MULTI = """---
topology: multi-repo
isolation: worktree
max_attempts: 3
verify_timeout_minutes: 30
reviewer: claude:opus
driver: native
glossary: GLOSSARY.md
adr: docs/adr/
contexts:
  - name: api
    path: ./api
    verify: make test
  - name: web
    path: ./web
    verify: pnpm test
standards: []
design: []
---
Two repos.
"""
WORKSPACE = "repos:\n  - name: api\n    path: ./api\n    role: backend\n  - name: web\n    path: ./web\n    role: ui\n"
MAP = "- api: api/GLOSSARY.md, api/docs/adr/\n- web: web/GLOSSARY.md, web/docs/adr/\n"


def put(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def snapshot(folder: Path) -> dict:
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.proj, self.lib = self.tmp / "proj", self.tmp / "lib"
        self.proj.mkdir()
        self.lib.mkdir()

    def single(self, layout=SINGLE):
        put(self.proj / "docs/agents/layout.md", layout)
        put(self.proj / "docs/agents/domain.md", "# Domain docs\n")
        put(self.proj / "docs/agents/issue-tracker.md", "github_repo: a/b\n\n" + (TRACKERS / "github.md").read_text())
        put(self.proj / ".gitignore", ".worktrees/\n")
        return self.proj

    def multi(self, layout=MULTI):
        put(self.proj / "docs/agents/layout.md", layout)
        put(self.proj / "docs/agents/domain.md", "# Domain docs\n")
        put(self.proj / "docs/agents/issue-tracker.md", (TRACKERS / "local.md").read_text())
        put(self.proj / ".agents/workspace.yaml", WORKSPACE)
        put(self.proj / "GLOSSARY-MAP.md", MAP)
        for repo in ("api", "web"):
            (self.proj / repo / ".git").mkdir(parents=True, exist_ok=True)
            put(self.proj / repo / ".gitignore", "node_modules\n.worktrees/\n")
        return self.proj

    def check(self, library="lib", **kw):
        kw.setdefault("harness", "codex")  # agent definitions are a Claude Code matter
        problems, notes = doctor.check_project(self.proj, SHIPPED, self.lib if library == "lib" else library, **kw)
        return [(p.relative_to(self.proj).as_posix(), m) for p, _, m in problems], notes

    def faults(self, **kw):
        return self.check(**kw)[0]

    def assertFault(self, file, fragment, **kw):
        found = self.faults(**kw)
        self.assertTrue(any(f == file and fragment in m for f, m in found), f"{file}: {fragment!r} not in {found}")


class Layout(Base):
    def test_healthy_single_is_clean(self):
        self.single()
        self.assertEqual(self.check(), ([], []))

    def test_healthy_multi_repo_is_clean(self):
        self.multi()
        self.assertEqual(self.check(), ([], []))

    def test_front_matter_reader_handles_nested_lists_inline_lists_and_comments(self):
        fm = doctor.front_matter(MULTI)
        self.assertEqual(fm["contexts"], [{"name": "api", "path": "./api", "verify": "make test"},
                                          {"name": "web", "path": "./web", "verify": "pnpm test"}])
        self.assertEqual(doctor.front_matter(SINGLE)["design"], ["hexagonal"])
        self.assertEqual(doctor.front_matter(SINGLE)["standards"], [{"language": "kotlin", "source": "preset"}])

    def test_missing_layout_stops_with_a_pointer(self):
        problems, _ = doctor.check_project(self.proj, SHIPPED, self.lib)
        self.assertEqual([(p.relative_to(self.proj).as_posix(), m) for p, _, m in problems],
                         [("docs/agents/layout.md", "missing; run /anvil:setup-project")])

    def test_unknown_topology(self):
        self.single(SINGLE.replace("topology: single", "topology: mono"))
        self.assertFault("docs/agents/layout.md", "topology")

    def test_isolation_missing_or_unknown(self):
        self.single(SINGLE.replace("isolation: worktree\n", ""))
        self.assertFault("docs/agents/layout.md", "isolation")
        self.single(SINGLE.replace("worktree", "clone"))
        self.assertFault("docs/agents/layout.md", "isolation")

    def test_missing_verify_is_a_note(self):
        self.single(SINGLE.replace("verify: python3 -m unittest discover -s tests\n", ""))
        faults, notes = self.check()
        self.assertEqual(faults, [])
        self.assertTrue(any("verify" in n for n in notes), notes)

    def test_missing_sibling_files(self):
        self.single()
        (self.proj / "docs/agents/domain.md").unlink()
        (self.proj / "docs/agents/issue-tracker.md").unlink()
        self.assertFault("docs/agents/domain.md", "missing")
        self.assertFault("docs/agents/issue-tracker.md", "missing")

    def test_multi_repo_context_path_missing_or_not_a_repo(self):
        self.multi()
        shutil.rmtree(self.proj / "web")
        shutil.rmtree(self.proj / "api/.git")
        self.assertFault("docs/agents/layout.md", "web")
        self.assertFault("docs/agents/layout.md", "api")

    def test_multi_repo_without_contexts(self):
        self.multi(MULTI.split("contexts:")[0] + "---\n")
        self.assertFault("docs/agents/layout.md", "contexts")


class Maps(Base):
    def test_multi_repo_needs_both_maps_and_monorepo_the_glossary_map(self):
        self.multi()
        (self.proj / ".agents/workspace.yaml").unlink()
        (self.proj / "GLOSSARY-MAP.md").unlink()
        self.assertFault(".agents/workspace.yaml", "missing")
        self.assertFault("GLOSSARY-MAP.md", "missing")
        self.multi(MULTI.replace("multi-repo", "monorepo"))
        (self.proj / ".agents/workspace.yaml").unlink()
        self.assertEqual([f for f, _ in self.faults() if f == ".agents/workspace.yaml"], [])

    def test_context_in_one_source_but_not_another(self):
        self.multi()
        put(self.proj / ".agents/workspace.yaml", WORKSPACE.split("  - name: web")[0])
        put(self.proj / "GLOSSARY-MAP.md", MAP + "- ghost: ghost/GLOSSARY.md, ghost/docs/adr/\n")
        self.assertFault(".agents/workspace.yaml", "web")
        self.assertFault("GLOSSARY-MAP.md", "ghost")

    def test_workspace_path_differs_from_layout(self):
        self.multi()
        put(self.proj / ".agents/workspace.yaml", WORKSPACE.replace("./web", "./frontend"))
        self.assertFault(".agents/workspace.yaml", "web")

    def test_map_paths_differ_from_layout(self):
        self.multi()
        put(self.proj / "GLOSSARY-MAP.md", MAP.replace("web/GLOSSARY.md", "web/docs/GLOSSARY.md")
            .replace("api/docs/adr/", "api/adr/"))
        found = self.faults()
        self.assertIn("GLOSSARY-MAP.md", [f for f, _ in found])
        self.assertEqual(len([1 for f, _ in found if f == "GLOSSARY-MAP.md"]), 2)

    def test_missing_glossary_or_adr_folder_is_not_a_fault(self):
        self.multi()
        self.assertEqual(self.check(), ([], []))
        self.assertFalse((self.proj / "api/GLOSSARY.md").exists())


class Names(Base):
    """The presets, design profiles and guidelines the layout names."""

    def test_missing_standards_path(self):
        self.single(SINGLE.replace("source: preset", "source: docs/standards/kotlin.md"))
        self.assertFault("docs/agents/layout.md", "docs/standards/kotlin.md")
        put(self.proj / "docs/standards/kotlin.md", "# Kotlin\n")
        self.assertEqual(self.check(), ([], []))

    def test_language_with_no_preset_needs_extensions(self):
        self.single(SINGLE.replace("kotlin", "elixir"))
        self.assertFault("docs/agents/layout.md", "elixir")
        self.single(SINGLE.replace("kotlin", "elixir").replace("source: preset", "source: preset\n    extensions: [ex]"))
        self.assertEqual(self.check(), ([], []))

    def test_library_language_counts_as_a_preset(self):
        self.single(SINGLE.replace("kotlin", "elixir"))
        put(self.lib / "languages/elixir.md", "---\nname: elixir\n---\n")
        self.assertEqual(self.check(), ([], []))

    def test_unknown_design_profile(self):
        self.single(SINGLE.replace("[hexagonal]", "[hexagonal, onion]"))
        self.assertFault("docs/agents/layout.md", "onion")

    def test_library_design_profile_is_found_and_a_path_must_exist(self):
        self.single(SINGLE.replace("[hexagonal]", "[mine, docs/design.md]"))
        put(self.lib / "design/mine.md", "---\nname: mine\n---\n")
        self.assertFault("docs/agents/layout.md", "docs/design.md")
        self.assertEqual(len(self.faults()), 1)

    def test_context_level_keys_are_checked(self):
        self.multi(MULTI.replace("    verify: pnpm test", "    verify: pnpm test\n    design: [onion]"))
        self.assertFault("docs/agents/layout.md", "onion")

    def test_guideline_not_on_this_machine_is_a_note(self):
        self.single(SINGLE.replace("design:", "guidelines: [kotlin-backend]\ndesign:"))
        faults, notes = self.check()
        self.assertEqual(faults, [])
        self.assertTrue(any("kotlin-backend" in n for n in notes), notes)
        put(self.lib / "guidelines/kotlin-backend.md", "---\nname: kotlin-backend\n---\n")
        self.assertEqual(self.check(), ([], []))

    def test_no_library_on_this_machine_still_checks_shipped_names(self):
        self.single()
        self.assertEqual(self.check(library=None), ([], []))


class Adapters(Base):
    def test_stale_adapter_copy_names_what_differs(self):
        self.single()
        f = self.proj / "docs/agents/issue-tracker.md"
        f.write_text(f.read_text().replace("### comment", "### remark", 1))
        found = self.faults()
        self.assertEqual([x for x, _ in found], ["docs/agents/issue-tracker.md"])
        self.assertIn("comment", found[0][1])

    def test_edited_adapter_section_is_stale(self):
        self.single()
        f = self.proj / "docs/agents/issue-tracker.md"
        f.write_text(f.read_text().replace("### fetch\n", "### fetch\nEdited line.\n", 1))
        self.assertFault("docs/agents/issue-tracker.md", "fetch")

    def test_project_settings_before_the_adapter_are_not_a_difference(self):
        self.single()
        f = self.proj / "docs/agents/issue-tracker.md"
        f.write_text("github_repo: other/repo\nextra: 1\n\n" + f.read_text().split("\n\n", 1)[1])
        self.assertEqual(self.check(), ([], []))

    def test_other_tracker_and_unknown_tracker_are_not_compared(self):
        self.single()
        (self.proj / "docs/agents/issue-tracker.md").write_text("# Tracker adapter: other\n\nWe use a spreadsheet.\n")
        self.assertEqual(self.check(), ([], []))
        (self.proj / "docs/agents/issue-tracker.md").write_text("# Tracker adapter: Trello\n")
        faults, notes = self.check()
        self.assertEqual(faults, [])
        self.assertTrue(any("Trello" in n for n in notes), notes)

    def test_work_tracking_copy_is_compared_with_the_adapters(self):
        self.single()
        put(self.proj / "docs/agents/issue-tracker.md", (TRACKERS / "orbit.md").read_text())
        put(self.proj / "docs/agents/work-tracking.md", (TRACKERS / "orbit.work-tracking.md").read_text())
        self.assertEqual(self.faults(board=[self.proj]), [])
        f = self.proj / "docs/agents/work-tracking.md"
        f.write_text(f.read_text().replace("### heartbeat", "### pulse"))
        self.assertFault("docs/agents/work-tracking.md", "heartbeat", board=[self.proj])


class Environment(Base):
    def test_worktree_isolation_needs_the_gitignore_entry_in_every_repo(self):
        self.single()
        (self.proj / ".gitignore").write_text("node_modules\n")
        self.assertFault(".gitignore", ".worktrees")
        self.multi()
        (self.proj / "web/.gitignore").unlink()
        (self.proj / "api/.gitignore").write_text("/.worktrees\n")
        self.assertEqual([f for f, _ in self.faults()], ["web/.gitignore"])

    def test_branch_isolation_needs_no_gitignore_entry(self):
        self.single(SINGLE.replace("worktree", "branch"))
        (self.proj / ".gitignore").unlink()
        self.assertEqual(self.check(), ([], []))

    def _tracked(self):
        self.multi()
        put(self.proj / "docs/agents/issue-tracker.md", (TRACKERS / "orbit.md").read_text())
        put(self.proj / "docs/agents/work-tracking.md", (TRACKERS / "orbit.work-tracking.md").read_text())

    def test_repo_missing_from_the_board(self):
        self._tracked()
        self.assertFault("docs/agents/layout.md", "web", board=[self.proj / "api"])
        self.assertEqual(self.faults(board=[self.proj / "api", self.proj / "web"]), [])

    def test_board_is_not_checked_without_work_tracking_or_without_members(self):
        self.multi()
        self.assertEqual(self.faults(board=[]), [])
        self._tracked()
        self.assertEqual(self.faults(board=None), [])


class Machine(Base):
    def test_missing_machine_config_is_a_note(self):
        problems, notes = doctor.check_machine(SHIPPED, self.tmp / "nowhere")
        self.assertEqual(problems, [])
        self.assertEqual(len(notes), 1)

    def test_library_fault_is_reported_with_its_file(self):
        bad = put(self.lib / "languages/go.md", "no front matter\n")
        problems, _ = doctor.check_machine(SHIPPED, self.lib)
        self.assertEqual([p for p, _, _ in problems], [bad])


    def test_bad_isolation_in_config_yaml_is_reported_like_the_config_skill_does(self):
        home = self.tmp / "home"
        (home / "library").mkdir(parents=True)
        cfg = put(home / "config.yaml", "languages: {}\nisolation: teleport\n")
        problems, _ = doctor.check_machine(SHIPPED, home / "library")
        self.assertEqual(problems, [(cfg, 2, "unknown isolation `teleport`; use one of worktree, branch")])
        put(cfg, "isolation: branch\nlanguages: {}\n")
        self.assertEqual(doctor.check_machine(SHIPPED, home / "library")[0], [])

    def test_one_definition_of_the_allowed_isolations(self):
        sys.path.insert(0, str(ROOT / "skills" / "config" / "scripts"))
        import machine
        import resolve
        self.assertIs(machine.ISOLATIONS, resolve.ISOLATIONS)
        for f in ("doctor/scripts/doctor.py", "config/scripts/machine.py"):
            self.assertNotIn("ISOLATIONS = (", (ROOT / "skills" / f).read_text(), f)

    def test_empty_anvil_home_falls_back_to_home_dot_anvil_in_every_script(self):
        import subprocess
        cwd = self.tmp / "cwd"
        put(cwd / "library/languages/go.md", "no front matter\n")  # what a cwd-relative path would find
        home = self.tmp / "home"
        home.mkdir()
        env = {**os.environ, "ANVIL_HOME": "", "HOME": str(home)}
        for script, extra in (("config/scripts/resolve.py", ["--check"]), ("doctor/scripts/doctor.py", ["--scope", "machine"])):
            with self.subTest(script=script):
                r = subprocess.run([sys.executable, "-B", str(ROOT / "skills" / script), *extra],
                                   cwd=cwd, env=env, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse((home / ".anvil").exists())


class Cli(Base):
    def run_cli(self, *args):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = doctor.main(["--root", str(self.proj), "--library", str(self.lib), *args])
        return code, out.getvalue()

    def test_reports_each_fault_with_its_file_and_exits_1(self):
        self.multi()
        (self.proj / "docs/agents/domain.md").unlink()
        put(self.lib / "languages/go.md", "no front matter\n")
        code, out = self.run_cli()
        self.assertEqual(code, 1)
        self.assertIn("docs/agents/domain.md: missing", out)
        self.assertIn(str(self.lib / "languages/go.md"), out)

    def test_scopes(self):
        self.multi()
        put(self.lib / "languages/go.md", "no front matter\n")
        self.assertEqual(self.run_cli("--scope", "project")[0], 0)
        self.assertEqual(self.run_cli("--scope", "machine")[0], 1)

    def test_changes_no_file_in_either_scope(self):
        self.multi()
        put(self.lib / "languages/go.md", "no front matter\n")
        (self.proj / "docs/agents/domain.md").unlink()
        before = (snapshot(self.proj), snapshot(self.lib), snapshot(SHIPPED))
        for scope in ("project", "machine", "all"):
            self.run_cli("--scope", scope)
        self.assertEqual((snapshot(self.proj), snapshot(self.lib), snapshot(SHIPPED)), before)

    def test_the_default_library_follows_anvil_home(self):
        self.multi()
        home = self.tmp / "home"
        put(home / "library/languages/go.md", "no front matter\n")
        old = os.environ.get("ANVIL_HOME")
        os.environ["ANVIL_HOME"] = str(home)
        self.addCleanup(lambda: os.environ.pop("ANVIL_HOME") if old is None else os.environ.update(ANVIL_HOME=old))
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = doctor.main(["--root", str(self.proj)])
        self.assertEqual(code, 1)
        self.assertIn(str(home / "library/languages/go.md"), out.getvalue())


class Loop(Base):
    """A half-installed autonomous loop: gate script, agent definitions, layout.md settings."""

    def plugin(self, gate="gate", pin=True, agents=doctor.AGENTS):
        plug = self.proj / "plug"
        if gate is not None:
            put(plug / doctor.GATE, gate)
        if pin:
            put(plug / doctor.GATE_PIN, doctor.LOCKFILE.hash_file(plug / doctor.GATE) + "\n")
        for name in agents:
            put(plug / "agents" / f"{name}.md", "---\nname: x\n---\n")
        return plug

    def test_a_missing_gate_script_is_reported(self):
        self.single()
        self.assertFault("plug/skills/implement/scripts/gate.py", "gate script is missing", plugin=self.plugin(gate=None, pin=False))

    def test_a_changed_gate_script_is_reported(self):
        self.single()
        plug = self.plugin()
        put(plug / doctor.GATE, "edited")
        self.assertFault("plug/skills/implement/scripts/gate.py", "changed from its recorded fingerprint", plugin=plug)

    def test_an_unchanged_gate_script_is_not_reported(self):
        self.single()
        self.assertEqual(self.check(plugin=self.plugin(), harness="claude"), ([], []))

    def test_no_recorded_fingerprint_is_a_note_that_says_not_run(self):
        self.single()
        problems, notes = self.check(plugin=self.plugin(pin=False))
        self.assertEqual(problems, [])
        self.assertTrue(any(n.startswith("not run") and "gate script" in n for n in notes), notes)

    def assert_gate_recorded(self, plugin):
        """Not via `check()`, which makes paths relative to the project: the gate lives under the plugin."""
        problems, _ = doctor.check_project(self.proj, SHIPPED, self.lib, plugin=plugin, harness="codex")
        self.assertEqual([m for _, _, m in problems], [], "gate.py changed: re-record its hash with "
                         "`python3 -c \"import sys; sys.path.insert(0, 'skills/doctor/scripts'); import doctor; "
                         "print(doctor.LOCKFILE.hash_file('skills/implement/scripts/gate.py'))\" > skills/doctor/gate.sha256`")

    def test_the_shipped_gate_matches_its_recorded_fingerprint(self):
        self.single()
        self.assert_gate_recorded(ROOT)

    def test_a_changed_gate_shows_the_re_record_command_not_a_crash(self):
        self.single()
        plug = self.plugin()
        put(plug / doctor.GATE, "edited")
        with self.assertRaises(AssertionError) as caught:
            self.assert_gate_recorded(plug)
        self.assertIn("re-record its hash with", str(caught.exception))
        self.assertIn("changed from its recorded fingerprint", str(caught.exception))

    def test_a_plugin_copy_without_the_gate_script_still_runs_every_check(self):
        import subprocess
        self.single()
        copy = self.tmp / "plugin-copy"
        shutil.copytree(ROOT / "skills", copy / "skills", ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
        (copy / doctor.GATE).unlink()
        run = subprocess.run([sys.executable, "-B", str(copy / "skills/doctor/scripts/doctor.py"), "--root", str(self.proj),
                              "--library", str(self.lib), "--scope", "project", "--harness", "codex"], capture_output=True, text=True)
        self.assertNotIn("Traceback", run.stderr)
        self.assertIn("the gate script is missing", run.stdout)
        self.assertIn("not run: the loop settings", run.stdout)
        self.assertEqual(run.returncode, 1)

    def test_each_missing_agent_definition_is_its_own_line_on_claude(self):
        self.single()
        plug = self.plugin(agents=("implementer",))
        found = self.faults(plugin=plug, harness="claude")
        self.assertEqual(sorted(m for _, m in found), sorted(f"agent definition `{n}` is missing; reinstall the anvil plugin" for n in ("checker", "merger")))

    def test_agent_definitions_are_not_required_on_other_harnesses(self):
        self.single()
        self.assertEqual(self.faults(plugin=self.plugin(agents=()), harness="devin"), [])

    def test_an_unknown_harness_says_not_run(self):
        self.single()
        notes = self.check(plugin=self.plugin(agents=()), harness=None)[1]
        self.assertTrue(any(n.startswith("not run") and "agent definitions" in n for n in notes), notes)

    def test_verify_missing_is_still_reported_per_scope(self):
        self.single(SINGLE.replace("verify: python3 -m unittest discover -s tests\n", ""))
        self.assertTrue(any("no `verify`" in n for n in self.check()[1]))

    def test_unset_settings_are_one_note_each_and_no_problem(self):
        self.single(SINGLE.replace("max_attempts: 3\nverify_timeout_minutes: 30\nreviewer: claude:opus\ndriver: native\n", ""))
        problems, notes = self.check()
        self.assertEqual(problems, [])
        for key in ("max_attempts", "verify_timeout_minutes", "reviewer", "driver"):
            self.assertEqual(len([n for n in notes if f"`{key}` is not set" in n]), 1, notes)

    def test_an_invalid_setting_is_a_problem_including_one_with_a_trailing_comment(self):
        self.single(SINGLE.replace("max_attempts: 3", "max_attempts: 0").replace("driver: native", "driver: native   # fast"))
        found = self.faults()
        self.assertEqual(sorted(m.split("`")[1] for f, m in found if f == "docs/agents/layout.md" and "invalid value" in m),
                         ["driver", "max_attempts"])

    def test_this_repo_has_no_loop_problem(self):
        problems, _ = doctor.check_project(ROOT, SHIPPED, None, harness="codex")
        self.assertEqual([p for p in problems if "loop" in p[2] or "gate" in p[2]], [])


class VendoredSkills(Base):
    """doctor's project scope compares the Lock file with the skill folders (ADR 0008)."""

    def skill(self, name, body="vendored text\n", own=False):
        text = "---\nname: %s\n---\n" % name + ("See [the capability map](../harnesses.md).\n" if own else "") + body
        put(self.proj / "skills" / name / "SKILL.md", text)
        return self.proj / "skills" / name

    def lock(self, **entries):
        skills = {n: {"owner": o, "upstream_path": "skills/x/" + n, "commit": "abc", "hash": h}
                  for n, (o, h) in entries.items()}
        put(self.proj / doctor.LOCKFILE.LOCK_NAME, json.dumps({"upstream": "u", "skills": skills, "adapted": {}}))

    def recorded(self, name, owner="upstream", **kw):
        folder = self.skill(name, **kw)
        return owner, doctor.LOCKFILE.hash_folder(folder)

    def vendored_faults(self):
        return [m for f, m in self.faults() if f == doctor.LOCKFILE.LOCK_NAME or f.startswith("skills/")]

    def test_consistent_fixture_is_clean_and_exits_0(self):
        self.single()
        self.lock(tdd=self.recorded("tdd"), triage=self.recorded("triage", owner="anvil"))
        self.skill("doctor", own=True)
        self.assertEqual(self.check(), ([], []))
        self.assertEqual(Cli.run_cli(self, "--scope", "project")[0], 0)

    def test_a_project_without_a_lock_file_is_not_checked(self):
        self.single()
        self.skill("tdd")
        self.assertEqual(self.check(), ([], []))

    def test_changed_upstream_owned_skill_names_the_skill_and_the_mark_owned_step(self):
        self.single()
        self.lock(tdd=self.recorded("tdd"))
        self.skill("tdd", body="edited\n")
        found = self.vendored_faults()
        self.assertEqual(len(found), 1, found)
        self.assertIn("tdd", found[0])
        self.assertIn("mark it Anvil-owned", found[0])
        code, out = Cli.run_cli(self, "--scope", "project")
        self.assertEqual(code, 1)
        self.assertEqual(sum("tdd" in l for l in out.splitlines() if ": " in l), 1)

    def test_changed_anvil_owned_skill_is_no_problem(self):
        self.single()
        self.lock(triage=self.recorded("triage", owner="anvil"))
        self.skill("triage", body="edited\n")
        self.assertEqual(self.check(), ([], []))

    def test_lock_entry_with_no_folder_is_one_problem_naming_the_skill(self):
        self.single()
        self.lock(tdd=("upstream", "0" * 64))
        found = self.vendored_faults()
        self.assertEqual(len(found), 1, found)
        self.assertIn("tdd", found[0])
        self.assertEqual(Cli.run_cli(self, "--scope", "project")[0], 1)

    def test_skill_folder_with_no_entry_is_one_problem_naming_the_skill(self):
        self.single()
        self.lock(tdd=self.recorded("tdd"))
        self.skill("handoff")
        found = self.vendored_faults()
        self.assertEqual(len(found), 1, found)
        self.assertIn("handoff", found[0])
        self.assertEqual(Cli.run_cli(self, "--scope", "project")[0], 1)

    def test_anvils_own_skill_without_an_entry_is_not_a_mismatch(self):
        self.single()
        self.lock(tdd=self.recorded("tdd"))
        self.skill("boot", own=True)
        self.assertEqual(self.check(), ([], []))

    def test_unreadable_or_malformed_lock_is_one_problem_and_no_traceback(self):
        malformed = [
            "{not json",
            "[]",
            json.dumps({"skills": []}),
            json.dumps({"skills": {"tdd": "x"}}),
        ]
        for text in malformed:
            with self.subTest(text=text):
                self.single()
                self.skill("tdd")
                put(self.proj / doctor.LOCKFILE.LOCK_NAME, text)
                found = self.vendored_faults()
                self.assertEqual(len(found), 1, found)
                self.assertIn(doctor.LOCKFILE.LOCK_NAME, " ".join(f for f, _ in self.faults()))
                self.assertNotIn("maintainer", found[0])
                self.assertEqual(Cli.run_cli(self, "--scope", "project")[0], 1)

    def test_mismatch_lines_give_a_step_that_does_not_exempt_an_anvil_skill(self):
        self.single()
        self.lock(tdd=("upstream", "0" * 64))
        self.skill("handoff")
        found = self.vendored_faults()
        self.assertEqual(len(found), 2, found)
        for line in found:
            self.assertNotIn("record it", line)
        self.assertIn("restore", [l for l in found if "tdd" in l][0])
        self.assertIn("capability map", [l for l in found if "handoff" in l][0])

    def test_skill_md_credits_no_owner_for_lock_findings(self):
        text = (ROOT / "skills/doctor/SKILL.md").read_text()
        self.assertIn("lock-file findings", text)

    def test_no_note_about_a_missing_pocock_skill(self):
        self.single()
        self.lock(tdd=self.recorded("tdd"))
        code, out = Cli.run_cli(self, "--scope", "project")
        self.assertNotIn("Pocock", out)
        text = (ROOT / "skills/doctor/SKILL.md").read_text()
        self.assertNotIn("Pocock", text)
        self.assertNotIn("MODEL step", text)


SKILLS = ROOT / "skills"


def head(skill):
    return (SKILLS / skill / "SKILL.md").read_text().split("\n---\n")[0]


class Contract(unittest.TestCase):
    """The skills are prompts: pin what breaks silently when one file is edited without the other."""

    def test_doctor_is_model_invocable(self):
        self.assertTrue((SKILLS / "doctor" / "SKILL.md").is_file())
        self.assertIn("name: doctor", head("doctor"))
        self.assertNotIn("disable-model-invocation", head("doctor"))

    def test_doctor_names_its_helper_and_both_scopes(self):
        text = (SKILLS / "doctor" / "SKILL.md").read_text()
        self.assertIn("scripts/doctor.py", text)
        self.assertIn("python3 -B", text)
        for scope in ("--scope project", "--scope machine"):
            self.assertIn(scope, text)
        self.assertIn("changes no file", text)

    def test_boot_delegates_its_project_checks(self):
        text = (SKILLS / "boot" / "SKILL.md").read_text()
        self.assertIn("anvil:doctor", text)
        self.assertIn("--scope project", text)
        self.assertNotIn("disable-model-invocation", head("boot"))

    def test_boot_holds_no_validation_of_its_own(self):
        text = (SKILLS / "boot" / "SKILL.md").read_text()
        for rule in ("differs from `layout.md`", "contradicts what is required", "no file under the anvil skills directory",
                     "has no shipped preset", "needs both", "needs `GLOSSARY-MAP.md`"):
            self.assertNotIn(rule, text)
        self.assertNotIn("format.md", text)


if __name__ == "__main__":
    unittest.main()
