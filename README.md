# Weisendorf Digital Twin for Home Assistant

[![Open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mroxso&repository=home-assistant-weisendorf&category=integration)

Home Assistant integration for the public, live data behind the [Digitaler Zwilling Markt Weisendorf](https://dz.weisendorf.de/#/).

The HACS integration icon uses the official Markt Weisendorf crest, supplied by the municipality on its public website.

It provides the public frequency counters as Home Assistant sensors: pedestrian, bicycle, car, truck, bus, and motorcycle crossings for every active location and direction. It also creates practical weather-station entities for temperature, humidity, air pressure, precipitation rate, wind, and dew point.

Every public counter and weather station is also available as a fixed map marker in Home Assistant's Map dashboard.

## Install with HACS

Click the button above, choose **Download**, restart Home Assistant, then go to **Settings → Devices & services → Add integration** and select **Weisendorf Digital Twin**.

Alternatively add `https://github.com/mroxso/home-assistant-weisendorf` as a custom HACS repository of category **Integration**.

## What the counters mean

Each counter entity is a rolling sum of crossings over the preceding 60 minutes, updated every five minutes. A device is created for each active counter location; its entities distinguish direction and vehicle/person class.

The integration is read-only and needs no credentials. It uses public endpoints operated for the Weisendorf Digital Twin. See [the documentation](docs/README.md) for the data sources, API contract, design decisions, limitations, and troubleshooting.

## Development

```sh
pytest
ruff check .
```

See [versioning and CI documentation](docs/versioning.md) for release conventions and the GitHub validation workflows.
