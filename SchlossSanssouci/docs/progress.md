# Virtual Sanssouci progress

## Implemented

- Inspected the original Blender 5.3.1 file using `bpy`: 531 scene objects,
  512 meshes, 17 materials, metric units at scale 1, no animation actions, and
  no material image-texture nodes.
- Added a reproducible Blender export script. It reports scene bounds,
  materials, texture references, missing images, unsupported shader nodes,
  and validates the resulting GLB header and scene.
- Added a non-destructive runtime preparation pass that creates a north entry
  plus Marble Hall side passages and openings in interior partitions; it never
  saves the source `.blend`.
- Added the Three.js/Vite/TypeScript viewer with GLB loading progress/error
  states, pointer lock, WASD movement, gravity, capsule/Octree collision, and
  reset controls.
- Corrected left/right strafing and added jump, sprint, and held-to-crawl
  controls (C).
- Added Chrome's Keyboard Lock API to capture browser shortcuts during the
  simulation, with Escape to exit and a fallback notice where unsupported.
- Added one Pages artifact with a project landing page and the Sanssouci viewer
  at `/EternalSunshine/SchlossSanssouci/`.
- Added CI on pull requests and pushes to `main`, including TypeScript checks,
  production build, and Playwright coverage for GLB loading, strafing, sprint,
  jump, and crawl.
- Configured successful pushes to `main` to deploy the Pages artifact; pull
  requests do not publish.
- Added shared repository instructions and architecture/progress docs.

## Validation status

- Original Blender scene inspected in Blender 5.3.1; the source `.blend`
  remains unchanged.
- Exported and validated a 1.42 MB GLB 2.0 asset with no external image
  dependencies.
- `npm run build` passed TypeScript checking and the Vite production build.
  Vite reports the expected large Three.js bundle (~630 kB minified).
- Browser tests verified GLB loading (HTTP 200), movement through the north
  entrance, and passage from the Marble Hall into an adjacent room through the
  new openings. The production preview loaded without console errors or failed
  requests.
- The new Playwright smoke test passed locally against the production preview.
- The viewer and source assets are pushed to the existing public repository.
- The combined Pages site was deployed successfully, and the public viewer and
  GLB asset were verified in the browser.

## Known limitations

- Source architecture is an approximate massing model, not measured geometry.
- Export-only openings make the north entrance, Marble Hall side passages, and
  selected room partitions traversable. Their locations are functional
  approximations, not historically verified doorways; they do not add stairs,
  furnishings, or detailed wall openings.
- Service-wing interiors and roof/interior transitions need future modeling.
- Collision is mesh-based, so verify all room transitions in the browser as the
  source geometry evolves.
