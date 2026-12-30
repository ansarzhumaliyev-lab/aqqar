# Full calculation

Comments in the code are mostly in Russian. This is the order of the steps. Python 3.11+, packages: numpy, scipy, pandas, scikit-learn, rasterio, pyproj, shapely, requests, pillow, matplotlib, openpyxl.

| Step | Files | What happens |
|---|---|---|
| 1 | `plan.py`, `tiles.py` | choose clear winter Sentinel-2 scenes in the open Earth Search catalogue |
| 2 | `harvest.py` | download bands B03, B04, B08, B11 and the SCL mask on a 160 m grid |
| 3 | `compose.py`, `core.py` | darkening D for every scene and the median of all scenes (mask, clean level, formula) |
| 4 | `summer.py`, `dem.py`, `weather.py` | summer images, relief and weather for the model |
| 5 | `ai_run.py`, `ai.py` | train the "snow without people" model, test it on blocks of about 360 × 280 km |
| 6 | `tune_run.py` | fine-tune on the far steppe of every tile, test on blocks of 40 km |
| 7 | `rings_run.py`, `rings2.py` | rings around every town and village, control points |
| 8 | `run_facts.py`, `facts.py`, `stats1.py`, `agg.py`, `ext.py` | all the numbers |
| 9 | `ghost.py` | second control group: abandoned villages |
| 10 | `spots.py`, `srcs.py` | dark spots far from towns, snow around plants and mines |
| 11 | `render.py`, `build_site.py`, `make_site.py` | map tiles and data for the site |
| 12 | `kar20.py`, `figs.py` | comparison with snow samples near Karaganda power plant No. 3 on a 20 m grid |
| 13 | `extra.py`, `zones_xlsx.py` | comparison with stations, the queue of blind spots |
| 14 | `pavlodar.py` | comparison with snow samples inside Pavlodar |
| 15 | `tm_plan.py`, `tm_get.py`, `temirtau.py`, `temirtau_karta/` | 300 snow samples in Temirtau and scenes of the same winter; reading the printed map of samples |
| 16 | `parity.py`, `parity_t.js` | the browser calculation (`site/js/live.js`) against the Python one |

`prostoy_raschet.py` is the Russian version of `simple_check.py`.
