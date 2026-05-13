from __future__ import annotations

from collections import defaultdict
from time import perf_counter

from app.services.observability import ObservabilityRecorder


class RulesAgent:
    """Computes facts before the model sees the data."""

    name = "Rules Agent"

    def run(self, normalized: dict, recorder: ObservabilityRecorder) -> dict:
        start = perf_counter()
        facts = {
            "traffic": self._traffic_facts(normalized.get("traffic", [])),
            "passengers": self._rank_terminals(normalized.get("passengers", [])),
            "flights": self._rank_terminals(normalized.get("flights", [])),
            "incidents": self._incident_summary(normalized.get("incidents", [])),
            "forecast": self._forecast_facts(normalized.get("forecast", [])),
            "volume": self._volume_facts(normalized.get("volume", [])),
            "ocr": self._ocr_facts(normalized.get("ocr", [])),
        }
        fact_count = (
            len(facts["traffic"])
            + len(facts["passengers"])
            + len(facts["flights"])
            + len(facts["forecast"])
            + len(facts["volume"])
            + len(facts["ocr"])
            + 1
        )
        recorder.record(
            agent=self.name,
            start_time=start,
            input_summary="Apply deterministic thresholds for delays, volume, incidents, forecast, and OCR signals.",
            output_summary=f"Generated {fact_count} structured facts.",
            facts_count=fact_count,
        )
        return facts

    def _traffic_facts(self, rows: list[dict]) -> list[dict]:
        facts = []
        for row in rows:
            actual = row.get("actual_time_sec")
            historic = row.get("historic_time_sec")
            delay_percent = None
            if actual is not None and historic not in (None, 0):
                delay_percent = ((actual - historic) / historic) * 100

            service_level = row.get("service_level")
            jam_level = row.get("jam_level") or 0
            severity = "low"
            flagged = False

            if service_level in ["D", "E", "F"]:
                severity = "severe"
                flagged = True
            elif delay_percent is not None and delay_percent >= 75:
                severity = "high"
                flagged = True
            elif delay_percent is not None and delay_percent >= 30:
                severity = "moderate"
                flagged = True
            elif jam_level >= 1:
                severity = "moderate"
                flagged = True
            elif service_level == "C":
                severity = "watch"
                flagged = True

            if flagged:
                facts.append(
                    {
                        "segment": row["segment"],
                        "speed_mph": row.get("speed_mph"),
                        "historic_time_sec": historic,
                        "actual_time_sec": actual,
                        "delay_percent": round(delay_percent, 2) if delay_percent is not None else None,
                        "service_level": service_level,
                        "jam_level": jam_level,
                        "severity": severity,
                    }
                )

        facts.sort(
            key=lambda x: (
                {"severe": 4, "high": 3, "moderate": 2, "watch": 1, "low": 0}.get(x["severity"], 0),
                x.get("delay_percent") or 0,
            ),
            reverse=True,
        )
        return facts[:8]

    def _rank_terminals(self, rows: list[dict]) -> list[dict]:
        totals = defaultdict(float)
        for row in rows:
            terminal = row.get("terminal")
            value = row.get("total_passengers")
            if terminal and value is not None:
                totals[terminal] += value
        ranked = [{"terminal": k, "total_passengers": round(v, 2)} for k, v in totals.items()]
        ranked.sort(key=lambda item: item["total_passengers"], reverse=True)
        return ranked[:5]

    def _incident_summary(self, rows: list[dict]) -> dict:
        active_statuses = {"open", "in-progress", "in progress"}
        active = 0
        closed = 0
        categories = defaultdict(int)
        for row in rows:
            status = row.get("status", "")
            categories[row.get("category") or "Unknown"] += 1
            if status in active_statuses:
                active += 1
            elif status == "closed":
                closed += 1
        return {
            "active_count": active,
            "closed_count": closed,
            "categories": dict(categories),
        }

    def _forecast_facts(self, rows: list[dict]) -> list[dict]:
        facts = []
        for row in rows:
            los = row.get("predicted_service_level")
            speed = row.get("predicted_speed_kph")
            if los in ["C", "D", "E", "F"] or (speed is not None and speed < 10):
                facts.append(
                    {
                        "segment": row.get("segment"),
                        "predicted_speed_kph": speed,
                        "predicted_service_level": los,
                        "severity": "severe" if los in ["D", "E", "F"] else "moderate",
                    }
                )
        return facts[:8]

    def _volume_facts(self, rows: list[dict]) -> list[dict]:
        facts = []
        for row in rows:
            if row.get("current_total_volume") in [None, 0]:
                facts.append(
                    {
                        "source": "volume_thermometer",
                        "status": "missing_or_zero",
                        "message": "Current volume is missing or zero. The model should not estimate utilization from this field.",
                    }
                )
        return facts

    def _ocr_facts(self, rows: list[dict]) -> list[dict]:
        facts = []
        for row in rows:
            if row.get("type") == "tsa_wait_time":
                facts.append(row)
            elif row.get("type") == "document_signal":
                facts.append(row)
            elif row.get("type") == "ocr_metadata":
                facts.append(row)
        return facts
