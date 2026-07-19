"""
runtime/deployment/release.py
Release orchestration system.

System 19: Deployment Intelligence
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result, SystemId, Cluster
from runtime.deployment.types import ReleaseStatus, Release


@dataclass(frozen=True)
class Release:
    """Release metadata."""

    release_id: str
    version: str
    commit_hash: str
    status: ReleaseStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    artifacts: List[str] = field(default_factory=list)
    changelog: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    canary_id: Optional[str] = None
    rollback_version: Optional[str] = None


class ReleaseManager:
    """
    Release orchestration system.

    Manages:
    - Release creation and tracking
    - Build artifact management
    - Release versioning
    - Deployment coordination
    """

    def __init__(self) -> None:
        self._releases: Dict[str, Release] = {}

    def create_release(
        self,
        version: str,
        commit_hash: str,
        changelog: List[str],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Result[Release, Exception]:
        """Create a new release."""
        try:
            release_id = self._generate_release_id(version, commit_hash)

            release = Release(
                release_id=release_id,
                version=version,
                commit_hash=commit_hash,
                status=ReleaseStatus.PENDING,
                created_at=datetime.now(timezone.utc),
                changelog=changelog,
                metadata=metadata or {},
            )

            self._releases[release_id] = release

            return Result.ok(release)

        except Exception as e:
            return Result.err(e)

    def start_build(self, release_id: str) -> Result[bool, Exception]:
        """Mark release as building."""
        try:
            release = self._releases.get(release_id)
            if not release:
                return Result.err(ValueError(f"Release not found: {release_id}"))

            updated = Release(
                **release.__dict__,
                status=ReleaseStatus.BUILDING,
                started_at=datetime.now(timezone.utc),
            )

            self._releases[release_id] = updated

            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def add_artifact(
        self,
        release_id: str,
        artifact_path: str,
    ) -> Result[bool, Exception]:
        """Add build artifact to release."""
        try:
            release = self._releases.get(release_id)
            if not release:
                return Result.err(ValueError(f"Release not found: {release_id}"))

            artifacts = list(release.artifacts)
            artifacts.append(artifact_path)

            updated = Release(
                **release.__dict__,
                artifacts=artifacts,
            )

            self._releases[release_id] = updated

            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def mark_testing(self, release_id: str) -> Result[bool, Exception]:
        """Mark release as in testing phase."""
        try:
            release = self._releases.get(release_id)
            if not release:
                return Result.err(ValueError(f"Release not found: {release_id}"))

            updated = Release(
                **release.__dict__,
                status=ReleaseStatus.TESTING,
            )

            self._releases[release_id] = updated

            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def mark_deploying(self, release_id: str) -> Result[bool, Exception]:
        """Mark release as deploying."""
        try:
            release = self._releases.get(release_id)
            if not release:
                return Result.err(ValueError(f"Release not found: {release_id}"))

            updated = Release(
                **release.__dict__,
                status=ReleaseStatus.DEPLOYING,
            )

            self._releases[release_id] = updated

            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def mark_verifying(self, release_id: str) -> Result[bool, Exception]:
        """Mark release as in verification phase."""
        try:
            release = self._releases.get(release_id)
            if not release:
                return Result.err(ValueError(f"Release not found: {release_id}"))

            updated = Release(
                **release.__dict__,
                status=ReleaseStatus.VERIFYING,
            )

            self._releases[release_id] = updated

            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def mark_canary(self, release_id: str, canary_id: str) -> Result[bool, Exception]:
        """Mark release as in canary deployment."""
        try:
            release = self._releases.get(release_id)
            if not release:
                return Result.err(ValueError(f"Release not found: {release_id}"))

            updated = Release(
                **release.__dict__,
                status=ReleaseStatus.CANARY,
                canary_id=canary_id,
            )

            self._releases[release_id] = updated

            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def mark_progressive_rollout(self, release_id: str) -> Result[bool, Exception]:
        """Mark release as in progressive rollout."""
        try:
            release = self._releases.get(release_id)
            if not release:
                return Result.err(ValueError(f"Release not found: {release_id}"))

            updated = Release(
                **release.__dict__,
                status=ReleaseStatus.PROGRESSIVE_ROLLOUT,
            )

            self._releases[release_id] = updated

            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def mark_completed(self, release_id: str) -> Result[bool, Exception]:
        """Mark release as completed."""
        try:
            release = self._releases.get(release_id)
            if not release:
                return Result.err(ValueError(f"Release not found: {release_id}"))

            updated = Release(
                **release.__dict__,
                status=ReleaseStatus.COMPLETED,
                completed_at=datetime.now(timezone.utc),
            )

            self._releases[release_id] = updated

            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def mark_failed(
        self,
        release_id: str,
        reason: str,
    ) -> Result[bool, Exception]:
        """Mark release as failed."""
        try:
            release = self._releases.get(release_id)
            if not release:
                return Result.err(ValueError(f"Release not found: {release_id}"))

            metadata = dict(release.metadata)
            metadata["failure_reason"] = reason
            metadata["failed_at"] = datetime.now(timezone.utc).isoformat()

            updated = Release(
                **release.__dict__,
                status=ReleaseStatus.FAILED,
                metadata=metadata,
                completed_at=datetime.now(timezone.utc),
            )

            self._releases[release_id] = updated

            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def mark_rolled_back(
        self,
        release_id: str,
        rollback_version: str,
    ) -> Result[bool, Exception]:
        """Mark release as rolled back."""
        try:
            release = self._releases.get(release_id)
            if not release:
                return Result.err(ValueError(f"Release not found: {release_id}"))

            metadata = dict(release.metadata)
            metadata["rolled_back_at"] = datetime.now(timezone.utc).isoformat()
            metadata["rollback_version"] = rollback_version

            updated = Release(
                **release.__dict__,
                status=ReleaseStatus.ROLLED_BACK,
                rollback_version=rollback_version,
                metadata=metadata,
                completed_at=datetime.now(timezone.utc),
            )

            self._releases[release_id] = updated

            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def get_release(self, release_id: str) -> Optional[Release]:
        """Get release by ID."""
        return self._releases.get(release_id)

    def list_releases(
        self,
        status: Optional[ReleaseStatus] = None,
        limit: int = 10,
    ) -> List[Release]:
        """List releases, optionally filtered by status."""
        releases = list(self._releases.values())

        if status:
            releases = [r for r in releases if r.status == status]

        # Sort by created_at desc
        releases.sort(key=lambda r: r.created_at, reverse=True)

        return releases[:limit]

    def get_latest_successful(self) -> Optional[Release]:
        """Get the most recent successful release."""
        successful = [
            r for r in self._releases.values()
            if r.status == ReleaseStatus.COMPLETED
        ]

        if not successful:
            return None

        return max(successful, key=lambda r: r.completed_at or datetime.min.replace(tzinfo=timezone.utc))

    def get_releases_by_version_prefix(
        self,
        version_prefix: str,
        limit: int = 10,
    ) -> List[Release]:
        """Get releases matching version prefix."""
        releases = [
            r for r in self._releases.values()
            if r.version.startswith(version_prefix)
        ]

        releases.sort(key=lambda r: r.created_at, reverse=True)
        return releases[:limit]

    def _generate_release_id(self, version: str, commit_hash: str) -> str:
        """Generate unique release ID."""
        timestamp = str(int(time.time()))
        data = f"{version}:{commit_hash}:{timestamp}"
        hash_val = hashlib.md5(data.encode()).hexdigest()[:8]
        return f"rel-{version}-{hash_val}"

    @property
    def system_id(self) -> SystemId:
        return SystemId.DEPLOYMENT_RELEASE_INTELLIGENCE_SYSTEM

    @property
    def cluster(self) -> Cluster:
        return Cluster.INFRASTRUCTURE