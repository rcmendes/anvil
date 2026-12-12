import copy
import importlib.util
import json
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "walkthrough.py"
spec = importlib.util.spec_from_file_location("walkthrough", SCRIPT)
w = importlib.util.module_from_spec(spec)


class WalkthroughTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec.loader.exec_module(w)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "--allow-empty", "-qm", "base")
        self.base = self.git("rev-parse", "HEAD")
        (self.repo / "flow.txt").write_text("first\nsecond\n")
        self.git("add", "flow.txt")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "change")
        self.head = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True).strip()

    def evidence(self):
        return w.collect_git(str(self.repo), "local:orders", self.base, "HEAD")

    def model(self):
        return {
            "title": "Order change", "scope": ["local-ticket.md"],
            "repositories": [self.evidence()],
            "evidence": [{"id": "source", "repository": "local:orders", "revision": self.head,
                          "kind": "source", "path": "flow.txt", "start": 1, "end": 2,
                          "excerpt": "first\nsecond"}],
            "goal": {"text": "Explain the change", "status": "Inferred", "evidence": ["source"], "reason": "Based on committed behavior"},
            "flows": [{"id": "main", "title": "Main flow", "steps": [
                {"id": "entry", "text": "Read the flow", "status": "Observed", "evidence": ["source"]}
            ], "connections": []}],
            "gaps": [], "omissions": [],
        }

    def test_git_is_pinned_and_ignores_dirty_work(self):
        (self.repo / "flow.txt").write_text("uncommitted secret\n")
        evidence = self.evidence()
        self.assertEqual(evidence["head"], self.head)
        self.assertEqual(evidence["base"], self.base)
        self.assertIn("+first", evidence["diff"])
        self.assertNotIn("secret", evidence["diff"])
        self.assertTrue(evidence["dirty"])
        self.assertFalse(evidence["omissions"])

    def test_empty_comparison_and_binary_omissions(self):
        with self.assertRaises(ValueError):
            w.collect_git(str(self.repo), "local:orders", self.head, self.head)
        (self.repo / "asset.bin").write_bytes(b"\x00\x01\x02")
        self.git("add", "asset.bin")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "binary")
        evidence = self.evidence()
        self.assertTrue(evidence["omissions"])
        self.assertIn("Binary files", evidence["omissions"][0])

    def test_invalid_refs_fail(self):
        with self.assertRaises(ValueError):
            w.collect_git(str(self.repo), "local:orders", "missing", "HEAD")
        with self.assertRaises(ValueError):
            w.collect_git(str(self.repo), "local:orders", "--help", "HEAD")

    def test_evidence_validation_and_source_verification(self):
        model = self.model()
        self.assertEqual(w.validate(model), [])
        self.assertEqual(w.verify_sources(model, {"local:orders": str(self.repo)}), [])
        model["evidence"][0]["end"] = 999
        self.assertTrue(w.verify_sources(model, {"local:orders": str(self.repo)}))
        model["evidence"][0]["end"] = 2
        model["evidence"][0]["excerpt"] = "made up"
        self.assertTrue(w.verify_sources(model, {"local:orders": str(self.repo)}))

    def test_claims_and_connections_require_valid_support(self):
        for change in ("unknown_ref", "inference_reason", "observed_empty", "unknown_reason", "wrong_revision", "duplicate", "missing_repo"):
            with self.subTest(change=change):
                model = self.model()
                step = model["flows"][0]["steps"][0]
                if change == "unknown_ref":
                    step["evidence"] = ["missing"]
                elif change == "inference_reason":
                    step["status"] = "Inferred"
                elif change == "observed_empty":
                    step["evidence"] = []
                elif change == "unknown_reason":
                    step.update(status="Unknown", evidence=[])
                elif change == "wrong_revision":
                    model["evidence"][0]["revision"] = "a" * 40
                elif change == "duplicate":
                    model["flows"][0]["steps"].append(copy.deepcopy(step))
                else:
                    model["evidence"][0]["repository"] = "missing"
                self.assertTrue(w.validate(model))
        model = self.model()
        model["flows"][0]["connections"] = [{"from": "entry", "to": "absent", "text": "calls", "status": "Observed", "evidence": ["source"]}]
        self.assertTrue(w.validate(model))

    def test_optional_claim_titles_are_nonempty_strings(self):
        model = self.model()
        model["flows"][0]["steps"][0]["title"] = "Short label"
        model["flows"][0]["connections"] = [{"from": "entry", "to": "entry", "title": "uses", "text": "calls", "status": "Observed", "evidence": ["source"]}]
        self.assertEqual(w.validate(model), [])
        for owner in (model["goal"], model["flows"][0]["steps"][0], model["flows"][0]["connections"][0]):
            owner["title"] = "  "
            self.assertTrue(w.validate(model))
            owner["title"] = "Short label"

    def test_independent_flows_and_partial_evidence(self):
        model = self.model()
        model["flows"].append({"id": "job", "title": "Independent job", "steps": [
            {"id": "job-entry", "text": "Unavailable handler", "status": "Unknown", "evidence": [], "reason": "Repository unavailable"}
        ], "connections": []})
        model["gaps"] = ["Job source unavailable"]
        self.assertEqual(w.validate(model), [])
        md = w.markdown(model)
        self.assertIn("PARTIAL", md)
        self.assertIn("Independent job", md)
        self.assertIn(self.head, md)
        self.assertIn("not a deployment", md)

    def test_repo_identity_and_no_pr_requirement(self):
        model = self.model()
        other = copy.deepcopy(model["repositories"][0])
        other["id"] = "github.com/another/orders"
        model["repositories"].append(other)
        self.assertEqual(w.validate(model), [])
        self.assertNotIn("prs", model)

    def test_render_is_offline_and_escapes_untrusted_content(self):
        model = self.model()
        model["title"] = "</script><img src=x onerror=alert(1)>"
        page = w.html_page(model)
        self.assertNotIn("<img src=x", page)
        self.assertNotIn("https://cdn", page)
        self.assertIn('id="nodes"', page)
        self.assertIn('id="links"', page)
        self.assertIn('id="inspector"', page)
        self.assertIn('id="pan-controls"', page)
        self.assertIn('id="reading"', page)
        self.assertIn('class="skip-link"', page)
        self.assertIn('type="application/json"', page)
        self.assertIn("type=\"search\"", page)
        self.assertNotIn("+first", page)
        self.assertNotIn("diff --git", w.markdown(model))

    def test_html_escapes_symbols_once(self):
        model = self.model()
        model["goal"]["text"] = "start <= now < end & open"
        page = w.html_page(model)
        payload = json.loads(page.split('type="application/json">', 1)[1].split('</script>', 1)[0])
        self.assertEqual(payload["goal"]["text"], model["goal"]["text"])
        self.assertNotIn("&amp;lt;", page)

    def test_html_presentation_payload_excludes_raw_evidence(self):
        model = self.model()
        model["repositories"][0]["pr"] = {"body": "PRIVATE_PR_BODY"}
        model["evidence"][0]["excerpt"] = "PRIVATE_SOURCE_EXCERPT"
        model["flows"][0]["steps"][0]["extra"] = "PRIVATE_UNRECOGNIZED_FIELD"
        page = w.html_page(model)
        for secret in ("PRIVATE_PR_BODY", "PRIVATE_SOURCE_EXCERPT", "PRIVATE_UNRECOGNIZED_FIELD", "diff --git"):
            self.assertNotIn(secret, page)
        payload = json.loads(page.split('type="application/json">', 1)[1].split('</script>', 1)[0])
        self.assertNotIn("diff", payload["repositories"][0])
        self.assertNotIn("excerpt", payload["evidence"][0])
        self.assertIn("revision", payload["evidence"][0])

    def test_html_supports_dragging_and_resizing_without_blocking_controls(self):
        page = w.html_page(self.model())
        self.assertIn(".nodes{pointer-events:none}", page)
        self.assertIn(".node{pointer-events:auto", page)
        self.assertIn("function attachNodeDrag", page)
        self.assertIn("function attachLaneDrag", page)
        self.assertIn("function attachNodeResize", page)
        self.assertIn("function attachLaneResize", page)
        self.assertIn("function edgeDirection", page)
        self.assertIn("function resizeNodeEdges", page)
        self.assertIn("resizeNodeEdges(step,pos,nodeDrag,nodeDrag.resize,dx,dy)", page)
        self.assertIn("laneResizeDirection(lane,e)", page)
        self.assertIn(".resize-handle.visible", page)
        self.assertIn("touch-action:none;opacity:0", page)
        self.assertIn("function fitLane", page)
        self.assertIn("function selectLane", page)
        self.assertIn("function appendLayoutControls", page)
        self.assertIn("nudge-grid", page)
        self.assertIn("size-controls", page)
        self.assertIn("manualPositions", page)
        self.assertIn("manualLanePositions", page)
        self.assertIn("manualNodeSizes", page)
        self.assertIn("manualLaneSizes", page)
        self.assertIn('id="reset-layout"', page)
        self.assertIn("updateConnections", page)

    @unittest.skipUnless(shutil.which("node"), "Node is required for lane geometry checks")
    def test_lane_left_resize_keeps_cards_and_right_edge_fixed(self):
        page = w.html_page(self.model())
        function = page.split("function resizeLaneLeft", 1)[1].split("function laneResizeDirection", 1)[0]
        script = """
const assert=require("node:assert/strict");
const manualLanePositions=new Map(),manualPositions=new Map();
function resizeLane(record,width,height){record.width=width;}
function resizeLaneLeft""" + function + """
const record={key:"lane",lanePos:{anchorX:100,anchorY:20,h:300},
 members:[{step:{key:"card"},pos:{x:140,y:90}}]};
resizeLaneLeft(record,{left:100,width:400},-50);
assert.equal(record.lanePos.anchorX,50);
assert.equal(record.width,450);
assert.equal(record.members[0].pos.x,140);
assert.deepEqual(manualPositions.get("card"),{x:140,y:90});
resizeLaneLeft(record,{left:100,width:400},100);
assert.equal(record.lanePos.anchorX,122);
assert.equal(record.width,378);
"""
        subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True)

    @unittest.skipUnless(shutil.which("node"), "Node is required for repository label checks")
    def test_repository_labels_disambiguate_owners_and_comparisons(self):
        page = w.html_page(self.model())
        function = page.split("function repositoryLabel", 1)[1].split('$("repository-summary").open', 1)[0]
        script = 'const assert=require("node:assert/strict");function repositoryLabel' + function + """
assert.equal(repositoryLabel({id:"github.com/team-a/api",pr:{url:"https://github.com/team-a/api/pull/215"}}),"team-a/api #215");
assert.equal(repositoryLabel({id:"github.com/team-b/api",pr:{url:"https://github.com/team-b/api/pull/332"}}),"team-b/api #332");
assert.equal(repositoryLabel({id:"local:api"}),"local:api");
"""
        subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True)

    def test_html_script_termination_and_placeholder_text_are_inert(self):
        model = self.model()
        model["title"] = '__DATA__ </script><script>alert(1)</script>'
        model["goal"]["text"] = '<svg onload="alert(1)"> & \\u2028'
        page = w.html_page(model)
        self.assertNotIn('<script>alert(1)</script>', page)
        payload = json.loads(page.split('type="application/json">', 1)[1].split('</script>', 1)[0])
        self.assertEqual(payload["title"], model["title"])
        self.assertEqual(payload["goal"]["text"], model["goal"]["text"])

    def test_export_does_not_overwrite_or_include_raw_evidence(self):
        model = self.model()
        dest = self.root / "export"
        paths = w.export(model, dest, include_html=True)
        self.assertEqual({p.name for p in paths}, {"walkthrough.md", "walkthrough.html"})
        with self.assertRaises(FileExistsError):
            w.export(model, dest, include_html=True)
        self.assertFalse((dest / "model.json").exists())
        self.assertFalse((dest / "evidence").exists())

    def test_export_preflights_all_paths(self):
        dest = self.root / "export"
        dest.mkdir()
        (dest / "walkthrough.html").write_text("existing")
        with self.assertRaises(FileExistsError):
            w.export(self.model(), dest, include_html=True)
        self.assertFalse((dest / "walkthrough.md").exists())

    def test_github_metadata_movement_is_rejected(self):
        before = {"baseRefOid": self.base, "headRefOid": self.head, "state": "OPEN", "mergeCommit": None}
        after = dict(before, headRefOid="a" * 40)
        with self.assertRaises(ValueError):
            w.check_pr_snapshot(before, after)
        w.check_pr_snapshot(before, copy.deepcopy(before))

    def test_github_collection_preserves_body_and_checks_movement(self):
        meta = {"baseRefOid": self.base, "headRefOid": self.head, "state": "OPEN",
                "mergeCommit": None, "body": "x" * 6000, "url": "https://github.com/example/orders/pull/1"}
        with patch.object(w, "run", side_effect=[json.dumps(meta), "full diff", json.dumps(meta)]):
            result = w.collect_github(meta["url"])
        self.assertEqual(result["pr"]["body"], meta["body"])
        self.assertEqual(result["id"], "github.com/example/orders")
        self.assertEqual(result["diff"], "full diff")
        with patch.object(w, "run", side_effect=[json.dumps(meta), "full diff", json.dumps(dict(meta, headRefOid="a" * 40))]):
            with self.assertRaises(ValueError):
                w.collect_github(meta["url"])
        for url in ("https://other.example/orders/pull/1", "--help"):
            with self.assertRaises(ValueError):
                w.collect_github(url)

    def test_multi_repo_source_checks_and_selected_diff_membership(self):
        model = self.model()
        second = self.root / "worker"
        subprocess.run(["git", "clone", "-q", str(self.repo), str(second)], check=True)
        model["repositories"].append(w.collect_git(str(second), "local:worker", self.base, self.head))
        model["evidence"].append(dict(model["evidence"][0], id="worker-source", repository="local:worker"))
        model["flows"][0]["steps"].append({"id": "worker", "text": "Worker reads data", "status": "Inferred", "evidence": ["worker-source"], "reason": "Separate process relationship needs confirmation"})
        self.assertEqual(w.verify_sources(model, {"local:orders": str(self.repo), "local:worker": str(second)}), [])
        model["evidence"].append({"id": "patch", "kind": "diff", "repository": "local:worker", "revision": self.head, "excerpt": "+first", "reference": "flow.txt @@ -0,0 +1,2 @@"})
        self.assertEqual(w.validate(model), [])
        model["evidence"][-1]["excerpt"] = "invented diff"
        self.assertTrue(w.validate(model))

    def test_export_rejects_dangling_symlinks(self):
        dest = self.root / "export"
        dest.mkdir()
        (dest / "walkthrough.md").symlink_to(self.root / "missing")
        with self.assertRaises(FileExistsError):
            w.export(self.model(), dest)
        self.assertFalse((self.root / "missing").exists())

    def test_markdown_treats_authored_markup_as_text(self):
        model = self.model()
        model["goal"]["text"] = "<script>bad</script> ![fetch](https://example.invalid/image)"
        rendered = w.markdown(model)
        self.assertNotIn("<script>", rendered)
        self.assertNotIn("![fetch]", rendered)
        self.assertIn("&lt;script&gt;", rendered)

    def test_omissions_are_visible_and_unknowns_make_output_partial(self):
        model = self.model()
        model["repositories"][0]["omissions"] = ["Binary content unavailable"]
        self.assertIn("PARTIAL", w.markdown(model))
        self.assertIn("Binary content unavailable", w.markdown(model))
        model["repositories"][0]["omissions"] = []
        model["goal"].update(status="Unknown", evidence=[], reason="Intent unavailable")
        self.assertIn("PARTIAL", w.markdown(model))

    def test_draft_transition_invalidates_collection(self):
        before = {"baseRefOid": self.base, "headRefOid": self.head, "state": "OPEN", "isDraft": True}
        with self.assertRaises(ValueError):
            w.check_pr_snapshot(before, dict(before, isDraft=False))

    def test_diff_evidence_requires_an_anchor(self):
        model = self.model()
        model["evidence"].append({"id": "patch", "kind": "diff", "repository": "local:orders", "revision": self.head, "excerpt": "+first"})
        self.assertTrue(w.validate(model))
        model["evidence"][-1]["reference"] = "flow.txt @@ -0,0 +1,2 @@"
        self.assertEqual(w.validate(model), [])

    def test_mixed_source_checks_report_unchecked_evidence(self):
        model = self.model()
        model["repositories"].append(dict(model["repositories"][0], id="github.com/example/worker"))
        model["evidence"].append(dict(model["evidence"][0], id="remote", repository="github.com/example/worker"))
        self.assertEqual(w.verify_sources(model, {"local:orders": str(self.repo)}), [])
        model_file = self.root / "mixed.json"
        model_file.write_text(json.dumps(model))
        result = subprocess.run(["python3", "-B", str(SCRIPT), "validate", str(model_file), "--repo", "local:orders=" + str(self.repo)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["unchecked_sources"], ["remote"])
        self.assertEqual(report["checked_sources"], ["source"])

    def test_malformed_model_returns_errors(self):
        for value in (None, [], {}, {"repositories": "wrong"}):
            with self.subTest(value=value):
                self.assertTrue(w.validate(value))

    def test_nested_malformed_fields_return_errors(self):
        mutations = [
            lambda m: m["evidence"][0].update(repository=[]),
            lambda m: m["evidence"][0].update(revision=[]),
            lambda m: m["goal"].update(status=[]),
            lambda m: m["repositories"][0].update(pr=[]),
            lambda m: m["flows"][0]["connections"].append({"from": [], "to": "entry"}),
        ]
        for mutate in mutations:
            model = self.model()
            mutate(model)
            with self.subTest(model=model):
                self.assertTrue(w.validate(model))

    @unittest.skipUnless(shutil.which("node"), "Node is optional; required only for this script syntax check")
    def test_offline_html_script_syntax(self):
        page = w.html_page(self.model())
        script = page.split("<script>", 1)[1].split("</script>", 1)[0]
        result = subprocess.run(["node", "--check"], input=script, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_cli_export_and_source_check(self):
        model_file = self.root / "model.json"
        model_file.write_text(json.dumps(self.model()))
        args = ["python3", "-B", str(SCRIPT)]
        check = subprocess.run(args + ["validate", str(model_file), "--repo", "local:orders=" + str(self.repo)], capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertTrue(json.loads(check.stdout)["source_check"])
        dest = self.root / "deliverables"
        rendered = subprocess.run(args + ["render", str(model_file), "--export", str(dest), "--html"], capture_output=True, text=True)
        self.assertEqual(rendered.returncode, 0, rendered.stderr)
        self.assertEqual(len(json.loads(rendered.stdout)["written"]), 2)
        self.assertIn("Order change", (dest / "walkthrough.md").read_text())
        no_destination = subprocess.run(args + ["render", str(model_file), "--html"], capture_output=True, text=True)
        self.assertNotEqual(no_destination.returncode, 0)

    def test_cli_default_is_stdout(self):
        model_file = self.root / "model.json"
        model_file.write_text(json.dumps(self.model()))
        result = subprocess.run(["python3", "-B", str(SCRIPT), "render", str(model_file)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Order change", result.stdout)
        self.assertEqual(set(self.root.iterdir()), {self.repo, model_file})


if __name__ == "__main__":
    unittest.main()
