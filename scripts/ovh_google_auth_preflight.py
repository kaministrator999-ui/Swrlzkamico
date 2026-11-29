#!/usr/bin/env python3
"""Read-only OVH Google account migration gate (no credentials or writes).

Usage:
  python3 scripts/ovh_google_auth_preflight.py --engine-origin ENGINE_HTTPS_ORIGIN --chat-origin CHAT_HTTPS_ORIGIN
  python3 scripts/ovh_google_auth_preflight.py --self-test

Pass is origin syntax only, NOT DNS, TLS, Google Console, or login acceptance.
The existing Google account and engine pairing architecture remains authoritative.
See docs/runbooks/GOOGLE_OAUTH_CHAT_AUTH_RUNBOOK.md.
"""
import argparse
import ipaddress
import re
from urllib.parse import urlsplit


def origin_problem(origin):
    try:
        parsed = urlsplit(origin)
        host = parsed.hostname
        port = parsed.port
    except ValueError:
        return "invalid origin or port"
    if parsed.scheme != "https" or not host or parsed.username is not None or parsed.password is not None:
        return "an HTTPS hostname origin is required"
    if parsed.path or parsed.query or parsed.fragment or "?" in origin or "#" in origin:
        return "origin must not contain a path, query or fragment"
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        return "Google production OAuth rejects raw IP addresses"
    labels = host.split(".")
    if len(labels) < 2 or len(host) > 253 or not re.fullmatch(r"[a-z][a-z0-9-]*", labels[-1]):
        return "a publicly registrable DNS hostname is required"
    if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part) for part in labels):
        return "invalid DNS hostname"
    if port == 0:
        return "invalid port"
    return None


def normalized_origin(origin):
    parsed = urlsplit(origin)
    port = parsed.port
    return ("https", parsed.hostname, 443 if port is None else port)


def problems(engine, chat):
    result = []
    for label, value in (("Engine", engine), ("Chat", chat)):
        problem = origin_problem(value)
        if problem:
            result.append(label + ": " + problem)
    if not result and normalized_origin(engine) == normalized_origin(chat):
        result.append("Engine and Chat must retain distinct origins for the existing pairing contract")
    return result


def self_test():
    cases = [
        ("https://192.0.2.10", "https://192.0.2.10:8443", 2),
        ("https://[2001:db8::1]", "https://chat.example.com", 1),
        ("https://engine.example.com", "https://chat.example.com:8443", 0),
        ("https://example.com", "https://example.com:8443", 0),
        ("https://example.com", "https://EXAMPLE.com:443", 1),
        ("http://engine.example.com", "https://chat.example.com", 1),
        ("https://engine.example.com/", "https://chat.example.com", 1),
        ("https://user@engine.example.com", "https://chat.example.com", 1),
        ("https://engine.example.com:0", "https://chat.example.com", 1),
        ("https://engine.example.com:99999", "https://chat.example.com", 1),
        ("https://engine.example.com?", "https://chat.example.com", 1),
        ("https://localhost", "https://chat.example.com", 1),
    ]
    for engine, chat, expected in cases:
        actual = problems(engine, chat)
        if len(actual) != expected:
            raise AssertionError((engine, chat, expected, actual))
    print("Origin preflight self-test: 12/12 passed")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine-origin")
    parser.add_argument("--chat-origin")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if not args.engine_origin or not args.chat_origin:
        parser.error("both origins are required")
    errors = problems(args.engine_origin, args.chat_origin)
    if errors:
        for error in errors:
            print("BLOCKED: " + error)
        return 1
    print("Origin syntax PASS; verify domain authorization, DNS and TLS separately.")
    print("Remaining gates:")
    print("1. Register the exact Chat JavaScript origin on the existing Google Web client.")
    print("2. Configure the exact Engine parent origin in the Chat pairing allowlist.")
    print("3. Confirm live account status, server token verification and durable storage.")
    print("4. Verify unauthenticated access, account isolation, pairing and logout in Chromium.")
    print("5. Complete real Google login in an owner-controlled browser.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
