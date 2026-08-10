# Data sources and API contract

## Decision

The integration queries the public Grafana API that powers the DZ frequency-counter dashboard. This is the closest publicly reachable source of the measurements themselves. It does not scrape the map or dashboard HTML.

The DZ SensorThings endpoint is used only for sensor discovery: it supplies active locations, names, coordinates, and stable `thingUID` values. Although it follows SensorThings naming, public routes for `Things`, `Datastreams`, and `Observations` return errors; it cannot be used as the telemetry API.

## Sources

| Purpose | Public endpoint | Used by integration |
| --- | --- | --- |
| Official public DZ | `https://dz.weisendorf.de/#/` | Reference only |
| Discovery | `https://dz.weisendorf.de/datasource-data/sensorthings/Locations/` | Yes |
| Dashboard API | `https://dashboard-public.sds.community/api/ds/query` | Yes |
| Grafana dashboard definition | `https://dashboard-public.sds.community/api/dashboards/uid/frequenzzahlung` | Research/reference |

The DZ configuration explicitly links the frequency layer to the public Grafana dashboard and sends its `thingUID` as the dashboard's sensor parameter. The public dashboard definition identifies its source as the Azure Data Explorer/Kusto database `sds_core_silver`, datasource UID `BSsVoLa4z`, table `fact_events_niotix_fullview(2)`.

## Discovery request

The integration requests `Locations` as GeoJSON with a filter for:

- `description eq 'Frequenzzählung'` for counters;
- `description eq 'Wetterstation_Weisendorf'` for weather;
- Weisendorf tenant UID `D6FECFFC-B65C-4409-A07D-66AF67FF4BC8`;
- active, non-deleted records.

Discovered values are refreshed every 24 hours so newly published public sensors are included after Home Assistant reload/restart.

## Telemetry query

Telemetry is fetched every five minutes via Grafana's public `POST /api/ds/query` endpoint. The query is KQL and contains only the discovered identifiers and a fixed allow-list of datapoint titles. It returns:

- frequency counts: `sum(todouble(Event_Value))` in the preceding 60 minutes and the most recent event timestamp;
- weather readings: newest `Event_Value` from the preceding 24 hours (`arg_max(Event_DateTimeUTC, ...)`).

This intentionally corrects a dashboard presentation issue: some source dashboard daily panels use `count()` (number of events), while a traffic count is represented by `Event_Value`. The integration uses `sum(Event_Value)` for all frequency entities.

## Availability and privacy

Both endpoints are public, cloud-hosted services and may change without a formal versioning guarantee. The integration sends no personal data or credentials and is strictly read-only. It exposes only aggregate classifications (people/vehicle type and direction), never video or identity data.

## Home location context sources

The DZ embeds these official Bavaria LfU services, which the integration queries directly at Home Assistant's configured latitude/longitude:

| Context entity | Endpoint/layer | Refresh |
| --- | --- | --- |
| HQ100 / extreme flood hazard | `hwrk/ueberschwemmungsgebiete`: `hwgf_hq100`, `hwgf_hqextrem` | 24 hours |
| Heavy-rain flow path / depression | `wasser/oberflaechenabfluss`: `fliesswege`, `senken_aufstau` | 24 hours |
| Heat-plan zone and public target data | DZ `datasource-data/kwp/potenzial_2045.json` | 24 hours |

Flood and heavy-rain status use a standard WMS `GetFeatureInfo` request around the configured point. Heat-plan zone selection uses the containing public GeoJSON polygon. No address, coordinates, or location history leaves Home Assistant beyond the point sent to the relevant public LfU service.
