// Downloads the Tel Aviv map data once, from OpenStreetMap through the Overpass
// API (free, no key), and keeps it in data/raw/. The game never runs this.
//
//   node tools/download-osm.mjs            downloads only the parts that are missing
//
// Behind a proxy on Node 22+: NODE_USE_ENV_PROXY=1 node tools/download-osm.mjs
import { mkdir, writeFile, access } from 'node:fs/promises';
import { gzipSync } from 'node:zlib';

const AREA = { south: 32.055, west: 34.755, north: 32.095, east: 34.808 };
const ROWS = 4, COLS = 3;
const SERVERS = [
  'https://overpass-api.de/api/interpreter',
  'https://overpass.kumi.systems/api/interpreter',
  'https://overpass.private.coffee/api/interpreter',
  'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
];
const OUT = new URL('../data/raw/', import.meta.url);
const sleep = ms => new Promise(r => setTimeout(r, ms));

const parts = [];
for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) {
  const dLat = (AREA.north - AREA.south) / ROWS, dLon = (AREA.east - AREA.west) / COLS;
  const s = AREA.south + r * dLat, w = AREA.west + c * dLon;
  const box = [s, w, s + dLat, w + dLon].map(v => v.toFixed(6)).join(',');
  parts.push([`part-${r}-${c}`, `
    way["building"](${box}); relation["building"](${box});
    way["building:part"](${box}); relation["building:part"](${box});
    way["highway"~"^(motorway|trunk|primary|secondary|tertiary)(_link)?$|^(unclassified|residential|living_street)$"](${box});
    way["leisure"~"^(park|garden)$"](${box}); relation["leisure"~"^(park|garden)$"](${box});
    way["landuse"~"^(grass|recreation_ground|village_green)$"](${box});
    way["natural"~"^(beach|sand)$"](${box}); relation["natural"~"^(beach|sand)$"](${box});`]);
}
// The coast continues outside the area, so the sea looks right to the horizon.
parts.push(['coast', 'way["natural"="coastline"](31.90,34.60,32.30,34.90);']);

async function fetchPart(body) {
  const data = `[out:json][timeout:90];(${body});out tags geom;`;
  for (let round = 0; round < 12; round++) for (const url of [...SERVERS]) {
    try {
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'User-Agent': 'osm-city-downloader/1.0', 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({ data }),
        signal: AbortSignal.timeout(45000),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = await res.json();
      if (json.remark) throw new Error(json.remark); // the server gave up half way
      if (!json.elements.length) throw new Error('empty answer');
      SERVERS.sort((a, b) => (b === url) - (a === url)); // ask this one first next time
      return json;
    } catch (e) {
      console.log(`  ${new URL(url).host}: ${e.cause?.code || e.message}`);
      await sleep(1500 + round * 1500);
    }
  }
  throw new Error('No map server answered. Try again later.');
}

await mkdir(OUT, { recursive: true });
for (const [name, body] of parts) {
  const file = new URL(`${name}.json.gz`, OUT);
  if (await access(file).then(() => true, () => false)) { console.log(`${name}: already here`); continue; }
  const json = await fetchPart(body);
  await writeFile(file, gzipSync(JSON.stringify(json), { level: 9 }));
  console.log(`${name}: ${json.elements.length} objects`);
  await sleep(1000);
}
console.log('Map data is complete.');
