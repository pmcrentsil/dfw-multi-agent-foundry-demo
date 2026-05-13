from __future__ import annotations

from time import perf_counter
from typing import Any

from app.services.observability import ObservabilityRecorder


def safe_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


class NormalizationAgent:
    """Converts raw payloads into consistent records."""

    name = "Normalization Agent"

    def run(self, raw_payload: dict, ocr_facts: list[dict], recorder: ObservabilityRecorder) -> dict:
        start = perf_counter()
        services = raw_payload.get("services", {})
        normalized = {
            "traffic": self._traffic(services.get("traffic_live_all_waze", {})),
            "passengers": self._passengers(services.get("passengers_latest", {})),
            "flights": self._flights(services.get("flights_aaod", {})),
            "incidents": self._incidents(services.get("incidents", {})),
            "forecast": self._forecast(services.get("traffic_forecast_latest", {})),
            "volume": self._volume(services.get("volume_thermometer", {})),
            "ocr": ocr_facts,
        }
        total = sum(len(value) for value in normalized.values() if isinstance(value, list))
        recorder.record(
            agent=self.name,
            start_time=start,
            input_summary="Normalize traffic, passenger, flight, incident, forecast, volume, and OCR data.",
            output_summary=f"Created {total} normalized records.",
            facts_count=total,
        )
        return normalized

    def _traffic(self, service: dict) -> list[dict]:
        rows = []
        for segment, row in service.get("data", {}).items():
            if isinstance(row, dict):
                rows.append(
                    {
                        "segment": segment,
                        "speed_mph": safe_float(row.get("waze_mph")),
                        "historic_time_sec": safe_float(row.get("waze_historic_time")),
                        "actual_time_sec": safe_float(row.get("waze_time")),
                        "service_level": row.get("service_level_v2") or row.get("service_level"),
                        "jam_level": row.get("waze_jam_level") or 0,
                    }
                )
        return rows

    def _passengers(self, service: dict) -> list[dict]:
        rows = []
        for row in service.get("data", []):
            if isinstance(row, dict):
                rows.append(
                    {
                        "terminal": str(row.get("terminal", "")).strip(),
                        "total_passengers": safe_float(row.get("total")),
                    }
                )
        return rows

    def _flights(self, service: dict) -> list[dict]:
        rows = []
        data = service.get("data", {})
        for direction in ["inbound", "outbound"]:
            for row in data.get(direction, []):
                if isinstance(row, dict):
                    rows.append(
                        {
                            "terminal": str(row.get("terminal", "")).replace("TERMINAL", "").strip(),
                            "total_passengers": safe_float(row.get("total")),
                            "direction": direction,
                        }
                    )
        return rows

    def _incidents(self, service: dict) -> list[dict]:
        rows = []
        for row in service.get("data", []):
            if isinstance(row, dict):
                rows.append(
                    {
                        "status": str(row.get("status", "")).lower().strip(),
                        "category": row.get("category") or row.get("type") or "Unknown",
                        "location": row.get("location") or row.get("road") or "Unknown",
                    }
                )
        return rows

    def _forecast(self, service: dict) -> list[dict]:
        rows = []
        data = service.get("data", {})
        for row in data.get("predictions", []):
            if isinstance(row, dict):
                rows.append(
                    {
                        "segment": row.get("segment_name") or str(row.get("segment_id", "unknown")),
                        "predicted_speed_kph": safe_float(row.get("speed_kph") or row.get("predicted_speed_kph")),
                        "predicted_service_level": row.get("service_level") or row.get("predicted_service_level"),
                    }
                )
        return rows

    def _volume(self, service: dict) -> list[dict]:
        data = service.get("data", {})
        return [
            {
                "current_total_volume": data.get("all_segment_groups_current_volume"),
                "latest_camera_timestamp": data.get("latest_all_cameras_timestamp"),
            }
        ]
