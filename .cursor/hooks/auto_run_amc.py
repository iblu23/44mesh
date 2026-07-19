#!/usr/bin/env python3
"""Run ALIEN.py mesh probe (systems 2–3, no LLM) before every submitted prompt."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


def _extract_prompt(payload: Any) -> str:
    if isinstance(payload, str):
        return payload.strip()
    if isinstance(payload, list):
        for item in payload:
            prompt = _extract_prompt(item)
            if prompt:
                return prompt
        return ""
    if isinstance(payload, dict):
        for key in ("prompt", "userPrompt", "text", "message", "input"):
            if key in payload:
                prompt = _extract_prompt(payload[key])
                if prompt:
                    return prompt
        for value in payload.values():
            prompt = _extract_prompt(value)
            if prompt:
                return prompt
    return ""


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        print(json.dumps({"permission": "allow"}))
        return 0

    prompt = _extract_prompt(payload)
    if not prompt:
        print(json.dumps({"permission": "allow"}))
        return 0

    workspace_root = Path(__file__).resolve().parents[2]
    script_path = workspace_root / "ALIEN.py"
    log_dir = workspace_root / ".cursor" / "hooks" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "alien_before_submit.log"

    command = [sys.executable, str(script_path), str(workspace_root), "--task", prompt]
    env = os.environ.copy()
    env.setdefault("ALIEN_QUIET_MODE", "1")

    try:
        result = subprocess.run(
            command,
            cwd=str(workspace_root),
            env=env,
            capture_output=True,
            text=True,
            timeout=75,
            check=False,
        )
        with log_path.open("a", encoding="utf-8") as log_file:
            log_file.write("\n=== beforeSubmitPrompt ===\n")
            log_file.write(f"exit_code={result.returncode}\n")
            if result.stdout:
                log_file.write(result.stdout)
                if not result.stdout.endswith("\n"):
                    log_file.write("\n")
            if result.stderr:
                log_file.write("[stderr]\n")
                log_file.write(result.stderr)
                if not result.stderr.endswith("\n"):
                    log_file.write("\n")
    except Exception as exc:
        with log_path.open("a", encoding="utf-8") as log_file:
            log_file.write("\n=== beforeSubmitPrompt error ===\n")
            log_file.write(f"{exc}\n")

    print(json.dumps({"permission": "allow"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
