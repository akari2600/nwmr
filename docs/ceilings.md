# Public concourse, court, and entrance passage ceilings

Ceiling elevations across Northwest Mall are not printed on the management-office leasing plan (`plans/Northwest-Office-Plans.pdf`). To reconstruct every public concourse, court, and entrance passage accurately — and open the matching roof steps, clerestories, and skylights to real daylight — ceiling heights were recovered by mathematical photogrammetry from the 216 March 2017 photographs published by Southern Retail (`docs/photo-review.md`, `plans/survey/photo-locations.csv`) constrained against the ground-level coordinates in `plans/survey/walls.csv` and `plans/survey/dimensions.csv`.

The full per-zone schedule lives in [plans/survey/ceilings.csv](../plans/survey/ceilings.csv).

## Photogrammetric methodology

1. **Camera optics & radial distortion calibration:**
   - 194 of the 216 reference photographs are `2048 × 1152` (or portrait `1152 × 2048`) captures from the same March 2017 16:9 smartphone camera (`28 mm` 35mm-equivalent wide-angle lens).
   - Straight peripheral architectural lines across 15 March 2017 frames were traced and fit to a single-parameter radial undistortion model normalized to half the long edge (`1024 px`), recovering `k1_undist = -0.0059` (reducing straightness RMS from `0.283 px` to `0.270 px`, corresponding to ~9 px radial correction in image corners).
   - Effective focal length was solved independently against the known Food Court Rotunda `17.0 ft` circular skylight rim and `39.875 ft` wall spacing (Photo 105, rim RMS `5.25 px`), cross-checked in Center Court (Photo 082) and Entrance D (`21.25 ft` corridor width yielding `7.07 ft` commercial door leaf height), converging on **`f = 1595 px`** on the `2048 px` long edge (`28.0 mm` 35mm-equivalent, `65.4°` HFOV).
2. **6-DoF pose recovery & 3D height projection:**
   - For each concourse zone, known ground-plan floor corners, column grid intersections, and `10.375 ft` storefront headers from `walls.csv` were matched in pixel coordinates after radial undistortion.
   - Nonlinear perspective-n-point (`scipy.optimize.least_squares`) solved camera position `C` and rotation `R` with fixed calibrated `(f, k1)` (plus free-`f` sensitivity bounds), then intersected undistorted camera rays through observed ceiling seams, bulkheads, clerestory sills/heads, and skylight openings with vertical architectural planes at their known `X` or `Y` plan coordinates.
   - Reprojection wireframe overlays verified pixel alignment across every zone before editing Blender geometry.

## Summary of reconstructed ceiling & roof zones

All elevations are measured in plan feet above finished mall floor (`Z = 0`), with `+X` toward Foley’s/Macy’s and `+Y` toward Entrance A.

| Zone | Plan extent (ft) | Ceiling finish & height | Daylight & roof treatment |
| --- | --- | --- | --- |
| **Food Court South Approach** | `X = -6.6..+7.6`, `Y = 55.2..99.78` | Recessed `11.00 ft` `2×2` acoustic tray (`10.36 ft` side margins) | Continuous warm mini-bulb chase turning vertically up the `Y = 99.78` Rotunda bulkhead to `16.00 ft` |
| **Food Court Rotunda** | `X = -20..+21`, `Y = 99.78..139.375` | Smooth plaster at `16.25 ft` (preserved) | `17.0 ft` circular skylight (12-sector glazing peak `25.0 ft`); vertical mini-bulb chases added on both north and south bulkheads |
| **Entrance A Passage** | `X = -6.6..+7.6`, `Y = 139.375..233.625` | Recessed **`11.90 ft` smooth painted plaster** tray (`10.46 ft` side margins) | Continuous mini-bulb chases along stepped tray edges; central Entrance A transom opened to `11.90 ft` so the exterior gabled canopy reads cleanly from inside |
| **West Court 2 (Court No. 2)** | `X = -160..-80`, `Y = -4..+34` nave | Smooth painted plaster at **`20.25 ft`** (`10.41 ft` `2×2` acoustic side aisles) | 4 × 20 ft colonnade bays aligned to Center Court (`Y = -5, +35`), **north & south clerestory window banks (`Z = 15.50..19.30 ft`)** opening onto recessed `14.8 ft` exterior light pockets, sage-green pendant lattice (`18.50 ft`) with drop globes (`16.00 ft`), column uplight sconces, and west bulkhead "North Wing" sign |
| **West Gallery** | `X = -349.5..-189.25`, `Y = -15.375..+15.25` | **Smooth painted gypsum** at **`14.25 ft`** (no acoustic grid) | Two splayed drywall skylight shafts (`X = -324..-302` & `-264..-240`, `Y = -4..+4`) rising cleanly through open roof cuts in `Lower deck` and `West • arcade roof` to open-curb arched glazed strip skylights (`Z = 25.60..27.67 ft`) |
| **West Court 4** | `X = -400.75..-349.5`, `Y = -26.625..+27.125` | Smooth painted plaster at **`18.00 ft`** with 4-sided recessed indirect perimeter light cove (`15.75 ft` lip) | Centered splayed 2-panel skylight shaft (`X = -384..-368, Y = -4..+12`) tapering to an open `10 × 10 ft` divided glazed ridge skylight (`Z = 25.65..27.75 ft`) |
| **Entrance D Corridor** | `X = -400.75..-379.5`, `Y = 27.125..180.38` | `2×2` acoustic tile at **`10.60 ft`** with centerline `2×4` troffers | Quarry-brick corridor floor, buff-brick west piers aligned to JCPenney's `21.75 ft` arch rhythm, red service door, and recessed dark-bronze glass Entrance D portal (`W282`, `Y = 174.125`) opening through the north exterior perimeter wall |
| **Entrance C (Court No. 3)** | `X = -189.125..-169.625`, `Y = -161.045..-15.875` | 3-zone stepped ceiling: **`11.00 ft`** smooth plaster south → **`17.00 ft`** smooth plaster high hall (`Y = -112..-50.6`) → `10.41 ft` `2×2` north junction | **East-side sloped lean-to clerestory skylight** (`X = -169.625..-162.5, Z = 17.00 → 11.00 ft`) opening to the sky via a recessed `11.0 ft` east roof pocket |
| **East Court 6 (Court No. 6)** | `X = 110.0..160.5`, `Y = -15.375..+29.75` | Smooth painted plaster at **`16.25 ft`** with two-tier stepped end bulkheads (`10.37 → 12.60 → 16.25 ft`) | Repositioned hollow `East • cross court` roof (`X = 108..162`) with **twin north (`Y = 23.6..29.2`) and south (`X = 121.5..159, Y = -14.8..-9.2`) splayed strip skylight shafts** opening to arched roof glazing (`Z = 25.00..27.07 ft`), plus sage-green pendant lattice (`14.80 ft`) and drop globes (`12.60 ft`) |
| **Entrance B Corridor** | `X = 250.125..270.25`, `Y = -179.125..-17.625` | 3-zone stepped ceiling: **`10.70 ft`** `2×2` south → **`14.00 ft`** smooth plaster raised middle bay (`Y = -114.6..-65.9`) with warm-rose upper bulkheads → **`10.35 ft`** `2×2` north with white transverse beam | Clears Entrance B `10.624 ft` glass top; removed unverified exterior strip skylight over Entrance B |
| **Macy's Arcade (Court No. 7)** | `X = 242..401`, `Y = -17.98..+15.89` | Preserved `32.20 ft` barrel vault (544 panes) & `10.37 ft` `2×2` acoustic side aisles | Added terracotta triangular column bracket uplight sconces, sage upper fascia pilasters, louvered return grilles, and the iconic round white Roman-numeral **Macy's Arcade Clock** on the west arched gable centered at the barrel vault's curvature origin (`X = 242.30, Y = -1.0, Z = 25.20 ft`) |

## Verification & scripts

- Core geometry is generated parametrically by [`scripts/mall/ceilings.py`](../scripts/mall/ceilings.py), [`scripts/mall/passages.py`](../scripts/mall/passages.py), [`scripts/mall/rotunda.py`](../scripts/mall/rotunda.py), [`scripts/mall/structure.py`](../scripts/mall/structure.py), [`scripts/exterior.py`](../scripts/exterior.py), and [`scripts/court/build.py`](../scripts/court/build.py), surviving full `python3 scripts/rebuild.py`.
- [`scripts/mall/verify.py`](../scripts/mall/verify.py) ray-casts 19 upward ceiling/skylight probes plus the West Court 2 clerestory glazing check alongside all existing camera, clearance, seating, and archive checks.
- All new skylight and clerestory panes share the `GLASS` material so Cycles thin-sheet Fresnel optics (`scripts/mall/optics.py`) and Three.js walkthrough transparent shadow pass (`walkthrough/scripts/export_glb.py`, `walkthrough/src/materials.ts`) let direct sunlight pass cleanly into every hall.
