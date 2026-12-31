# AqQar

**A satellite map of 2,345 towns and villages in Kazakhstan. It shows where people darken the snow and no state air station stands nearby.**

Live site: https://aqqar.ansarwork.com/?lang=en (English, Russian, Kazakh; no sign-up, free)

![Map of Kazakhstan with footprints of darkened snow](docs/home.jpg)

*Aq qar* means "white snow" in Kazakh.

## Why

- 41% of households in Kazakhstan heat with coal, wood or other solid fuel (Census 2021).
- The World Bank calls small home stoves and boilers a major source of fine particles (PM2.5) in the country and estimates more than 10,000 premature deaths a year from outdoor air pollution.
- State air stations stand in 70 of 6,215 towns and villages. In 41 of the 90 cities there is none.

Snow lies outside all winter and collects the soot, ash and dust that settle from the air. It gets darker, and a satellite can see that. So the snow can tell where to look first.

## What it does

| Page | What you can do |
|---|---|
| **Map** | Find your town: how much darker its snow is because of people, with the uncertainty and the risk of a false mark |
| **Check a live image** | Your browser finds a clear Sentinel-2 image, downloads it and measures the snow again |
| **Stations** | See 25 blind spots (270,000 people), choose how many stations the budget allows, copy a ready proposal |
| **Lab** | Test the snow on the ground with a coffee filter and a phone camera |
| **Method** | How the map is made, what was checked, what did not work |

![A town page](docs/town.jpg)

A **blind spot** is a place with at least 3,000 residents, a footprint found in at least five clear images, and more than 15 km to the nearest Kazhydromet (state) station.

## How it works

1. 1,202 clear Sentinel-2 scenes from five winters (2022–2026), 194 tiles of 110 × 110 km.
2. In every scene the brightness of snow on open fields is compared with clean snow far from people in the same scene. The difference is the darkening.
3. Nature darkens snow too: grass, shadows, thin cover. A gradient boosting model learned natural darkness on 485,000 pixels far from people (37 features: summer greenness, trees, slopes, shadows, snow depth and others). It never sees the distance to houses, the coordinates or the winter images. Its prediction is subtracted.
4. What remains around a town, 0.3–3 km from its edge, is the **human footprint**. It counts only if it is larger than the error measured at 2,533 empty points in the steppe.

## Does it work?

| Check | Result |
|---|---|
| Empty steppe | false mark at 59 of 2,254 points (2.6%) |
| Abandoned villages, where nobody lights a stove | false mark at 8 of 196 (4.1%) |
| Snow samples near Karaganda power plant No. 3 (published by other scientists) | the order of six distances is almost the same, rank correlation 0.94, n = 6 |
| Snow samples in Temirtau, 209 points | weak but significant link, rank correlation 0.33 (95% interval 0.08–0.53) |
| PM10 at state stations | rank correlation 0.71, n = 15 |

What did **not** work or is not proven:

- Inside Pavlodar the snow brightness has no link with the dust samples.
- The difference between coal towns and gas towns is not proven: abandoned villages show a similar difference.
- 54–85 of the 252 footprints may be false, mostly in small villages.
- The model explains only 32% of the natural variation on land it has not seen.

## Limits

AqQar does **not** measure the air, PM2.5 or health. It shows how much darker the snow is and where to take samples first. "No footprint found" does not mean "clean". There is no estimate for the south, where snow melts early. One live image can be off by up to 12%, so it is a hint, not a conclusion.

## Try it

**The site** works from a plain folder: open `site/index.html`. The internet is needed only for the live image.

**The short example**, one scene and one city, takes about a minute:

```
pip install -r requirements.txt
python simple_check.py
```

**The full calculation** is in `pipeline/`, the order of the steps is in [pipeline/README.md](pipeline/README.md). It downloads the scenes from an open archive and runs on an ordinary laptop.

## What is inside

```
simple_check.py   one scene, one city, every step explained
pipeline/         full calculation: scenes, model, rings, checks, map tiles
site/             the website: plain HTML, CSS and JavaScript, no build step
docs/             screenshots
DATA.md           data sources and their licences
```

## When and how it was made

The code, the data tables and the site were created on 29–30 December 2026; the texts of the site were edited on 31 December. The work was kept in an ordinary folder, not in git, so the history here starts with one import commit.

AqQar was made with the help of the AI assistant Claude. It took part in the literature search, the code, the calculations and the texts. The data and the code are open, so every number can be recalculated.

Not made by the author: [Leaflet](https://leafletjs.com) (map), [geotiff.js](https://geotiffjs.github.io) and [proj4js](https://github.com/proj4js/proj4js) (reading satellite images in the browser), the fonts Geologica and Golos Text, and the open data listed in [DATA.md](DATA.md).

## Licence

Code: MIT, see [LICENSE](LICENSE). Data: see [DATA.md](DATA.md).
