"""Constants for the Weisendorf Digital Twin integration."""

from datetime import timedelta

DOMAIN = "weisendorf_dz"
PLATFORMS = ["sensor", "binary_sensor", "device_tracker"]

DZ_BASE_URL = "https://dz.weisendorf.de"
GRAFANA_URL = "https://dashboard-public.sds.community/api/ds/query"
GRAFANA_DATASOURCE_UID = "BSsVoLa4z"
GRAFANA_DATABASE = "sds_core_silver"
TENANT_UID = "D6FECFFC-B65C-4409-A07D-66AF67FF4BC8"

COUNTER_DESCRIPTION = "Frequenzzählung"
WEATHER_DESCRIPTION = "Wetterstation_Weisendorf"
UPDATE_INTERVAL = timedelta(minutes=5)
DISCOVERY_INTERVAL = timedelta(hours=24)
LOCATION_CONTEXT_INTERVAL = timedelta(hours=24)

FLOOD_WMS_URL = "https://www.lfu.bayern.de/gdi/wms/hwrk/ueberschwemmungsgebiete"
HEAVY_RAIN_WMS_URL = "https://www.lfu.bayern.de/gdi/wms/wasser/oberflaechenabfluss"
HEAT_PLAN_URL = f"{DZ_BASE_URL}/datasource-data/kwp/potenzial_2045.json"

COUNTER_METRICS = (
    "CrossingDelta_in_person",
    "CrossingDelta_out_person",
    "CrossingDelta_in_bicycle",
    "CrossingDelta_out_bicycle",
    "CrossingDelta_in_car",
    "CrossingDelta_out_car",
    "CrossingDelta_in_truck",
    "CrossingDelta_out_truck",
    "CrossingDelta_in_bus",
    "CrossingDelta_out_bus",
    "CrossingDelta_in_motorbike",
    "CrossingDelta_out_motorbike",
)

WEATHER_METRICS = (
    "Temperatur",
    "Luftfeuchtigkeit (rel.)",
    "Luftdruck",
    "Niederschlag pro h",
    "Windgeschwindigkeit",
    "Windrichtung",
    "Taupunkt",
)
