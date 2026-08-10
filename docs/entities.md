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

## Weather station

Each discovered public weather station becomes a device with these measurement entities:

- Temperature and dew point (`°C`)
- Relative humidity (`%`)
- Air pressure (`hPa`)
- Precipitation rate (`mm/h`)
- Wind speed (`km/h`) and wind direction (`°`)

Only public data with clear Home Assistant semantics is created. Map-only layers, planning data, business listings, and protected infrastructure are deliberately excluded.
