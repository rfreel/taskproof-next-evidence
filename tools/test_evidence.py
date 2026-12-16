import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import evidence as e

D = "a" * 64
E = "b" * 64


def commitment():
    return dict(
        schema_version=1,
        record_kind="worker_observation_commitment",
        status="local_checks_only",
        candidate_manifest_sha256=D,
        private_dossier_sha256=E,
        distinct_local_replay_failures_tested=100,
        local_replay_passed=100,
        independent_acceptance=False,
        actual_browser="unverified",
        physical_phone="unverified",
        trusted_workflow_origin="unverified",
        separately_administered_custody="unverified",
        accepted=False,
        releasable=False,
        notes="Synthetic control",
    )


def observation():
    return dict(
        schema_version=1,
        record_kind="worker_observation",
        status="unverified",
        candidate_manifest_sha256=None,
        artifact_sha256=None,
        frozen_contract_sha256=None,
        frozen_oracle_sha256=None,
        prior_record_sha256=None,
        scope=dict(declared_workflow=None, verified_origin=None, origin_evidence_digest=None),
        observations=dict(
            distinct_negative_scenarios=None,
            positive_controls=None,
            failed=None,
            test_log_sha256=None,
            native_browser="unverified",
            physical_phone="unverified",
            protected_effect_reconciliation="unverified",
            independent_custody="unverified",
        ),
        review=dict(reviewer_role=None, independent=False, decision=None, unverified_properties=[]),
        authority=dict(accepted=False, releasable=False),
    )


def item(id, d=D):
    return {"id": id, "sha256": d}


class Evidence(unittest.TestCase):
    def assertDenied(self, r):
        assert r["accepted"] is False
        assert r["releasable"] is False
        assert r["independently_verified"] is False

    def test_commit_control(self):
        r = e.check_record(commitment())
        assert (r["kind"]) == ("VALID_METADATA_ONLY")
        self.assertDenied(r)

    def test_blank_template_control(self):
        r = e.check_record(observation())
        assert (r["kind"]) == ("VALID_METADATA_ONLY")
        self.assertDenied(r)
        assert ("independent_final_review") in (r["unverified"])

    def test_bad_commitments(self):
        for key, value in [
            ("schema_version", True),
            ("schema_version", 2),
            ("record_kind", "unknown"),
            ("status", "accepted"),
            ("candidate_manifest_sha256", "f" * 63),
            ("private_dossier_sha256", "A" * 64),
            ("local_replay_passed", 101),
            ("local_replay_passed", True),
            ("distinct_local_replay_failures_tested", -1),
            ("accepted", True),
            ("releasable", True),
            ("independent_acceptance", True),
            ("trusted_workflow_origin", "verified"),
            ("separately_administered_custody", "verified"),
            ("physical_phone", "passed"),
            ("notes", {}),
            ("unexpected", "field"),
        ]:
            with self.subTest(key=key, value=value):
                d = commitment()
                d[key] = value
                r = e.check_record(d)
                assert (r["kind"]) == ("INVALID_RECORD")
                self.assertDenied(r)

    def test_bad_observations(self):
        for group, key, value in [
            ("scope", "verified_origin", "caller"),
            ("scope", "declared_workflow", ["x"]),
            ("scope", "origin_evidence_digest", "bad"),
            ("observations", "independent_custody", "passed"),
            ("observations", "positive_controls", False),
            ("observations", "native_browser", "verified"),
            ("review", "independent", True),
            ("review", "decision", "accept"),
            ("review", "unverified_properties", ["x", "x"]),
            ("authority", "accepted", True),
            ("authority", "releasable", True),
            ("authority", "extra", True),
        ]:
            with self.subTest(group=group, key=key):
                d = observation()
                d[group][key] = value
                r = e.check_record(d)
                assert (r["kind"]) == ("INVALID_RECORD")
                self.assertDenied(r)

    def test_missing_fields(self):
        o = commitment()
        del o["notes"]
        assert (e.check_record(o)["kind"]) == ("INVALID_RECORD")

    def test_counts_and_digests_mandatory_for_local_checks(self):
        o = observation()
        o["status"] = "local_checks_only"
        assert (e.check_record(o)["kind"]) == ("INVALID_RECORD")
        for f in (
            "candidate_manifest_sha256",
            "artifact_sha256",
            "frozen_contract_sha256",
            "frozen_oracle_sha256",
        ):
            o[f] = D
        o["observations"].update(
            distinct_negative_scenarios=100, positive_controls=2, failed=0, test_log_sha256=D
        )
        assert (e.check_record(o)["kind"]) == ("VALID_METADATA_ONLY")
        o["observations"]["failed"] = 103
        assert (e.check_record(o)["kind"]) == ("INVALID_RECORD")

    def test_strict_json(self):
        for s in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}', b"\xff", b"{"):
            with self.subTest(s=s):
                assert (e.safe(lambda s=s: e.parse(s))["kind"]) == ("BLOCKED")
        assert (e.safe(lambda: e.parse(b" " * (e.MAX_JSON + 1)))["kind"]) == ("BLOCKED")

    def test_inventory_control(self):
        r = e.reconcile_commitments(
            {"expected": [item("a"), item("b")], "observed": [item("b"), item("a")]}
        )
        assert (r["kind"]) == ("COMMITMENTS_MATCH_ONLY")
        self.assertDenied(r)

    def test_empty_inventory_is_not_completeness(self):
        r = e.reconcile_commitments({"expected": [], "observed": []})
        assert (r["kind"]) == ("COMMITMENT_FINDINGS")
        self.assertDenied(r)

    def test_inventory_findings(self):
        cases = [
            ([item("a"), item("a")], [item("a")], "duplicate_expected"),
            ([item("a")], [item("a"), item("a")], "duplicate_observed"),
            ([item("a")], [], "missing_commitment"),
            ([], [item("a")], "unexpected_commitment"),
            ([item("a")], [item("a", E)], "digest_mismatch"),
        ]
        for a, b, f in cases:
            with self.subTest(finding=f):
                r = e.reconcile_commitments(dict(expected=a, observed=b))
                assert (r["kind"]) == ("COMMITMENT_FINDINGS")
                self.assertDenied(r)
                assert (f) in ([x["finding"] for x in r["issues"]])

    def test_inventory_malformed(self):
        for data in (
            {"expected": []},
            {"expected": [item("../a")], "observed": []},
            {"expected": [item("a", "x")], "observed": []},
            {"expected": True, "observed": []},
        ):
            r = e.safe(lambda data=data: e.reconcile_commitments(data))
            assert (r["kind"]) in (("INVALID_RECORD", "BLOCKED"))
            self.assertDenied(r)

    def test_digest_control_and_mismatch(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            raw = b"synthetic\x00bytes\n"
            (root / "x").write_bytes(raw)
            r = e.check_digest(root, "x", hashlib.sha256(raw).hexdigest())
            assert (r["kind"]) == ("DIGEST_MATCH")
            self.assertDenied(r)
            assert (e.check_digest(root, "x", E)["kind"]) == ("DIGEST_MISMATCH")

    def test_file_boundaries(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t).resolve()
            (root / "x").mkdir()
            for name in ("../nope", "/etc/passwd", "x", "missing"):
                with self.subTest(path=name):
                    assert (e.safe(lambda name=name: e.check_digest(root, name, D))["kind"]) == (
                        "BLOCKED"
                    )
            with tempfile.TemporaryDirectory() as outside:
                (Path(outside) / "dummy").write_bytes(b"test")
                (root / "link").symlink_to(Path(outside) / "dummy")
                assert (e.safe(lambda: e.check_digest(root, "link", D))["kind"]) == ("BLOCKED")

    def test_unknown_repl_commands(self):
        for q in (
            {"op": "shell", "command": "echo no"},
            {"op": "check", "record": {}, "extra": True},
            {"op": "approve"},
            {"op": "release"},
        ):
            assert (e.dispatch(Path.cwd(), q)["kind"]) == ("INVALID_RECORD")

    def test_actual_repl_lines(self):
        cmd = [sys.executable, str(Path(e.__file__).resolve()), "repl"]
        data = (
            json.dumps({"op": "check", "record": commitment()}).encode()
            + b'\n{"op":"approve"}\n{"op":"help"}\n'
        )
        p = subprocess.run(cmd, input=data, capture_output=True, check=True)
        out = [json.loads(x) for x in p.stdout.splitlines()]
        assert ([x["kind"] for x in out]) == (["VALID_METADATA_ONLY", "INVALID_RECORD", "HELP"])
        for x in out:
            self.assertDenied(x)

    def test_repl_oversize_stops(self):
        p = subprocess.run(
            [sys.executable, str(Path(e.__file__).resolve()), "repl"],
            input=b" " * (e.MAX_JSON + 2) + b'\n{"op":"help"}\n',
            capture_output=True,
        )
        assert (p.returncode) == (2)
        assert (len(p.stdout.splitlines())) == (1)
        assert (json.loads(p.stdout)["kind"]) == ("BLOCKED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
