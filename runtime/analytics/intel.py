"""
runtime/analytics/intel.py
System 18 — Analytics Feedback Intelligence Layer.

Collects analytics events and emits them for Evolution Engine consumption.
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId


@dataclass
class SessionData:
    started_at: datetime
    user_id: Optional[str] = None
    page_views: int = 0
    clicks: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


class AnalyticsIntelEngine:
    def __init__(self, event_bus: Optional[EventBus] = None) -> None:
        self._event_bus = event_bus
        self._session_data: Dict[str, SessionData] = {}
        self._page_view_counts: Dict[str, int] = {}
        self._click_counts: Dict[str, int] = {}
        self._sub_agents: List[str] = [
            "HeatmapAnalyst",
            "ScrollBehaviorTracker",
            "SessionReplayAnalyst",
            "DropoffDetector",
            "InsightGenerator",
        ]

    async def track_page_view(
        self,
        page_id: str,
        session_id: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        self._page_view_counts[page_id] = self._page_view_counts.get(page_id, 0) + 1
        if session_id in self._session_data:
            self._session_data[session_id].page_views += 1
        await self._emit("analytics.page_view", {
            "page_id": page_id,
            "session_id": session_id,
            "event_type": "page_view",
            "value": 1.0,
            **(metadata or {}),
        })

    async def track_click(
        self,
        element_id: str,
        page_id: str,
        session_id: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        self._click_counts[element_id] = self._click_counts.get(element_id, 0) + 1
        if session_id in self._session_data:
            self._session_data[session_id].clicks += 1
        await self._emit("analytics.click_event", {
            "element_id": element_id,
            "page_id": page_id,
            "session_id": session_id,
            "event_type": "click",
            "value": 1.0,
            **(metadata or {}),
        })

    async def start_session(
        self,
        session_id: str,
        user_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        self._session_data[session_id] = SessionData(
            started_at=datetime.now(timezone.utc),
            user_id=user_id,
            metadata=metadata or {},
        )
        await self._emit("analytics.session_started", {
            "session_id": session_id,
            "user_id": user_id,
            "event_type": "session_start",
            "value": 1.0,
            **(metadata or {}),
        })

    async def end_session(
        self,
        session_id: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        session = self._session_data.pop(session_id, None)
        duration = 0.0
        page_views = 0
        clicks = 0
        if session:
            duration = (datetime.now(timezone.utc) - session.started_at).total_seconds()
            page_views = session.page_views
            clicks = session.clicks
        await self._emit("analytics.session_ended", {
            "session_id": session_id,
            "duration_seconds": duration,
            "page_views": page_views,
            "clicks": clicks,
            "event_type": "session_end",
            "value": 1.0,
            **(metadata or {}),
        })

    async def report_friction(
        self,
        page_id: str,
        friction_type: str,
        severity: float,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        await self._emit("analytics.friction_detected", {
            "page_id": page_id,
            "friction_type": friction_type,
            "severity": severity,
            "event_type": "friction",
            "value": severity,
            **(metadata or {}),
        })

    async def report_insight(
        self,
        insight_type: str,
        confidence: float,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        await self._emit("analytics.insight_ready", {
            "insight_type": insight_type,
            "confidence": confidence,
            "event_type": "insight",
            "value": confidence,
            **(metadata or {}),
        })

    async def _emit(self, event_type: str, payload: Dict[str, Any]) -> None:
        await self._event_bus.publish(DomainEvent.create(
            event_type=event_type,
            source_system=SystemId.ANALYTICS_FEEDBACK_INTELLIGENCE_LAYER,
            correlation_id=str(uuid.uuid4()),
            payload=payload,
        ))

    def get_page_view_count(self, page_id: str) -> int:
        return self._page_view_counts.get(page_id, 0)

    def get_click_count(self, element_id: str) -> int:
        return self._click_counts.get(element_id, 0)

    def get_session_data(self, session_id: str) -> Optional[SessionData]:
        return self._session_data.get(session_id)

    async def analyze(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze collected analytics data and return insights."""
        total_page_views = sum(self._page_view_counts.values())
        total_clicks = sum(self._click_counts.values())
        active_sessions = len(self._session_data)
        
        insights = []
        if total_page_views > 0:
            top_pages = sorted(self._page_view_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            insights.append({
                "type": "top_pages",
                "data": [{"page": p, "views": v} for p, v in top_pages],
            })
        
        if total_clicks > 0:
            top_elements = sorted(self._click_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            insights.append({
                "type": "top_elements",
                "data": [{"element": e, "clicks": c} for e, c in top_elements],
            })
        
        return {
            "total_page_views": total_page_views,
            "total_clicks": total_clicks,
            "active_sessions": active_sessions,
            "insights": insights,
        }

    async def process_heatmap(self, page_id: str, interactions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Process heatmap interaction data."""
        return {
            "page_id": page_id,
            "interaction_count": len(interactions),
            "processed_at": datetime.now(timezone.utc).isoformat(),
        }

    async def analyse_sessions(self, session_ids: List[str]) -> Dict[str, Any]:
        """Analyze specific sessions."""
        sessions = [self._session_data.get(sid) for sid in session_ids if sid in self._session_data]
        return {
            "sessions_analyzed": len(sessions),
            "total_duration": sum(
                (datetime.now(timezone.utc) - s.started_at).total_seconds() for s in sessions
            ),
            "avg_page_views": sum(s.page_views for s in sessions) / len(sessions) if sessions else 0,
            "avg_clicks": sum(s.clicks for s in sessions) / len(sessions) if sessions else 0,
        }

    async def synthesise_insights(self) -> Dict[str, Any]:
        """Synthesize high-level insights from all collected data."""
        return await self.analyze({})