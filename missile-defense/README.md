# Night Shield

A 3D missile defense game over the real Tel Aviv. It runs in the browser and is separate from the PRIME app in this repository.

Run it: `python3 -m http.server 8123` in this folder, then open http://127.0.0.1:8123/

- Click a rocket to stop it. Drag to look around. Enter restarts.
- Add `#fps` to the address to see the speed.
- `vendor/` holds three.js, so nothing is loaded from the internet.

## The map

Map data © OpenStreetMap contributors, available under the Open Database License (https://www.openstreetmap.org/copyright).

1. `node tools/download-osm.mjs` downloads the area once into `data/raw/`.
2. `node tools/build-city.mjs` turns it into `data/city.json`, the only map file the game loads.

## Progress

- [x] Step 0: basic game
- [x] Step 1: real Tel Aviv
- [ ] Step 2: night and lights
- [ ] Step 3: missiles, fire and smoke
- [ ] Step 4: explosions
- [ ] Step 5: clouds
- [ ] Step 6: missile camera
