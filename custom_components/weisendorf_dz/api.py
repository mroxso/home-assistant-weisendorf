"""Client for public data used by the Weisendorf Digital Twin."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import aiohttp

from .const import (
    COUNTER_DESCRIPTION,
    COUNTER_METRICS,
    DZ_BASE_URL,
    GRAFANA_DATABASE,
    GRAFANA_DATASOURCE_UID,
    GRAFANA_URL,
    TENANT_UID,
    WEATHER_DESCRIPTION,
    WEATHER_METRICS,
)


class WeisendorfDzApiError(Exception):
    """Raised when a public DZ endpoint cannot be read."""


@dataclass(frozen=True, slots=True)
class DzSensor:
    """A sensor exposed by the DZ location discovery feed."""

    uid: str
    name: str
    kind: str
    latitude: float | None = None
    longitude: float | None = None


class WeisendorfDzApi:
    """Read the public discovery and telemetry endpoints."""

    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def async_discover_sensors(self) -> list[DzSensor]:
        """Discover active frequency counters and weather stations."""
        sensors: list[DzSensor] = []
        for description, kind in (
            (COUNTER_DESCRIPTION, "counter"),
            (WEATHER_DESCRIPTION, "weather"),
        ):
            params = {
                "$resultFormat": "GeoJSON",
                "$filter": (
                    f"description eq '{description}' and "
                    f"properties/tenantUID eq '{TENANT_UID}' and "
                    "properties/deletedFlag eq 'False' and "
                    "properties/activeFlag eq 'True'"
                ),
                "$expand": "Things",
            }
            payload = await self._async_get_json(
                f"{DZ_BASE_URL}/datasource-data/sensorthings/Locations/", params
            )
            for feature in payload.get("features", []):
                properties = feature.get("properties", {})
                uid = properties.get("Things/0/properties/thingUID")
                name = properties.get("Things/0/name")
                coordinates = feature.get("geometry", {}).get("coordinates", [])
                if not uid or not name:
                    continue
                sensors.append(
                    DzSensor(
                        uid=str(uid),
                        name=str(name),
                        kind=kind,
                        longitude=coordinates[0] if len(coordinates) > 1 else None,
                        latitude=coordinates[1] if len(coordinates) > 1 else None,
                    )
                )
        return sensors

    async def async_fetch_measurements(self, sensors: list[DzSensor]) -> dict[tuple[str, str], dict[str, Any]]:
        """Fetch five-minute counter totals and latest weather readings."""
        counters = [sensor.uid for sensor in sensors if sensor.kind == "counter"]
        weather = [sensor.uid for sensor in sensors if sensor.kind == "weather"]
        queries = []
        if counters:
            queries.append(self._query("counters", self._counter_query(counters)))
        if weather:
            queries.append(self._query("weather", self._weather_query(weather)))
        if not queries:
            return {}
        payload = {
            "from": "now-1h",
            "to": "now",
            "queries": queries,
        }
        response = await self._async_post_json(GRAFANA_URL, payload)
        measurements: dict[tuple[str, str], dict[str, Any]] = {}
        for result in response.get("results", {}).values():
            for frame in result.get("frames", []):
                fields = [field.get("name") for field in frame.get("schema", {}).get("fields", [])]
                values = frame.get("data", {}).get("values", [])
                for row in zip(*values, strict=False):
                    item = dict(zip(fields, row, strict=False))
                    sensor = str(item.pop("Sensor"))
                    metric = str(item.pop("Metric"))
                    measurements[(sensor, metric)] = item
        return measurements

    @staticmethod
    def _quote(values: tuple[str, ...] | list[str]) -> str:
        return ", ".join(f'"{value}"' for value in values)

    def _counter_query(self, sensor_ids: list[str]) -> str:
        return (
            "fact_events_niotix_fullview(2) "
            "| where Event_DateTimeUTC > ago(1h) "
            f"| where DTwin_DTwinID in ({self._quote(sensor_ids)}) "
            f"| where Datapoint_Title in ({self._quote(COUNTER_METRICS)}) "
            "| summarize Value=sum(todouble(Event_Value)), LastSeen=max(Event_DateTimeUTC) "
            "by Sensor=tostring(DTwin_DTwinID), Metric=Datapoint_Title"
        )

    def _weather_query(self, sensor_ids: list[str]) -> str:
        return (
            "fact_events_niotix_fullview(2) "
            "| where Event_DateTimeUTC > ago(24h) "
            f"| where DTwin_DTwinID in ({self._quote(sensor_ids)}) "
            f"| where Datapoint_Title in ({self._quote(WEATHER_METRICS)}) "
            "| summarize arg_max(Event_DateTimeUTC, todouble(Event_Value)) "
            "by Sensor=tostring(DTwin_DTwinID), Metric=Datapoint_Title"
        )

    @staticmethod
    def _query(ref_id: str, query: str) -> dict[str, Any]:
        return {
            "refId": ref_id,
            "datasource": {"uid": GRAFANA_DATASOURCE_UID},
            "database": GRAFANA_DATABASE,
            "queryType": "KQL",
            "querySource": "raw",
            "rawMode": True,
            "resultFormat": "table",
            "query": query,
        }

    async def _async_get_json(self, url: str, params: dict[str, str]) -> dict[str, Any]:
        try:
            async with self._session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=20)) as response:
                response.raise_for_status()
                return await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise WeisendorfDzApiError(f"Could not retrieve {url}: {err}") from err

    async def _async_post_json(self, url: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            async with self._session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=20)) as response:
                response.raise_for_status()
                return await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise WeisendorfDzApiError(f"Could not query public telemetry: {err}") from err
