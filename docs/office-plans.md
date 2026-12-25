# Northwest Mall management office drawings

[Both sheets (PDF)](../plans/Northwest-Office-Plans.pdf) · [Multiplex cable and HVAC](../plans/Northwest-Multiplex.svg) · [Mall shop leasing plan](../plans/Northwest-Leasing.svg) · [Equipment coordinates](../plans/survey/office-hvac.csv)

These two undated sheets appear in the local clip `references/refclips/plans found in office.mp4`. The floor plans share the 960 × 540 ft extent and millimetre registration of Northwest-Plan.svg. The sheet numbers, headings, scale bars, equipment IDs and color coding are editorial. Use the SVG layers to separate the architectural trace from the marks on the paper.

## Reading the sheets

**01 · Multiplex.** The handwritten key at 00:05.95 identifies a heavy line as multiplex cable, a shaded bar as an E.C.S. module and a small rectangle as an H.V.A.C. unit. The grid and device marks are best seen around 00:06.60. The outline ovals have no clear legend entry. Their interiors and the faint original device numbers are omitted. The grid is regularized. Cable junctions and obscured runs are approximate. This is a historical reference, unsuitable for servicing equipment.

**02 · Leasing.** The views around 00:19–00:20 show the lease lines, frontages and tenant names. The inset at 00:32 is partly torn and has been redrawn schematically. The schedule around 00:36.65 gives 207,969 square feet of mall shops plus 557,872 square feet of anchors. The four anchor areas sum with the shops to the printed 765,841 square feet. Ochre entries are selected handwritten marks. Their purpose is unknown.

The video does not show every edge of the sheets in focus. Both drawings use the existing wall survey as a registration scaffold with changes for visible older subdivisions, including 706–718. Unseen walls may therefore reflect a different lease period. The plans preserve differences such as the 9,977-square-foot bay east of Office Max on sheet 01 and the 5,977 and 4,000 split on sheet 02. Treat smaller tenant names, figures and handwritten codes as provisional. The page borders, blank schedules, illegible marginal text and concealed portions have not been reproduced.

## Roof comparison

The [CSV](../plans/survey/office-hvac.csv) gives centers of 54 candidate rectangular marks in the 1920 × 1080 source, the mall plan and true-north world space. H01–H54 are lookup keys. The symbol axis describes the drawing only. Seven less distinct marks are flagged as tentative. No casing dimensions, roof elevations or equipment orientations are implied.

The warp interpolates between 21 columns using local vertical landmarks to compensate for the folded sheet. Plan +X points toward Foley’s and +Y toward A. The world coordinates apply the 39.82° clockwise site rotation once. Decimal places retain the calculation for registration and do not imply survey accuracy.

The local comparison at `references/refclips/Roof-comparison.html` projects these same coordinates onto the April 2026 Noah Stakes flight (tUyGP7hdbCM) at 02:29 and 02:36. Each view uses its own flat-roof homography fit to building corners, raised roof edges and skylights. At 02:36, H17 projects beside the circular skylight and H18–H19 near a pair of cabinets on the roof seam toward A. The latter pair's projected centers are approximately (1075, 295) and (1059, 315) on a 1350-pixel-wide frame. Candidate equipment bases near (1075, 306) and (1051, 321) are about 7–8 plan feet away under that fit. H48 projects near the vault end at 02:29 and H53 over apparently bare roof. Those are reasons to check additional views before placing geometry.

This is a visual consistency check. The two drone frames are from one flight. Their perspective, elevation differences, elapsed time, removal of equipment and distortion of the paper prevent one-to-one identification. No Blender objects have been moved.

## Reproduction

Run `python3 scripts/office_plans.py` with Pillow, Arial, librsvg and Poppler. Set PLAN_FONT to the Arial TTF path outside macOS. It produces the SVGs and survey CSV, individual vector PDFs and the two-page `plans/Northwest-Office-Plans.pdf` at 48 × 27 inches (1:240 at full size). The three PDF editions are included here. The drone comparison and its helper script stay with the private footage.
