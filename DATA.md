# Data sources and licences

| Data | Used for | Licence or terms |
|---|---|---|
| [Sentinel-2 Level-2A](https://earth-search.aws.element84.com/v1), Earth Search catalogue | brightness of snow, summer greenness | free and open; contains modified Copernicus Sentinel data 2017–2026 |
| [ESA WorldCover 10 m 2021 v200](https://doi.org/10.5281/zenodo.7254221) | fields, forest, water, built-up land | CC BY 4.0 |
| [Copernicus DEM GLO-90](https://registry.opendata.aws/copernicus-dem/) | slopes and shadows | free, with attribution to the European Union and ESA |
| ERA5 through [Open-Meteo](https://open-meteo.com) | snowfall and wind | CC BY 4.0; contains modified Copernicus Climate Change Service information |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | towns, villages, population, borders, plants and mines | ODbL, © OpenStreetMap contributors |
| [Kazhydromet monthly bulletins](https://www.kazhydromet.kz/ru/ecology/ezhemesyachnyy-informacionnyy-byulleten-o-sostoyanii-okruzhayuschey) | location of state stations, comparison with PM10 | public bulletins; only the location of stations is included here |

The tables of places in `site/data` are derived from OpenStreetMap, so they are available under the ODbL.

Published snow samples used for checking:

- Karaganda power plant No. 3: A. Talovskaya, T. Adil'bayeva, E. Yazikov, *Geography, Environment, Sustainability*, 2023, 16(4), 180–192.
- Pavlodar: A. Faurat et al., *PLOS ONE*, 2025, 20(5), e0322300, https://doi.org/10.1371/journal.pone.0322300
- Temirtau: D. Kalmykov, A. Malikova, E. Oborina, Karaganda Ecological Museum, 2021 (in Russian).

Facts in the README:

- Census 2021, heating of homes: Bureau of National Statistics of Kazakhstan, *Housing characteristics of the population*, 2023.
- Air pollution and home heating: [World Bank press release, 28 March 2022](https://www.worldbank.org/en/news/press-release/2022/03/28/cost-effective-air-quality-management-in-kazakhstan).

## Code and fonts by other people

| What | Where | Licence |
|---|---|---|
| Leaflet 1.9.4 | `site/lib/leaflet.js` | BSD 2-Clause |
| geotiff.js, with the LERC decoder by Esri inside | `site/lib/geotiff.js` | MIT; LERC part Apache 2.0 |
| proj4js | `site/lib/proj4.js` | MIT |
| Geologica, Golos Text | `site/fonts` | SIL Open Font License 1.1 |
