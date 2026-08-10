# Entity model

## Frequency counters

Each discovered frequency-counter location becomes a Home Assistant device. The integration creates 12 measurement sensors for it:

| Class | Directions |
| --- | --- |
| Pedestrians | In, Out |
| Bicycles | In, Out |
| Cars | In, Out |
| Trucks | In, Out |
| Buses | In, Out |
| Motorcycles | In, Out |

Every value is the count of crossings over the last hour, not a lifetime meter. Its attributes include the source datapoint title, aggregation rule, and source timestamp.

Each counter and weather-station device also has one **Map location** device-tracker entity. These fixed markers use the source coordinates published by the DZ and appear in Home Assistant's Map dashboard. Counter markers expose `crossings_last_hour`; weather markers expose `temperature_c`.

## Weather station

Each discovered public weather station becomes a device with these measurement entities:

- Temperature and dew point (`°C`)
- Relative humidity (`%`)
- Air pressure (`hPa`)
- Precipitation rate (`mm/h`)
- Wind speed (`km/h`) and wind direction (`°`)

Only public data with clear Home Assistant semantics is created. Map-only layers, planning data, business listings, and protected infrastructure are deliberately excluded.

## Home location context

The integration also creates entities for Home Assistant's configured home location. It never asks for, stores, or duplicates coordinates. Location context is refreshed at most once every 24 hours:

- **HQ100 flood hazard** and **Extreme flood hazard** are on when the configured home point intersects the respective public Bayerisches Landesamt für Umwelt (LfU) hazard polygon.
- **Heavy-rain flow path** and **Heavy-rain depression** are on when the point intersects the LfU's topographic advisory layers.
- **Municipal heat plan area** contains the public 2045 heat-plan zone at that point. Its attributes expose the public area-level energy demand, CO₂, energy mix, current inventory, dominant use, and planning category.

These are static planning/hazard indicators, not live event warnings. In particular, the LfU's heavy-rain map is a topographic advisory product and must not be interpreted as a property- or building-specific inundation forecast.
