# TAS frontend bundle performance

## Current strategy

- The intelligence scene is loaded with React `lazy()` and `Suspense`; keep the scene out of the dashboard's initial component path.
- Vite 8 uses Rolldown. The build config uses `build.rolldownOptions.output.codeSplitting` to create vendor groups for React, Three.js / React Three Fiber, charting, and UI dependencies.
- CSS code splitting remains enabled so styles used by asynchronous chunks can load with those chunks.
- Bundle-size warnings are intentionally retained. Do not hide a large chunk by increasing the warning threshold.

## Latest CI build sample

Measured from GitHub Actions run [49306476946](https://github.com/nish6342292-blip/TAS-Trustworthy-Autonomous-Systems/actions/runs/49306476946), commit `205a936eed4ff44c12fd1da5fc256c3f9fec72da`:

| Emitted file | Minified | Gzip |
| --- | ---: | ---: |
| `index-*.js` | 35.29 kB | 11.57 kB |
| `react-vendor-*.js` | 218.22 kB | 68.14 kB |
| `IntelligenceScene-*.js` | 2.39 kB | 0.95 kB |
| `three-vendor-*.js` | 917.43 kB | 242.20 kB |
| `index-*.css` | 7.98 kB | 2.55 kB |
| `sha256.worker-*.js` | 0.34 kB | not reported |

The build succeeded, but Vite still warns that the Three.js vendor chunk exceeds 500 kB minified. The split makes the 3D scene a separate lazy-loaded path, but the 3D dependency payload is still substantial. These emitted sizes alone do not prove which assets are downloaded on first paint; confirm the network waterfall in a browser.

## Validate locally

From Windows PowerShell:

```powershell
Set-Location T:\frontend
npm.cmd ci
npm.cmd run build
npm.cmd run preview -- --host 127.0.0.1
```

Open the preview URL printed by Vite. Check the dashboard first, then open the 3D scene and inspect the browser Network panel. Confirm the Three.js chunk is requested only when the scene is needed, and check that WebGL fallback works.

## Follow-up optimization

1. Inspect the production Network waterfall and long tasks on a low-end integrated-GPU laptop and a mobile viewport.
2. Profile the Three.js dependency graph before splitting it into more chunks; extra chunks can create extra requests and dependency waterfalls.
3. Avoid unused Drei helpers or full chart imports.
4. Reduce scene geometry, material count, texture dimensions, and render-loop work only when profiling identifies them as bottlenecks.
5. Verify WebGL resource cleanup when the scene unmounts.

## Honest status

The Vite configuration, ESLint check, and CI production build pass. GitHub Actions reports 55 backend tests passed (one upstream Starlette/httpx deprecation warning) and the frontend lint/build steps succeeded. The remaining 917.43 kB minified Three.js vendor chunk is a known warning, not a fixed issue. The SHA-256 worker cleanup now resolves pending jobs if the worker errors or the component unmounts. Local browser smoke testing and a measured before/after comparison are still required before claiming a runtime or bundle-size improvement.
