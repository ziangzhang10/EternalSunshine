# Schloss Sanssouci

An approximate metre-scale Blender study and browser-based first-person viewer
for Sanssouci Palace. It is not a measured survey or conservation-grade model.
The source scene is arranged east-west, with the garden facade south and the
Court of Honour north.

## Source model and Blender previews

The original `schloss_sanssouci.blend` remains the editable source. The existing
scene-generation script can recreate the Blender file and previews:

```powershell
blender --background --python SchlossSanssouci/generate_sanssouci.py
```

The runtime exporter opens and edits a copy in memory; it does not save changes
to the source `.blend`.

## Virtual Sanssouci

### Requirements

- Blender 5.3 or later, with the glTF 2.0 exporter
- Node.js 22.12+ and npm

### Export the browser model

From the repository root:

```powershell
blender --background SchlossSanssouci/schloss_sanssouci.blend --python SchlossSanssouci/tools/export_glb.py
```

This inspects the scene, reports missing textures or unfamiliar material nodes,
adds a derived north entrance and interior doorway openings for navigation, and
exports a Y-up GLB to `web/public/assets/sanssouci.glb`. GLB embeds referenced
images. The Blender Z-up source is preserved.

### Run, check, and build

```powershell
cd SchlossSanssouci/web
npm ci
npm run dev
```

Open the local URL printed by Vite. Click **Enter the palace**, then use WASD
and the mouse. Space jumps, hold Shift to sprint, and hold C to crawl. In
supported Chrome versions, the viewer captures browser shortcuts while active;
press Esc to exit the simulation. Browser and operating-system shortcuts may
still work in unsupported environments. R resets to the forecourt.

```powershell
npm run typecheck
npm run build
npx playwright install chromium
npm run test:e2e
npm run preview
```

### GitHub Pages

The single Pages deployment serves the project landing page at
`https://ziangzhang10.github.io/EternalSunshine/` and the viewer at
`https://ziangzhang10.github.io/EternalSunshine/SchlossSanssouci/`. The workflow
builds the viewer into that subpath and includes the landing page in the same
Pages artifact. Pull requests to `main` and pushes to `main` run type-checking,
a production build, and a Chromium browser smoke test. Successful pushes to
`main` deploy automatically; pull requests do not deploy. Pages must be
configured to use GitHub Actions as its source. A manual workflow run with
`deploy` left false runs checks without publishing.

## Current model scope and references

The source contains 531 objects (512 meshes), 17 materials, no animation
actions, and no image textures used by materials. The runtime preparation adds a
north-facing entry and openings between the simplified room partitions so the
visitor can move between the main rooms. The service wings and architectural
details remain simplified; room and wall positions are estimated.

- [Interiors of Sanssouci Palace](https://www.schloss-sanssouci.info/en/sanssouci-palace-interiors/) — room arrangement, orientation, and published plan/elevations.
- [Construction and Architecture of Sanssouci Palace](https://www.schloss-sanssouci.info/en/sanssouci-palace-construction-architecture/) — one-storey form, fifteen-bay garden facade, domed pavilion, Court of Honour, and later wings.
- [Prussian Palaces and Gardens Foundation](https://www.spsg.de/en/palaces-gardens/object/sanssouci-palace/) — official palace overview.

See [docs/architecture.md](docs/architecture.md) for the application design and
[docs/progress.md](docs/progress.md) for tested behavior and known limitations.
