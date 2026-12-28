#!/usr/bin/env python3
"""Check RFC-0005 examples offline. Inputs are fictional decisions from trusted adapters."""
from copy import deepcopy
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "docs/RFCs/examples/user-identity-v1.json"


IDENTIFIERS = ("iss", "sub", "expected_client", "aud", "instance", "account", "tenant", "person")


def present(value):
    # Check for blanks without changing the identifiers used for comparisons.
    return isinstance(value, str) and bool(value.strip())


def decision(data):
    if data.get("enabled") is not True or type(data.get("version")) is not int or data["version"] != 1:
        return "disabled"
    if data.get("directory_available") is not True:
        return "unavailable"
    left, right = data.get("source"), data.get("target")
    for actor in (left, right):
        if not isinstance(actor, dict) or actor.get("kind") != "user":
            return "restricted"
        if actor.get("verified") is not True or actor.get("session_live") is not True:
            return "restricted"
        if not all(present(actor.get(key)) for key in IDENTIFIERS):
            return "restricted"
        if actor["aud"] != actor["expected_client"]:
            return "restricted"
        if actor.get("binding") != "active" or actor.get("scope_ok") is not True:
            return "restricted"
    # RFC-0005 models two different products with separate client registrations.
    if (left["iss"], left["expected_client"]) == (right["iss"], right["expected_client"]):
        return "restricted"
    if left["tenant"] != right["tenant"] or left["person"] != right["person"]:
        return "restricted"
    identical = (left["iss"], left["sub"]) == (right["iss"], right["sub"])
    if not identical and data.get("approved_link") is not True:
        return "restricted"
    if data.get("current_generation") is not True or data.get("same_evidence") is not True:
        return "restricted"
    if data.get("operation") == "review":
        other = data.get("reviewer_person")
        if not present(other) or other == right["person"] or data.get("reviewer_authorized") is not True:
            return "restricted"
        return "reviewer_distinct"
    return "identity_matched" if data.get("operation") == "read" else "restricted"


def missing_fields(baseline):
    for key in ("version", "enabled", "directory_available", "operation", "source", "target",
                "current_generation", "same_evidence"):
        data = deepcopy(baseline)
        del data[key]
        yield key, data
    for side in ("source", "target"):
        for key in (*IDENTIFIERS, "kind", "verified", "session_live", "binding", "scope_ok"):
            data = deepcopy(baseline)
            del data[side][key]
            yield f"{side}.{key}", data
    for key in ("reviewer_person", "reviewer_authorized"):
        data = deepcopy(baseline)
        data["operation"] = "review"
        del data[key]
        yield key, data
    data = deepcopy(baseline)
    data["target"]["sub"] = "other-subject"
    del data["approved_link"]
    yield "approved_link", data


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
    omitted = list(missing_fields(fixture["baseline"]))
    for key, data in omitted:
        if decision(data) not in {"disabled", "unavailable", "restricted"}:
            raise ValueError(f"missing field allowed: {key}")
    print(f"RFC-0005 examples: {len(seen)} consistent, {len(omitted)} omissions denied")


if __name__ == "__main__":
    check()
