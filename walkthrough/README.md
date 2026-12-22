# Northwest Mall Revisited · Walkthrough

Explore the Blender reconstruction in Three.js. Use a browser with WebGL 2. The build was tested with Node.js 24, npm, Bash and Blender 5.3.1.

## Run locally

From the repository root, pull the Git LFS files and build the walkthrough.

```sh
git lfs pull
./walkthrough/rebuild.sh
npm --prefix walkthrough run dev
```

The script uses `model/Northwest Mall.blend`. Set `BLENDER` to the executable path if needed. The exporter runs in a separate Blender process, converts survey feet to metres, bakes visible geometry and writes the Draco-compressed model, light data, material ramps and manifest to `walkthrough/public/models/`. The first build installs the locked dependencies with `npm ci`. Vite copies its Draco decoder from Three.js. The production bundle goes into `walkthrough/dist/`.

Use a different model by passing an absolute path or a path from the repository root.

```sh
./walkthrough/rebuild.sh "exports/Northwest Mall.blend"
```

From inside `walkthrough/`, `npm run export-model` exports geometry only. `npm run rebuild` runs the full export and production build. For TypeScript or CSS edits after a successful export, `npm run dev` is sufficient.

## Controls

| Key | Action |
| --- | --- |
| Click, Esc | Capture or release the pointer |
| WASD or arrows, Shift | Move and sprint |
| F | Switch between walking and free flight |
| Space, C or Ctrl | Jump or ascend, crouch or descend |
| 1–8 | Jump to an inspection view |
| P, [ and ] | Pause the day cycle or step the time |
| H, ? | Toggle the interface or open help |

The public build runs silently. To use local audio, place your own `disciples-loop.mp3` in the repository root and rebuild. With audio present, M toggles mute. Check the contents of the generated bundle before distributing it.

## Optional deployment

The deployment helper requires a separately configured Cloudflare CLI, an account you control and local credentials. Review `cloudflare.config.ts` and `deploy.sh` before use. `npm run deploy` builds and deploys the current assets. `npm run release` exports the model first. Neither runs during local setup. Keep credentials out of Git.
