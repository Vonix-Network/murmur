import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("fleet_audit", ROOT / "fleet_audit.py")
audit = importlib.util.module_from_spec(spec)
sys.modules["fleet_audit"] = audit
assert spec.loader is not None
spec.loader.exec_module(audit)


class FakePanel:
    name = "panel1"


class FakeServer:
    def __init__(self, panel_name, sid, name):
        self.panel = FakePanel()
        self.panel.name = panel_name
        self.panel_name = panel_name
        self.server_id = sid
        self.name = name

    @property
    def selector(self):
        return f"{self.panel_name}:{self.server_id}"


class AuditTests(unittest.TestCase):
    def group_artifacts(self, default_nodes=None):
        default_nodes = default_nodes or []
        groups = {}
        for group in audit.GROUPS:
            groups[group] = {
                "status": "present",
                "sources": [{"path": f"/{group}.yml", "sha256": "x", "group": {
                    "name": group, "parents": [], "vsu_permissions": default_nodes if group == "default" else []
                }}],
            }
        return {"status": "ok", "groups": groups}

    def test_default_policy_rejects_utility_and_admin_nodes(self):
        artifacts = self.group_artifacts([
            {"node": "vsu.command.utility", "value": True, "contexts": {}, "expiry": None},
            {"node": "vsu.admin.heal", "value": True, "contexts": {}, "expiry": None},
        ])
        findings = audit.evaluate_policy(artifacts, audit.DEFAULT_POLICY)
        codes = {x["code"] for x in findings}
        self.assertIn("DEFAULT_PRIVILEGED_GRANTED", codes)
        self.assertIn("DEFAULT_PRIVILEGED_PREFIX_GRANTED", codes)

    def test_default_policy_requires_ordinary_nodes(self):
        artifacts = self.group_artifacts([])
        findings = audit.evaluate_policy(artifacts, audit.DEFAULT_POLICY)
        self.assertEqual(10, sum(x["code"] == "DEFAULT_ORDINARY_NOT_EFFECTIVE" for x in findings))

    def test_context_and_expiry_are_not_effective_default_grants(self):
        artifacts = self.group_artifacts([
            {"node": "vsu.command.home", "value": True, "contexts": {"world": "nether"}, "expiry": None},
            {"node": "vsu.command.sethome", "value": True, "contexts": {}, "expiry": 1},
        ])
        findings = audit.evaluate_policy(artifacts, audit.DEFAULT_POLICY)
        nodes = {x.get("node") for x in findings if x["code"] == "DEFAULT_ORDINARY_NOT_EFFECTIVE"}
        self.assertIn("vsu.command.home", nodes)
        self.assertIn("vsu.command.sethome", nodes)

    def test_inherited_privileged_nodes_are_rejected(self):
        artifacts = self.group_artifacts([])
        artifacts["groups"]["default"]["sources"][0]["group"]["parents"] = ["admin"]
        artifacts["groups"]["admin"]["sources"][0]["group"]["vsu_permissions"] = [{
            "node": "vsu.admin.heal", "value": True, "contexts": {}, "expiry": None
        }]
        findings = audit.evaluate_policy(artifacts, audit.DEFAULT_POLICY)
        self.assertIn("DEFAULT_PRIVILEGED_PREFIX_GRANTED", {x["code"] for x in findings})

    def test_contextual_privileged_grants_are_rejected(self):
        artifacts = self.group_artifacts([{
            "node": "vsu.command.utility", "value": True, "contexts": {"world": "nether"}, "expiry": None
        }])
        findings = audit.evaluate_policy(artifacts, audit.DEFAULT_POLICY)
        self.assertIn("DEFAULT_PRIVILEGED_GRANTED", {x["code"] for x in findings})

    def test_broad_vsu_grants_are_rejected(self):
        artifacts = self.group_artifacts([{
            "node": "vsu.*", "value": True, "contexts": {}, "expiry": None
        }])
        findings = audit.evaluate_policy(artifacts, audit.DEFAULT_POLICY)
        self.assertIn("DEFAULT_BROAD_VSU_GRANTED", {x["code"] for x in findings})
        all_ordinary = [{"node": node, "value": True, "contexts": {}, "expiry": None} for node in audit.DEFAULT_POLICY["default_ordinary"]]
        all_ordinary.append({"node": "*", "value": True, "contexts": {}, "expiry": None})
        findings = audit.evaluate_policy(self.group_artifacts(all_ordinary), audit.DEFAULT_POLICY)
        self.assertIn("DEFAULT_BROAD_VSU_GRANTED", {x["code"] for x in findings})

    def test_contextual_grant_cannot_be_hidden_by_unscoped_deny(self):
        artifacts = self.group_artifacts([
            {"node": "vsu.command.utility", "value": False, "contexts": {}, "expiry": None},
            {"node": "vsu.command.utility", "value": True, "contexts": {"world": "nether"}, "expiry": None},
        ])
        findings = audit.evaluate_policy(artifacts, audit.DEFAULT_POLICY)
        self.assertIn("DEFAULT_PRIVILEGED_GRANTED", {x["code"] for x in findings})

    def test_direct_false_overrides_inherited_true(self):
        artifacts = self.group_artifacts([{
            "node": "vsu.command.home", "value": False, "contexts": {}, "expiry": None
        }])
        artifacts["groups"]["default"]["sources"][0]["group"]["parents"] = ["admin"]
        artifacts["groups"]["admin"]["sources"][0]["group"]["vsu_permissions"] = [{
            "node": "vsu.command.home", "value": True, "contexts": {}, "expiry": None
        }]
        findings = audit.evaluate_policy(artifacts, audit.DEFAULT_POLICY)
        self.assertIn("vsu.command.home", {x.get("node") for x in findings if x["code"] == "DEFAULT_ORDINARY_NOT_EFFECTIVE"})

    def test_console_boundary_states(self):
        query = {"required_all": ["[lp]", "default"], "required_any": ["meta", "permission"]}
        self.assertEqual("executed", audit.parse_console_delta("old\n", "old\n[LP] default permission info\n", query)["status"])
        self.assertEqual("no-output", audit.parse_console_delta("same\n", "same\n", query)["status"])
        self.assertEqual("conflict", audit.parse_console_delta("long\n", "x\n", query)["status"])
        self.assertEqual("conflict", audit.parse_console_delta("before\n", "rotated-before\n[LP] default\n", query)["status"])
        self.assertEqual("unmatched-output", audit.parse_console_delta("x\n", "x\nhello\n", query)["status"])
        self.assertEqual("unmatched-output", audit.parse_console_delta("x\n", "x\n[LP] Default game mode changed\n", query)["status"])
        self.assertEqual("unmatched-output", audit.parse_console_delta("x\n", "x\n[LP] owner permission list\n[LP] default game mode changed\n", query)["status"])

    def test_live_luckperms_response_signatures(self):
        samples = {
            "listgroups": "[LP] Showing group entries: (page 1 of 1 - 1 entries)",
            "default-info": "[LP] > Group Info: default",
            "default-permissions": "[LP] default does not have any permissions set.",
            "admin-info": "[LP] A group named admin could not be found.",
            "admin-permissions": "[LP] A group named admin could not be found.",
            "owner-info": "[LP] A group named owner could not be found.",
            "owner-permissions": "[LP] A group named owner could not be found.",
        }
        for query in audit.CONSOLE_QUERIES:
            self.assertEqual("executed", audit.parse_console_delta("x\n", "x\n" + samples[query["id"]] + "\n", query)["status"], query["id"])

    def test_redaction(self):
        text = audit.redact("Authorization: Bearer abc123 https://x.test/?token=secret")
        self.assertNotIn("abc123", text)
        self.assertNotIn("token=secret", text)
        self.assertIn("[REDACTED]", text)
        json_text = audit.redact('{"api_key":"sekrit","password":"pw","token":"tok"}')
        self.assertNotIn("sekrit", json_text)
        self.assertNotIn("pw", json_text)
        self.assertNotIn('"token":"tok"', json_text)
        key_text = audit.redact({"token=secret-value": "visible-value"})
        self.assertNotIn("secret-value", str(key_text))
        jdbc_text = audit.redact("jdbc:mysql://alice:db-secret@host/db")
        self.assertNotIn("db-secret", jdbc_text)
        self.assertNotIn("abc123", audit.redact(ValueError("Bearer abc123")))

    def test_unavailable_resources_cannot_pass(self):
        code, exit_code = audit.verdict([{
            "state": {"status": "unavailable"},
            "artifacts": {"status": "ok"},
            "console": {"status": "skipped"},
            "policy_findings": [],
        }], [])
        self.assertEqual("INCOMPLETE", code)
        self.assertEqual(audit.EXIT_INCOMPLETE, exit_code)

    def test_missing_directory_evidence_is_incomplete(self):
        ref = FakeServer("panel1", "sid", "name")
        with patch.object(audit, "list_dir", return_value=([], "directory unavailable")):
            result = audit.collect_artifacts(ref)
        self.assertEqual("incomplete", result["status"])
        self.assertTrue(result["errors"])

    def test_fresh_console_state_recheck_failure_is_incomplete(self):
        ref = FakeServer("panel1", "sid", "name")
        states = [{"status": "ok", "current_state": "running"}, {"status": "unavailable", "error": "state unavailable"}]
        with patch.object(audit, "resources", side_effect=states), patch.object(audit, "read_file", return_value=("old\n", None)), patch.object(audit.pterolib, "send_console", return_value=(True, None)), patch.object(audit.time, "sleep"), patch.object(audit.time, "monotonic", side_effect=[0.0, 0.0]):
            result = audit.collect_console(ref, 1.0, 0.1)
        self.assertEqual("incomplete", result["status"])

    def test_selector_requires_panel_when_ambiguous(self):
        servers = [FakeServer("panel1", "same1234", "A"), FakeServer("panel2", "same1234", "B")]
        with self.assertRaises(LookupError):
            audit.resolve_selector("same1234", servers)
        self.assertEqual("panel2:same1234", audit.resolve_selector("panel2:same1234", servers).selector)

    def test_paginated_get(self):
        calls = []
        responses = {
            1: {"data": [{"attributes": {"identifier": "a"}}], "meta": {"pagination": {"total_pages": 2}}},
            2: {"data": [{"attributes": {"identifier": "b"}}], "meta": {"pagination": {"total_pages": 2}}},
        }
        def fake_get(panel, path, params=None):
            calls.append(params["page"])
            return responses[params["page"]]
        with patch.object(audit.pterolib, "api_get", side_effect=fake_get):
            rows, error = audit.paginated_get(FakePanel(), "servers")
        self.assertIsNone(error)
        self.assertEqual([1, 2], calls)
        self.assertEqual(2, len(rows))
        with patch.object(audit.pterolib, "api_get", return_value={"data": [{"attributes": {"name": "x"}}]}):
            rows, error = audit.paginated_get(FakePanel(), "files/list", allow_unpaginated=True)
        self.assertIsNone(error)
        self.assertEqual(1, len(rows))
        with patch.object(audit.pterolib, "api_get", return_value={"data": [], "meta": {"pagination": {"total_pages": 0}}}):
            _, error = audit.paginated_get(FakePanel(), "servers")
        self.assertIn("contradictory", error)

    def test_discovery_uses_panel_root_endpoint(self):
        paths = []
        def fake_page(panel, path, *args, **kwargs):
            paths.append(path)
            return [], None
        with patch.object(audit.pterolib, "discover_panels", return_value=[FakePanel()]), patch.object(audit, "paginated_get", side_effect=fake_page):
            servers, errors = audit.discover_servers()
        self.assertEqual([], servers)
        self.assertEqual([], errors)
        self.assertEqual([""], paths)

    def test_nonfinite_timing_is_rejected_before_discovery(self):
        with patch.object(audit, "discover_servers", side_effect=AssertionError("HTTP must not run")):
            with self.assertRaises(SystemExit):
                audit.main(["--target", "01a15f29", "--console-timeout", "inf"])

    def test_apply_rejected_before_discovery(self):
        with patch.object(audit, "discover_servers", side_effect=AssertionError("HTTP must not run")):
            self.assertEqual(audit.EXIT_SAFETY, audit.main(["--target", "01a15f29", "--apply"]))


if __name__ == "__main__":
    unittest.main()
