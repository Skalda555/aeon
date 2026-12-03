import base64
import binascii
import json
import re
from datetime import datetime, timezone

from http_client import SourceError, request

BRANCH = "aeon-last30-usage"


def reserve(repo, token, commit, provider, cost, limit):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or not re.fullmatch(r"[0-9a-f]{40}", commit) or not token:
        raise SourceError("Rozpočtová evidence není dostupná")
    header = ("Authorization", f"Bearer {token}")
    parts = {"repo": repo}
    month = datetime.now(timezone.utc).strftime("%Y-%m")
    for _ in range(4):
        try:
            current = request("ledger-read", {"ref": BRANCH}, header=header, path_parts=parts)
            sha = current["sha"]
            state = json.loads(base64.b64decode(current["content"]))
            if not isinstance(state, dict) or set(state) != {"month", "reserved", "requests"}:
                raise ValueError
            if not isinstance(state["month"], str) or not re.fullmatch(r"\d{4}-\d{2}", state["month"]) or state["month"] > month:
                raise ValueError
            if any(not isinstance(state[field], dict) or any(type(n) is not int or n < 0 for n in state[field].values()) for field in ("reserved", "requests")):
                raise ValueError
        except SourceError as error:
            if error.code != 404:
                raise
            try:
                request("ledger-init", header=header, path_parts=parts, body={
                    "ref": f"refs/heads/{BRANCH}", "sha": commit,
                })
            except SourceError as exists:
                if exists.code not in (409, 422):
                    raise
                # Another run may be writing the first record. Only the run
                # that created the ref can initialize an empty ledger.
                continue
            sha = None
            state = {"month": month, "reserved": {}, "requests": {}}
        except (KeyError, ValueError, TypeError, binascii.Error, RecursionError):
            raise SourceError("Poškozená rozpočtová evidence") from None
        if state["month"] != month:
            state = {"month": month, "reserved": {}, "requests": {}}
        total = sum(state["reserved"].values())
        if total + cost > limit:
            return None, total
        state["reserved"][provider] = state["reserved"].get(provider, 0) + cost
        state["requests"][provider] = state["requests"].get(provider, 0) + 1
        body = {
            "branch": BRANCH,
            "message": f"Last30: rezervace {provider} ({month} UTC)",
            "content": base64.b64encode(json.dumps(state, sort_keys=True).encode()).decode(),
        }
        if sha:
            body["sha"] = sha
        try:
            request("ledger-write", header=header, body=body, path_parts=parts)
            return cost, total + cost
        except SourceError as error:
            if error.code not in (409, 422):
                raise
    raise SourceError("Souběh zápisů do rozpočtové evidence")
