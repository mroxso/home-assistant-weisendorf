"""Client for public data used by the Weisendorf Digital Twin."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from xml.etree import ElementTree

import aiohttp

from .const import (
    COUNTER_DESCRIPTION,
    COUNTER_METRICS,
    DZ_BASE_URL,
    FLOOD_WMS_URL,
    GRAFANA_DATABASE,
    GRAFANA_DATASOURCE_UID,
    GRAFANA_URL,
    HEAT_PLAN_URL,
    HEAVY_RAIN_WMS_URL,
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

    async def async_fetch_location_context(self, latitude: float, longitude: float) -> dict[str, Any]:
        """Return public flood, heavy-rain, and heat-plan context for one point."""
        flood_layers = {
            "flood_hq100": "hwgf_hq100",
            "flood_hq_extreme": "hwgf_hqextrem",
        }
        rain_layers = {
            "heavy_rain_flow_path": "fliesswege",
            "heavy_rain_depression": "senken_aufstau",
        }
        context: dict[str, Any] = {}
        for key, layer in flood_layers.items():
            context[key] = await self._async_wms_intersects(FLOOD_WMS_URL, layer, latitude, longitude)
        for key, layer in rain_layers.items():
            context[key] = await self._async_wms_intersects(HEAVY_RAIN_WMS_URL, layer, latitude, longitude)

        heat_plan = await self._async_get_json(HEAT_PLAN_URL, {})
        context["heat_plan"] = self._heat_plan_at_point(heat_plan, longitude, latitude)
        return context

    async def _async_wms_intersects(self, url: str, layer: str, latitude: float, longitude: float) -> bool:
        """Use WMS GetFeatureInfo to determine whether a point intersects a layer."""
        delta = 0.0001
        params = {
            "SERVICE": "WMS",
            "VERSION": "1.1.1",
            "REQUEST": "GetFeatureInfo",
            "LAYERS": layer,
            "QUERY_LAYERS": layer,
            "STYLES": "",
            "SRS": "EPSG:4326",
            "BBOX": f"{longitude - delta},{latitude - delta},{longitude + delta},{latitude + delta}",
            "WIDTH": "101",
            "HEIGHT": "101",
            "X": "50",
            "Y": "50",
            "FEATURE_COUNT": "10",
        }
        try:
            async with self._session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=20)) as response:
                response.raise_for_status()
                root = ElementTree.fromstring(await response.text())
        except (aiohttp.ClientError, TimeoutError, ValueError, ElementTree.ParseError) as err:
            raise WeisendorfDzApiError(f"Could not query {layer}: {err}") from err
        if root.tag.endswith("ServiceExceptionReport"):
            raise WeisendorfDzApiError(f"WMS error while querying {layer}")
        return len(root) > 0

    @classmethod
    def _heat_plan_at_point(cls, payload: dict[str, Any], longitude: float, latitude: float) -> dict[str, Any] | None:
        """Find the public heat-plan polygon containing the point."""
        for feature in payload.get("features", []):
            geometry = feature.get("geometry", {})
            if cls._geometry_contains(geometry, longitude, latitude):
                return dict(feature.get("properties", {}))
        return None

    @classmethod
    def _geometry_contains(cls, geometry: dict[str, Any], longitude: float, latitude: float) -> bool:
        """Return whether a WGS84 GeoJSON polygon or multipolygon contains a point."""
        coordinates = geometry.get("coordinates", [])
        if geometry.get("type") == "Polygon":
            return cls._polygon_contains(coordinates, longitude, latitude)
        if geometry.get("type") == "MultiPolygon":
            return any(cls._polygon_contains(polygon, longitude, latitude) for polygon in coordinates)
        return False

    @staticmethod
    def _polygon_contains(rings: list[list[list[float]]], longitude: float, latitude: float) -> bool:
        """Use ray casting for the exterior ring and exclude interior holes."""
        def contains_ring(ring: list[list[float]]) -> bool:
            inside = False
            for previous, current in zip(ring, ring[1:] + ring[:1], strict=False):
                x1, y1 = previous
                x2, y2 = current
                if (y1 > latitude) != (y2 > latitude) and longitude < (x2 - x1) * (latitude - y1) / (y2 - y1) + x1:
                    inside = not inside
            return inside

        return bool(rings) and contains_ring(rings[0]) and not any(contains_ring(ring) for ring in rings[1:])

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
