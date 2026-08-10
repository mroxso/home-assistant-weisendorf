# Installation and troubleshooting

## Installation

1. Add this repository to HACS as an **Integration**, or use the button in the root README.
2. Download it and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration**.
4. Search for **Weisendorf Digital Twin** and submit the empty setup form.

No URL, token, or credentials are required.

The Home Assistant installation must have a configured home location. The integration automatically uses those coordinates for the flood, heavy-rain, and municipal heat-plan context; it never presents a second location field.

## Map dashboard

Open Home Assistant's **Map** dashboard to see the public DZ counter and weather-station locations. They are fixed `device_tracker` markers and can also be selected explicitly in a custom Map card. Use the entity picker to add the **Map location** entity from each DZ device.

```yaml
type: map
title: Weisendorf – öffentliche Sensoren
auto_fit: true
entities:
  - device_tracker.weisendorf_uehlfelder_weg_b_west_ost
  - device_tracker.weisendorf_winterdienst_wetterstation
  - zone.home
```

## Refresh behaviour

Measurements update every five minutes. Counter values refer to the preceding 60 minutes. Sensor discovery happens on integration startup and at most once per 24 hours; reload the integration to immediately pick up a newly published location.

Flood, heavy-rain, and heat-plan context is fetched once at setup and then at most once every 24 hours. These are stable planning data, not live warnings.

## Troubleshooting

- **Setup fails:** Home Assistant could not reach a public DZ endpoint. Check outbound DNS/HTTPS access and try again later.
- **An entity is unavailable:** Its sensor may have not reported during the relevant window, or the public service may be temporarily unavailable. The source timestamp shows when data was last seen.
- **A counter is zero:** Zero is a valid count for the previous hour; unavailable is represented as `unknown`, not zero.
- **A new public sensor is missing:** Reload the integration after it appears in the DZ map.
- **Risk entity is off:** This means the configured Home Assistant location does not intersect the queried public map layer. It is not a live safety guarantee.
- **Heat-plan area is unknown:** The configured location is outside the published heat-plan polygons, or the public source has changed.

## Support boundary

This is an independent, read-only Home Assistant integration. The municipality and SDS Community operate the data endpoints; they do not provide support for this repository.
