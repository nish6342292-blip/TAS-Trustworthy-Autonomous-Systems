# TAS frontend bundle performance

## Current strategy

- The intelligence scene is already loaded with React `lazy()` and `Suspense`; keep the scene out of the initial dashboard path.
- Vite 8 uses Rolldown. The build config uses `build.rolldownOptions.output.codeSplitting` to isolate React, Three.js / React Three Fiber, charting, and UI animation/icon dependencies.
- CSS code splitting remains enabled so styles used by asynchronous chunks can load with those chunks.
- The configuration does not raise or suppress bundle-size warnings.

## Validate locally

From Windows PowerShell:

```powershell
Set-Location T:\frontend
npm.cmd run build
```

Record the emitted chunk names and their minified / gzip sizes. Compare the initial entry chunks separately from the deferred 3D scene and vendor chunks. A successful build alone does not prove a performance improvement; compare before/after output and test the first dashboard render plus opening the 3D scene.

## Follow-up optimization

1. Use the emitted build report to identify the largest remaining modules.
2. Avoid importing unused Drei helpers or full chart modules.
3. Reduce scene geometry, material count, texture dimensions, and render-loop work based on profiling.
4. Verify WebGL cleanup when the scene unmounts.
5. Test on a low-end integrated-GPU laptop and a mobile viewport.

## Honest status

This change introduces a Vite 8 / Rolldown chunking strategy. Its actual size and runtime impact must be measured with a local production build; no reduction percentage is claimed here.
