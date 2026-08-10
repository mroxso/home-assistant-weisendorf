# Installation and troubleshooting

## Installation

1. Add this repository to HACS as an **Integration**, or use the button in the root README.
2. Download it and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration**.
4. Search for **Weisendorf Digital Twin** and submit the empty setup form.

No URL, token, or credentials are required.

## Refresh behaviour

Measurements update every five minutes. Counter values refer to the preceding 60 minutes. Sensor discovery happens on integration startup and at most once per 24 hours; reload the integration to immediately pick up a newly published location.

## Troubleshooting

- **Setup fails:** Home Assistant could not reach a public DZ endpoint. Check outbound DNS/HTTPS access and try again later.
- **An entity is unavailable:** Its sensor may have not reported during the relevant window, or the public service may be temporarily unavailable. The source timestamp shows when data was last seen.
- **A counter is zero:** Zero is a valid count for the previous hour; unavailable is represented as `unknown`, not zero.
- **A new public sensor is missing:** Reload the integration after it appears in the DZ map.

## Support boundary

This is an independent, read-only Home Assistant integration. The municipality and SDS Community operate the data endpoints; they do not provide support for this repository.
