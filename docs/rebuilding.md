# Rebuilding Northwest Mall

Use the repository root as the working directory. Blender supplies NumPy. The coordinating script uses the Python standard library. Check that `git lfs ls-files` shows an asterisk next to both models. A small text file beginning with `version https://git-lfs.github.com` is a pointer. Run `git lfs pull` to get the actual models.

## Choose a starting point

- For manual editing, open `model/Northwest Mall.blend`. It has local meshes, materials and lights. No source recording or external texture is needed.
- For a scripted reconstruction, run `python3 scripts/rebuild.py`. This recreates the intermediate studies and verifies the result under `exports/`. Repeating the build replaces those generated files. Use `./walkthrough/rebuild.sh "exports/Northwest Mall.blend"` to inspect that result before promoting it to the master.
- For a geometry check on the current master, run `python3 scripts/rebuild.py --verify`. The checks cover roof openings, doors, floor continuity, furniture, scale, camera projections and the absence of source media. The historical camera track in scene 00 has a fixed reference fingerprint.
- To regenerate the three original SVG drawings from the numeric trace and mapping, run `python3 scripts/trace.py`. Compare the drawings in `exports/` with the tracked drawings in `plans/`. The Blender build reads `plans/Northwest-Walls.svg` and `plans/Northwest-Units.svg`.

## What the scripts use

The exterior shell is built in `scripts/exterior.py`. The script in `scripts/court/build.py` forms the central vault, the platform and the surrounding interior. The wall study and the integrated scenes use `scripts/mall/`. The integration step appends the six revised Palais Royal objects from `model/Palais Royal.blend`. This is an object library for Blender’s Append command. Open the main model for a complete scene.

The geometry scripts use system fonts for some lettering when available and Blender’s built-in font otherwise. Rebuilding on another platform can change the lettering. The published master includes the baked signs. Keep geometric edits in the scripts or in the component library if they should survive regeneration. Compare direct edits to the master before replacing it.

The floor-plan page measures 292608 × 164592 mm. At default Blender SVG import scale, translate the page by approximately (−146.304, −73.152, 0) metres to put the survey origin at zero. The scripts read the coordinates directly and convert them to feet. The separate [interior overlay](../plans/Interior-overlay.svg) shows the current door pivots, seats, roof edges and stage.

The [measurement directory](../plans/survey/) includes the six printed spans in `dimensions.csv`, the projection in `mapping.json`, the original traced segments in `walls.csv` and their roles in `integration.csv`. Recovered poses and selected pixel coordinates allow measurement comparisons without distributing the source clips. The original camera estimation from the recordings is outside the public build.

## Before publishing changes

Review `git status` and `git diff --cached --stat`. Check each Blender file for packed or linked media. Git ignore patterns cannot inspect a binary file. The main model check rejects images, sound, clips, sequencer strips and linked libraries. Keep raw data, local environment files, web bundles and generated models out of commits.

The repository uses a root allowlist. Put new public files in an existing tracked directory or deliberately extend `.gitignore` when adding a new top-level folder.
