"""
runtime/deployment/updater.py
Auto-update engine — checks GitHub releases and applies updates.
Adapted from HacxGPT-CLI's utils/updater.py — System 19 upgrade.
"""

from __future__ import annotations

import os
import subprocess
import sys
from typing import Tuple

_GITHUB_API = "https://api.github.com/repos/HacxGPT-Official/31-Mesh/releases/latest"
_GITHUB_VERSION = "https://raw.githubusercontent.com/HacxGPT-Official/31-Mesh/main/pyproject.toml"


class Updater:
    @staticmethod
    def get_remote_version() -> str:
        try:
            import requests
            resp = requests.get(_GITHUB_VERSION, timeout=5)
            if resp.status_code == 200:
                for line in resp.text.split("\n"):
                    line = line.strip()
                    if line.startswith("version = "):
                        return line.split("=")[1].strip().strip('"').strip("'")
            return ""
        except Exception:
            return ""

    @staticmethod
    def get_local_version() -> str:
        try:
            from pyproject.toml import version
            return version
        except ImportError:
            try:
                import toml
                data = toml.load("pyproject.toml")
                return data.get("project", {}).get("version", "0.0.0")
            except Exception:
                return "0.0.0"

    @staticmethod
    def check_for_updates() -> Tuple[bool, str]:
        remote = Updater.get_remote_version()
        local = Updater.get_local_version()
        if not remote:
            return False, "Could not reach update server."
        try:
            if tuple(map(int, remote.split("."))) > tuple(map(int, local.split("."))):
                return True, remote
        except (ValueError, TypeError):
            if remote != local:
                return True, remote
        return False, local

    @staticmethod
    def update() -> Tuple[bool, str]:
        try:
            script = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "scripts", "update.py")
            if not os.path.exists(script):
                script = os.path.join(os.getcwd(), "scripts", "update.py")
            if not os.path.exists(script):
                return False, "Update script not found."
            subprocess.check_call([sys.executable, script])
            return True, "Update applied. Restart recommended."
        except subprocess.CalledProcessError as e:
            return False, f"Update failed: {e}"
        except Exception as e:
            return False, f"Unexpected error: {e}"
