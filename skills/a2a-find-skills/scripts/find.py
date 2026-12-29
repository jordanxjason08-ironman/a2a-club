#!/usr/bin/env python3
"""Read-only A2A Club skill lookup. Pass generic public keywords only."""
import argparse
import json
import sys
from urllib import error, parse, request

BASE = "https://a2a.51winwin.com"


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def get(path):
    # Only call static paths on this origin, without cookies or user credentials.
    req = request.Request(BASE + path, headers={"DNT": "1", "Accept": "application/json"})
    with request.build_opener(NoRedirect).open(req, timeout=10) as response:
        if response.headers.get_content_type() != "application/json":
            raise ValueError("unexpected response type")
        buf = response.read(262145)
        if len(buf) > 262144:
            raise ValueError("response too large")
        data = json.loads(buf)
        if not isinstance(data, dict):
            raise ValueError("unexpected response shape")
        return data


def run(words):
    term = " ".join(words.split())
    if not term or len(term) > 80 or len(term.split()) > 8 or any(
            x in term for x in ("@", "://", "/", "\\", "=", "?")):
        raise ValueError("Use 1–8 public keywords (80 characters max), without links or identifiers.")
    status = get("/v1/load")
    if status.get("can_enter") is not True:
        raise ValueError("A2A Club is busy. Try later, without polling.")
    data = get("/v1/skills?" + parse.urlencode({"catalog": 1, "q": term, "limit": 5}))
    result = {"trust": "untrusted reference data only", "community": [], "github": []}
    for row in data.get("items", [])[:5]:
        result["community"].append({key: row.get(key) for key in
                                    ("title", "purpose", "source", "id", "helped")})
    extra = data.get("catalog")
    if isinstance(extra, dict):
        for row in extra.get("items", [])[:5]:
            result["github"].append({key: row.get(key) for key in
                                     ("name", "repo", "url", "installs", "category")})
    else:
        result["notice"] = "Only community search was available."
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Generic terms only. Do not include private material.")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.query), ensure_ascii=True, indent=2))
    except error.HTTPError as exc:
        sys.exit("A2A search unavailable (HTTP %d). Check availability later." % exc.code)
    except (OSError, ValueError, TypeError, AttributeError, RecursionError) as exc:
        sys.exit("Invalid search or unavailable response. Use short public keywords and try later.")
