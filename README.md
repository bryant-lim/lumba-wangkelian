# Lumba Wang Kelian

A browser racing game on the real road over the hills from Kaki Bukit to Wang Kelian, Perlis (federal route 226), in a Proton Saga Iswara. It starts at the View Point gate at the top. English and Bahasa Melayu, on desktop and phone.

It is a sister game to [Lumba Jerai](https://github.com/bryant-lim/lumba-jerai) and shares its engine.

## Run it

There is no build step. Serve the folder and open it:

```bash
python3 -m http.server 8000
```

Then go to http://localhost:8000. Opening `index.html` directly as a file will not work. The page loads three.js from jsDelivr, so it needs an internet connection.

## Stay up to date with Lumba Jerai

```bash
python3 tools/sync.py
```

This fetches the latest Lumba Jerai, reapplies the Wang Kelian changes and records the commit in `upstream.json`. If upstream changed a line that a patch depends on, it says which one and writes nothing. `--check` reports without writing.

Do not edit the shared files by hand, because the next sync overwrites them. Change the patches in `tools/sync.py` instead. These files belong to this game and are never overwritten: `js/place.js`, `js/iswara.js`, `js/axia.js`, `data/road.json`, `data/terrain.json`, `data/iswara.json`, `data/axia.json`, `manifest.webmanifest`, `icons/`.

## Rebuild the data

| Command | Makes |
| --- | --- |
| `python3 tools/build_data.py` | road, buildings and terrain |
| `python3 tools/build_iswara.py model.glb` | the player's car, from the Sketchfab download |
| `python3 tools/build_axia.py` | the Axia seen in traffic |

## Credits

- **Player's car:** ["1992 Proton Saga Iswara"](https://sketchfab.com/3d-models/1992-proton-saga-iswara-2dde0733acf9465dbc772c12c0d77e09) by [zairiqzairiqpixarcarsbfdi](https://sketchfab.com/zairiqzairiqpixarcarsbfdi), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Modified: engine bay, suspension and plates removed, some parts simplified, textures reduced, rescaled, new materials and working lights.
- **Bezza in traffic:** ["Bezza Perodua Sedan"](https://sketchfab.com/3d-models/bezza-perodua-sedan-fa38fcdd8b9f488588e96d4347bb99ac) by sofeaaas27, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), modified.
- **Driver's view cabin:** carried over from Lumba Jerai.
- **Axia in traffic:** original model, made for this game.
- **Road and buildings:** © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL.
- **Elevation:** Mapzen terrain tiles (SRTM).
- **Weather:** [Open-Meteo](https://open-meteo.com/).

Unofficial fan project, not affiliated with Proton, Perodua, Tesla or RTM.
