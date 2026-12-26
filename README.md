# Northwest Mall Revisited

An architectural reconstruction of Northwest Mall in Houston, Texas. Explore the concourses in a [Three.js walkthrough](walkthrough/) or open the [editable Blender model](model/Northwest%20Mall.blend).

The model combines a traced leasing plan with measurements recovered from interior and aerial footage. The center court, the food court and entrances A, B and C have the most detail. Many tenant interiors are still blockouts. The [field notes](docs/field-notes.md) explain where the evidence ends and the estimates begin.

[![Vector floor plan of Northwest Mall, with JCPenney at the west end and Foley’s at the east end](plans/Northwest-Plan.svg)](plans/Northwest-Plan.svg)

The [tenant history](plans/directories/) includes numbered maps and searchable listings from the 17 May 2016 management office printout and the 10 March 2017 directory photograph.

## Explore

Install Git LFS and Blender 5.3. The walkthrough also needs Node.js and npm. The reference build used Blender 5.3.1 and Node.js 24 on macOS.

```sh
git lfs install
git clone https://github.com/akari2600/nwmr.git
cd nwmr
git lfs pull
```

**In Blender**, open `model/Northwest Mall.blend`. Scene 01 starts in the food court. Scenes 05–07 show the three entrances and scenes 29–30 cut through the concourses. One Blender unit is one foot. Positive X points toward Foley’s and positive Y toward Entrance A.

**In a browser**, run these commands from the repository root in Bash.

```sh
./walkthrough/rebuild.sh
npm --prefix walkthrough run dev
```

Open the local URL printed by Vite. Press **3** to visit the food court, **F** to switch between walking and flying, and **?** for controls. See [walkthrough setup](walkthrough/README.md) for more options.

## Reconstruct

The checked-in model is ready to use. To build a separate copy from the [scaled drawings](plans/), measurements and hand-edited Palais Royal components, run the following with Python 3.

```sh
python3 scripts/rebuild.py
```

The build creates the exterior, center court and walls in `exports/`, assembles `exports/Northwest Mall.blend` and reopens it for verification. It leaves `model/` untouched. Set `BLENDER` to the executable path if Blender is outside your PATH and the standard macOS app location.

| Path | What lives here |
| --- | --- |
| [model/](model/) | The complete Blender project and the six-mesh Palais Royal library, both in Git LFS |
| [plans/](plans/) | Vector drawings, calibrated measurements, camera poses and wall schedules |
| [scripts/](scripts/) | Blender assembly, tracing, inspection and validation |
| [walkthrough/](walkthrough/) | Three.js source, Blender exporter and locked npm dependencies |
| [vrchat/](vrchat/) | Reserved for the planned Unity world |
| [docs/](docs/) | [Model guide](docs/field-notes.md), [concourse ceilings](docs/ceilings.md), [court measurements](docs/court.md), [wall study](docs/walls.md) and [build notes](docs/rebuilding.md) |

## Source material

The public project contains derived geometry and measurements. Original photographs, recordings, scans, video frames, music and credentials stay local. Keep any additional source material in the ignored `references/` directory. Generated exports and web bundles are also ignored. Run `python3 scripts/rebuild.py --verify` before publishing a revised master.
