"""Tests for the public Weisendorf DZ API client."""

from custom_components.weisendorf_dz.api import DzSensor, WeisendorfDzApi


def test_counter_query_uses_sum_of_event_values() -> None:
    """A count is represented by Event_Value, not the number of records."""
    api = WeisendorfDzApi(None)
    query = api._counter_query(["15-734"])
    assert "sum(todouble(Event_Value))" in query
    assert 'DTwin_DTwinID in ("15-734")' in query
    assert "CrossingDelta_in_person" in query


def test_weather_query_uses_newest_value() -> None:
    """Weather should be a snapshot rather than an accumulated total."""
    api = WeisendorfDzApi(None)
    query = api._weather_query(["15-1832"])
    assert "arg_max(Event_DateTimeUTC, todouble(Event_Value))" in query
    assert 'DTwin_DTwinID in ("15-1832")' in query


def test_discovered_sensor_model() -> None:
    """The discovery model preserves source metadata."""
    sensor = DzSensor(uid="15-734", name="Uehlfelder Weg B~West~Ost", kind="counter", latitude=49.6, longitude=10.8)
    assert sensor.uid == "15-734"
    assert sensor.kind == "counter"


def test_heat_plan_polygon_contains_point_and_excludes_hole() -> None:
    """Heat-plan selection uses GeoJSON geometry, including interior holes."""
    geometry = {
        "type": "Polygon",
        "coordinates": [
            [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]],
            [[3, 3], [7, 3], [7, 7], [3, 7], [3, 3]],
        ],
    }
    assert WeisendorfDzApi._geometry_contains(geometry, 1, 1)
    assert not WeisendorfDzApi._geometry_contains(geometry, 5, 5)
