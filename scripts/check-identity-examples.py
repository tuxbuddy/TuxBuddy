#!/usr/bin/env python3
"""Check RFC-0005 examples offline. Inputs are fictional decisions from trusted adapters."""
from copy import deepcopy
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "docs/RFCs/examples/user-identity-v1.json"


def decision(data):
    left, right = data["source"], data["target"]
    if not data["enabled"] or data["version"] != 1:
        return "disabled"
    if not data["directory_available"]:
        return "unavailable"
    for actor in (left, right):
        if actor["kind"] != "user" or not actor["verified"] or not actor["session_live"]:
            return "restricted"
        if not actor["iss"] or not actor["sub"] or actor["aud"] != actor["expected_client"]:
            return "restricted"
        if not actor["tenant"] or not actor["account"] or not actor["instance"]:
            return "restricted"
        if actor["binding"] != "active" or not actor["person"] or not actor["scope_ok"]:
            return "restricted"
    if left["tenant"] != right["tenant"] or left["person"] != right["person"]:
        return "restricted"
    identical = (left["iss"], left["sub"]) == (right["iss"], right["sub"])
    if not identical and not data["approved_link"]:
        return "restricted"
    if not data["current_generation"] or not data["same_evidence"]:
        return "restricted"
    if data["operation"] == "review":
        other = data["reviewer_person"]
        if not other or other == right["person"] or not data["reviewer_authorized"]:
            return "restricted"
        return "reviewer_distinct"
    return "identity_matched" if data["operation"] == "read" else "restricted"


def check():
    fixture = json.loads(SOURCE.read_text())
    seen = set()
    for case in fixture["cases"]:
        name = case["name"]
        if name in seen:
            raise ValueError(f"duplicate case: {name}")
        seen.add(name)
        data = deepcopy(fixture["baseline"])
        for path, value in case["set"].items():
            parts = path.split(".")
            dest = data
            for field in parts[:-1]:
                dest = dest[field]
            if parts[-1] not in dest or type(dest[parts[-1]]) is not type(value):
                raise ValueError(f"unknown or mistyped input: {path}")
            dest[parts[-1]] = value
        result = decision(data)
        if result != case["expect"]:
            raise ValueError(f"{name}: got {result}, expected {case['expect']}")
    if not seen:
        raise ValueError("empty fixture")
    print(f"RFC-0005 examples: {len(seen)} consistent")


if __name__ == "__main__":
    check()
