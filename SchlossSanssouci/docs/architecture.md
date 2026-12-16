# Virtual Sanssouci architecture

## Data flow

```text
schloss_sanssouci.blend
        |
        | Blender Python inspection + in-memory walkability preparation
        v
tools/export_glb.py
        |
        | glTF 2.0 binary, Y-up, materials and embedded images
        v
web/public/assets/sanssouci.glb
        |
        | Vite serves locally / copies into dist
        v
Three.js GLTFLoader -> rendered scene -> Octree collision world
```

The `.blend` file is the source of truth. The exporter opens it read-only from
the user's perspective: doorway geometry is prepared in Blender memory and
only the GLB is written. It reports source dimensions, material names, shader
nodes, image references, and any missing external images before exporting.

The model uses metric units with Blender Z-up. The glTF exporter performs the
standard Z-up to Y-up conversion (`export_yup=True`); Three.js uses Y-up for the
camera, gravity, player capsule, and collision calculations.

## Runtime

- **Vite** serves `web/` and builds the viewer with the repository subpath
  `/EternalSunshine/SchlossSanssouci/`.
- **Three.js** owns the scene, renderer, lighting, resize handling, and GLB
  loading.
- Browser pointer lock handles mouse look; WASD input drives the player.
- Space jumps while grounded, Shift sprints, and C lowers the player capsule
  and movement speed for crawling.
- The viewer uses the Keyboard Lock API, when supported, to capture browser
  shortcuts during the simulation; Escape exits and releases the lock.
- A `Capsule` collider is tested against a static `Octree` built from the
  walkable GLB meshes. Gravity and collision response run in the animation loop.
- The north entrance and partition doorway gaps are created only in the export
  copy. The source Blender model remains unchanged.
- No server, account system, database, external runtime asset host, or paid
  service is needed.

## Deployment

`.github/workflows/virtual-sanssouci-pages.yml` runs type-checking, a
production build, and a Chromium browser smoke test on pull requests and pushes
to `main`. It builds one Pages artifact with the project landing page at its
root and the Vite viewer under `SchlossSanssouci/`. Successful pushes to
`main` deploy automatically; pull requests only run checks. Manual workflow
runs deploy only when `deploy` is explicitly set to `true`. Repository Pages
settings must select GitHub Actions as the source.
