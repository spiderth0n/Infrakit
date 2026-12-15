"""Turn OpenTofu/Terraform `show -json` output into small, UI-friendly summaries.

The same logic exists in web/app.js so the dashboard can read raw JSON directly.
"""

from __future__ import annotations

from typing import Any

ACTION_KEYS = ("create", "update", "delete", "replace", "read", "no-op")


def classify(actions: list[str]) -> str:
    """Collapse a Terraform actions list (e.g. ["delete", "create"]) into one word."""
    s = set(actions)
    if s == {"delete", "create"}:
        return "replace"
    for key in ("create", "delete", "update", "read"):
        if key in s:
            return key
    return "no-op"


def summarize_plan(plan: dict[str, Any]) -> dict[str, Any]:
    counts = dict.fromkeys(ACTION_KEYS, 0)
    resources = []
    for rc in plan.get("resource_changes", []) or []:
        action = classify(rc.get("change", {}).get("actions", []))
        counts[action] += 1
        resources.append(
            {
                "address": rc.get("address"),
                "type": rc.get("type"),
                "name": rc.get("name"),
                "module": rc.get("module_address"),
                "action": action,
            }
        )
    outputs = sorted((plan.get("output_changes") or {}).keys())
    return {"kind": "plan", "counts": counts, "resources": resources, "outputs": outputs}


def _walk_module(module: dict[str, Any]) -> list[dict[str, Any]]:
    found = []
    for res in module.get("resources", []) or []:
        found.append(
            {
                "address": res.get("address"),
                "type": res.get("type"),
                "name": res.get("name"),
                "mode": res.get("mode"),
                "provider": res.get("provider_name"),
            }
        )
    for child in module.get("child_modules", []) or []:
        found.extend(_walk_module(child))
    return found


def summarize_state(state: dict[str, Any]) -> dict[str, Any]:
    root = (state.get("values") or {}).get("root_module") or {}
    resources = _walk_module(root)
    outputs = sorted(((state.get("values") or {}).get("outputs") or {}).keys())
    return {"kind": "state", "count": len(resources), "resources": resources, "outputs": outputs}
