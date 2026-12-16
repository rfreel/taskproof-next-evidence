#!/usr/bin/env python3
"""Read-only public commitment metadata checker. Not a verification oracle."""

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

MAX_JSON = 1 << 20
MAX_FILE = 128 << 20
MAX_ENTRIES = 10000
HEX = re.compile(r"[0-9a-f]{64}\Z")
IDENT = re.compile(r"[A-Za-z0-9_-]{1,96}\Z")


def unique_object(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError("duplicate JSON key")
        obj[k] = v
    return obj


def reject_constant(_):
    raise ValueError("nonfinite JSON number")


def parse(raw):
    if len(raw) > MAX_JSON:
        raise ValueError("record exceeds byte limit")
    return json.loads(
        raw.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant
    )


def exact(o, *keys):
    return type(o) is dict and set(o) == set(keys)


def digest_ok(x, optional=False):
    return (optional and x is None) or (type(x) is str and HEX.fullmatch(x) is not None)


def count_ok(x, optional=False):
    return (optional and x is None) or (type(x) is int and 0 <= x <= MAX_ENTRIES)


def label_ok(x, optional=False):
    return (optional and x is None) or (
        type(x) is str and 0 < len(x) <= 128 and x == x.strip() and all(c.isprintable() for c in x)
    )


def labels_ok(x):
    return (
        type(x) is list and len(x) <= 128 and all(label_ok(t) for t in x) and len(set(x)) == len(x)
    )


def status_ok(x):
    return type(x) is str and x in ("unverified", "observed_local")


def result(kind, issues=(), unverified=(), **data):
    # A checker verdict never confers independent acceptance.
    return dict(
        kind=kind,
        issues=list(issues),
        unverified=list(unverified),
        independently_verified=False,
        accepted=False,
        releasable=False,
        **data,
    )


UNKNOWN = (
    "authentic_workflow_origin",
    "independent_custody",
    "independent_final_review",
    "native_browser",
    "physical_phone",
    "protected_effect_reconciliation",
)


def check_record(o):
    issues = []

    def require(cond, message):
        if not cond:
            issues.append(message)

    if type(o) is not dict:
        return result("INVALID_RECORD", ["record must be a JSON object"], UNKNOWN)
    k = o.get("record_kind")
    require(
        type(o.get("schema_version")) is int and o["schema_version"] == 1,
        "unsupported schema version",
    )
    if k == "worker_observation_commitment":
        require(
            exact(
                o,
                "schema_version",
                "record_kind",
                "status",
                "candidate_manifest_sha256",
                "private_dossier_sha256",
                "distinct_local_replay_failures_tested",
                "local_replay_passed",
                "independent_acceptance",
                "actual_browser",
                "physical_phone",
                "trusted_workflow_origin",
                "separately_administered_custody",
                "accepted",
                "releasable",
                "notes",
            ),
            "commitment fields differ from template",
        )
        require(o.get("status") == "local_checks_only", "invalid commitment status")
        for field in ("candidate_manifest_sha256", "private_dossier_sha256"):
            require(digest_ok(o.get(field)), field + " must be lowercase SHA-256")
        n, p = o.get("distinct_local_replay_failures_tested"), o.get("local_replay_passed")
        require(count_ok(n) and count_ok(p) and p <= n, "invalid local replay counts")
        for f in ("accepted", "releasable", "independent_acceptance"):
            require(o.get(f) is False, f + " cannot be asserted by worker commitment")
        for f in ("actual_browser", "physical_phone"):
            require(status_ok(o.get(f)), f + " must be observational or unverified")
        for f in ("trusted_workflow_origin", "separately_administered_custody"):
            require(o.get(f) == "unverified", f + " cannot be asserted by worker commitment")
        require(type(o.get("notes")) is str and len(o["notes"]) <= 1000, "invalid notes")
    elif k == "worker_observation":
        require(
            exact(
                o,
                "schema_version",
                "record_kind",
                "status",
                "candidate_manifest_sha256",
                "artifact_sha256",
                "frozen_contract_sha256",
                "frozen_oracle_sha256",
                "prior_record_sha256",
                "scope",
                "observations",
                "review",
                "authority",
            ),
            "observation fields differ from template",
        )
        state = o.get("status")
        require(state in ("unverified", "local_checks_only"), "invalid observation status")
        for f in (
            "candidate_manifest_sha256",
            "artifact_sha256",
            "frozen_contract_sha256",
            "frozen_oracle_sha256",
            "prior_record_sha256",
        ):
            require(
                digest_ok(o.get(f), optional=state == "unverified" or f == "prior_record_sha256"),
                f + " missing or invalid",
            )
        s = o.get("scope")
        if exact(s, "declared_workflow", "verified_origin", "origin_evidence_digest"):
            require(label_ok(s["declared_workflow"], True), "invalid workflow label")
            require(s["verified_origin"] is None, "worker cannot certify origin")
            require(digest_ok(s["origin_evidence_digest"], True), "invalid origin evidence digest")
        else:
            issues.append("scope fields differ from template")
        v = o.get("observations")
        if exact(
            v,
            "distinct_negative_scenarios",
            "positive_controls",
            "failed",
            "test_log_sha256",
            "native_browser",
            "physical_phone",
            "protected_effect_reconciliation",
            "independent_custody",
        ):
            vals = [v[x] for x in ("distinct_negative_scenarios", "positive_controls", "failed")]
            require(
                all(count_ok(x, state == "unverified") for x in vals), "invalid observation counts"
            )
            if all(count_ok(x) for x in vals):
                require(vals[2] <= vals[0] + vals[1], "failed count exceeds total")
            require(
                digest_ok(v["test_log_sha256"], state == "unverified"),
                "invalid or missing test log digest",
            )
            for f in ("native_browser", "physical_phone", "protected_effect_reconciliation"):
                require(status_ok(v[f]), f + " must be observational or unverified")
            require(v["independent_custody"] == "unverified", "worker cannot certify custody")
        else:
            issues.append("observation fields differ from template")
        r = o.get("review")
        if exact(r, "reviewer_role", "independent", "decision", "unverified_properties"):
            require(label_ok(r["reviewer_role"], True), "invalid reviewer label")
            require(
                r["independent"] is False and r["decision"] is None,
                "worker cannot certify independent review or decision",
            )
            require(labels_ok(r["unverified_properties"]), "invalid unverified property list")
        else:
            issues.append("review fields differ from template")
        a = o.get("authority")
        require(
            exact(a, "accepted", "releasable")
            and a["accepted"] is False
            and a["releasable"] is False,
            "worker cannot assert authority",
        )
    else:
        issues.append("unsupported record kind")
    return result("INVALID_RECORD" if issues else "VALID_METADATA_ONLY", issues, UNKNOWN)


def root_path(root, name):
    if type(name) is not str or not name or "\x00" in name:
        raise ValueError("invalid file path")
    p = Path(name)
    if p.is_absolute():
        raise ValueError("file path must be relative to root")
    p = (root / p).resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError("file outside root or not a regular file")
    return p


def stable_file(root, name, maximum, consume):
    p = root_path(root, name)
    with p.open("rb") as f:
        before = os.fstat(f.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > maximum:
            raise ValueError("file is not a bounded regular file")
        remaining = maximum
        while True:
            block = f.read(min(65536, remaining + 1))
            if not block:
                break
            remaining -= len(block)
            if remaining < 0:
                raise ValueError("file exceeds byte limit")
            consume(block)
        after = os.fstat(f.fileno())

        # Detect ordinary concurrent modification/replacement, not a trust boundary.
        def identity(z):
            return (z.st_dev, z.st_ino, z.st_size, z.st_mtime_ns, z.st_ctime_ns)

        if identity(before) != identity(after) or identity(after) != identity(p.stat()):
            raise ValueError("file changed while reading")


def read_record(root, name):
    data = bytearray()
    stable_file(root, name, MAX_JSON, data.extend)
    return parse(bytes(data))


def check_digest(root, path, expected):
    if not digest_ok(expected):
        return result("INVALID_RECORD", ["expected lowercase SHA-256 digest"])
    h = hashlib.sha256()
    stable_file(root, path, MAX_FILE, h.update)
    got = h.hexdigest()
    return result(
        "DIGEST_MATCH" if got == expected else "DIGEST_MISMATCH",
        [] if got == expected else ["bytes do not match commitment"],
        ("authenticity", "independent_custody"),
        computed_sha256=got,
    )


def reconcile_commitments(o):
    """Compare metadata inventories only; never claims actual protected effects."""
    if not exact(o, "expected", "observed"):
        return result("INVALID_RECORD", ["expected and observed arrays required"])

    def index(items):
        if type(items) is not list or len(items) > MAX_ENTRIES:
            raise ValueError("invalid inventory length")
        found, repeats = {}, set()
        for x in items:
            if (
                not exact(x, "id", "sha256")
                or type(x["id"]) is not str
                or not IDENT.fullmatch(x["id"])
                or not digest_ok(x["sha256"])
            ):
                raise ValueError("invalid inventory entry")
            if x["id"] in found:
                repeats.add(x["id"])
            else:
                found[x["id"]] = x["sha256"]
        return found, repeats

    a, ad = index(o["expected"])
    b, bd = index(o["observed"])
    # An empty declared inventory cannot establish completeness.
    issues = [] if a else [{"finding": "empty_expected_inventory", "id": None}]
    for name, ids in (
        ("duplicate_expected", ad),
        ("duplicate_observed", bd),
        ("missing_commitment", a.keys() - b.keys()),
        ("unexpected_commitment", b.keys() - a.keys()),
        ("digest_mismatch", {x for x in a.keys() & b.keys() if a[x] != b[x]}),
    ):
        issues.extend({"finding": name, "id": x} for x in sorted(ids))
    return result(
        "COMMITMENT_FINDINGS" if issues else "COMMITMENTS_MATCH_ONLY",
        issues,
        ("protected_effect_reconciliation", "independent_custody"),
    )


def dispatch(root, q):
    if exact(q, "op", "record") and q["op"] == "check":
        return check_record(q["record"])
    if exact(q, "op", "inventory") and q["op"] == "reconcile":
        return reconcile_commitments(q["inventory"])
    if exact(q, "op", "path", "expected_sha256") and q["op"] == "digest":
        return check_digest(root, q["path"], q["expected_sha256"])
    if exact(q, "op", "path") and q["op"] == "check-file":
        return check_record(read_record(root, q["path"]))
    if exact(q, "op") and q["op"] == "help":
        return result(
            "HELP",
            commands=[
                "check(record)",
                "check-file(path)",
                "digest(path,expected_sha256)",
                "reconcile(inventory)",
                "help",
            ],
        )
    return result("INVALID_RECORD", ["unsupported command or fields"])


def safe(operation):
    try:
        return operation()
    except (ValueError, OSError, RecursionError, OverflowError):
        return result("BLOCKED", ["invalid, unavailable, changed or oversized input"])


def emit(x):
    print(json.dumps(x, separators=(",", ":"), ensure_ascii=True), flush=True)


def repl(root):
    # Bounded JSON-lines protocol; no shell, eval, writes, network or side effects.
    while True:
        line = sys.stdin.buffer.readline(MAX_JSON + 2)
        if not line:
            return 0
        if len(line) > MAX_JSON or not line.endswith(b"\n"):
            emit(result("BLOCKED", ["incomplete or oversized JSON line"]))
            return 2  # do not parse an oversized line's remaining bytes
        emit(safe(lambda line=line: dispatch(root, parse(line))))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path.cwd(), help="local read root")
    sub = p.add_subparsers(dest="op", required=True)
    for op in ("check", "reconcile"):
        sub.add_parser(op).add_argument("path")
    dig = sub.add_parser("digest")
    dig.add_argument("path")
    dig.add_argument("expected_sha256")
    sub.add_parser("repl")
    a = p.parse_args()
    root = a.root.resolve()
    if not root.is_dir():
        emit(result("BLOCKED", ["read root unavailable"]))
        return 2
    if a.op == "repl":
        return repl(root)
    if a.op == "check":
        r = safe(lambda: check_record(read_record(root, a.path)))
    elif a.op == "reconcile":
        r = safe(lambda: reconcile_commitments(read_record(root, a.path)))
    else:
        r = safe(lambda: check_digest(root, a.path, a.expected_sha256))
    emit(r)
    return 2 if r["kind"] in ("BLOCKED", "INVALID_RECORD") else 1 if r["issues"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
