AqQar: код расчёта

Как повторить карту (Python 3.11+, пакеты: numpy scipy pandas scikit-learn rasterio pyproj shapely requests pillow matplotlib openpyxl):
 1. plan.py, tiles.py   выбор ясных зимних сцен Sentinel-2 в открытом каталоге Earth Search
 2. harvest.py       загрузка каналов B03, B04, B08, B11 и маски SCL в сетке 160 м
 3. compose.py       потемнение D по каждой сцене и медиана по сценам (core.py: маска, чистый уровень, формула)
 4. summer.py, dem.py, weather.py   летние снимки, рельеф, погода для модели ИИ
 5. ai_run.py        обучение модели «снег без людей» (ai.py: признаки), проверка на блоках 5° × 2,5° (примерно 360 × 280 км)
 6. tune_run.py      донастройка на далёкой степи каждого участка, проверка на блоках 40 км
 7. rings_run.py     кольца вокруг каждого населённого пункта и контрольные точки (rings2.py)
 8. run_facts.py     все числа работы (facts.py, stats1.py, agg.py, ext.py)
 9. ghost.py         вторая контрольная группа: заброшенные сёла
10. spots.py, srcs.py   тёмные пятна вдали от посёлков, снег вокруг станций и заводов
11. render.py, build_site.py, make_site.py   плитки карты и данные сайта
12. kar20.py, figs.py   сверка с пробами снега у Карагандинской ТЭЦ-3 на сетке 20 м, рисунки
13. extra.py, zones_xlsx.py   сверка с постами, очередь слепых зон, таблицы для текста работы
14. pavlodar.py     сверка с пробами снега из кварталов Павлодара
15. tm_plan.py, tm_get.py, temirtau.py   300 проб снега в Темиртау и снимки той же зимы; temirtau_karta/ чтение напечатанной карты проб
16. parity.py, parity_t.js   сверка расчёта в браузере (site/js/live.js) с расчётом на Python

prostoy_raschet.py   короткий пример с пояснениями: одна сцена, один город. С него удобно начать.

Открытые таблицы сайта: разделитель точка с запятой, десятичная запятая. В Python: pd.read_csv(файл, sep=';', decimal=',').

Данные: Copernicus Sentinel-2, ESA WorldCover 2021, Copernicus DEM, ERA5 через Open-Meteo, © участники OpenStreetMap (ODbL).
