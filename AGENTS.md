# Repository guidance

- Keep each architecture project self-contained under its project folder.
- Preserve original `.blend` files. Generate runtime assets from a copy/in-memory
  scene; never save over a source model as part of an export.
- For Sanssouci, the source is
  `SchlossSanssouci/schloss_sanssouci.blend`. Regenerate the browser asset with
  Blender 5.3+ using the command in `SchlossSanssouci/README.md`.
- The web viewer is TypeScript + Three.js + Vite in
  `SchlossSanssouci/web/`. Run `npm ci`, `npm run typecheck`, and `npm run build`
  from that directory after application changes.
- Keep scene-specific dimensions, spawn points, and collision preparation in
  the Sanssouci asset pipeline; keep generic player and renderer behavior in
  `web/src/`.
- Do not commit credentials, private assets, `node_modules`, or build output.
- Do not push commits, publish the site, or trigger the Pages deployment unless
  the user explicitly approves. The workflow's `deploy` input defaults to false.
- These instructions apply to any coding agent; use the repository's existing
  scripts and document assumptions rather than relying on agent-specific tools.
