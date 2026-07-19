"""
runtime/memory/session_manager.py
Conversation session persistence — save/load/list/resume.
Adapted from HacxGPT-CLI's core/brain.py — System 7 upgrade.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

_SESSION_DIR = Path(os.path.expanduser("~")) / ".31mesh" / "sessions"


class SessionManager:
    def __init__(self, session_dir: Optional[str] = None):
        self.session_dir = Path(session_dir) if session_dir else _SESSION_DIR
        self.session_dir.mkdir(parents=True, exist_ok=True)

    def save(self, name: str, data: Dict[str, Any]) -> str:
        data["_saved_at"] = time.time()
        fp = self.session_dir / f"{name}.json"
        fp.write_text(json.dumps(data, indent=2, default=str))
        return str(fp)

    def load(self, name: str) -> Optional[Dict[str, Any]]:
        fp = self.session_dir / f"{name}.json"
        if not fp.exists():
            return None
        try:
            return json.loads(fp.read_text())
        except (json.JSONDecodeError, ValueError):
            return None

    def delete(self, name: str) -> bool:
        fp = self.session_dir / f"{name}.json"
        if fp.exists():
            fp.unlink()
            return True
        return False

    def list_sessions(self) -> List[str]:
        return sorted(f.stem for f in self.session_dir.glob("*.json"))

    def exists(self, name: str) -> bool:
        return (self.session_dir / f"{name}.json").exists()

    def save_conversation(self, name: str, model: str, provider: str,
                          messages: List[dict], metadata: Optional[dict] = None) -> str:
        data = {
            "model": model,
            "provider": provider,
            "messages": messages,
            "metadata": metadata or {},
        }
        return self.save(name, data)

    def load_conversation(self, name: str) -> Optional[Dict[str, Any]]:
        return self.load(name)

    def get_info(self, name: str) -> Optional[Dict[str, Any]]:
        fp = self.session_dir / f"{name}.json"
        if not fp.exists():
            return None
        try:
            data = json.loads(fp.read_text())
        except (json.JSONDecodeError, ValueError):
            return None
        info = {
            "name": name,
            "model": data.get("model"),
            "provider": data.get("provider"),
            "message_count": len(data.get("messages", [])),
            "saved_at": data.get("_saved_at"),
            "file_size": fp.stat().st_size,
        }
        return info

    def list_info(self) -> List[Dict[str, Any]]:
        return [self.get_info(name) for name in self.list_sessions() if self.get_info(name)]

    def clear_all(self) -> int:
        count = 0
        for f in self.session_dir.glob("*.json"):
            f.unlink()
            count += 1
        return count
