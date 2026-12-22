# Northwest Mall · The north concourse
## An operating interior reconstructed from several dates

Open **model/Northwest Mall.blend**. The default camera looks through the dining room toward Entrance A. The dark end in the later panning video corresponds to a boarded exterior entrance. Here the glazing is back in place. The ceiling, service roof and upper curb all have a real opening to the sky.

This file combines a trace of the management-office plan, the scaled Northwest-Vector drawings, the court and exterior studies, and the supplied interior and exterior references. It is a reconstruction. Detail is strongest at the three doors, the dining room, the stage and the skylights. The rest of the mall is a wall and storefront blockout. The model combines closing-era evidence with older leasing lines and later views of the building.

### Inspect the model

Use Blender’s scene selector near the upper right. Each numbered scene from 01 onward has a fixed camera. Use Numpad 0 for Camera View. Switch to Rendered shading to see through glass and inspect the light. Solid mode shows material colors and can make the glazing look opaque.

| Scenes | Subject |
|---|---|
| 01–04 | Dining room, matching pan, stage approach and view from inside A |
| 05–07 | Entrance photographs A and C, then B in Final Hour |
| 08–13 | Sign, directory, threshold and street views |
| 14–17 | Both sides of the dining room and the two sightlines along the passage |
| 18–20 | Palais Royal, center court and the two central roof structures |
| 21–22 | Two additional pan angles used to test the circular opening |
| 23–25 | Drone views of A and the two roof lights |
| 26–28 | Where C and B meet the main gallery and the view down the east arcade |
| 29 | Horizontal cut through the occupied floor. A is at right and Palais Royal at left. |
| 30 | Mall floor with A at top, C at lower left and B at lower right |

The two plans look down from 6.52 ft. Their near plane hides upper construction without deleting it. Fifteen cameras match measured views. Scene 00 includes the original center court camera track, survey positions and plan curves. Source frames, photographs, original recordings and scans are excluded. The 30 inspection scenes are static.

All scenes share the model. A contains the developed center court, B contains the surrounding shell and roofs, G contains the plan walls and 96 unit floors, H contains the food court, I contains the three entrances, J contains the extended galleries and K contains the new cameras. In I, expand A and turn off “Pavement and planting” to hide the illustrative landscaping. Each door has a pivot Empty. Rotate the pivot about its local Z axis. B’s two open leaves reproduce the recorded view.

### Dimensions and evidence

One Blender unit equals one foot. The origin and axes are shared with the exterior and center court. Positive X points to Foley’s and positive Y toward Entrance A. North and east here follow the plan convention. Elevations are above the interior finished floor.

| Feature | Adopted dimensions in feet |
|---|---|
| Short Palais Royal lease frontage | 80 at Y = −25 |
| Food court entry at marquee | 19.75 between lease lines at Y = 54.25 |
| Center vault over stage | 40 × 40, glass spring 25.75, crown 45.75 |
| Dining room | About 40 × 40 at X = 0.5 and Y = 119.625 |
| Circular ceiling opening | Diameter 17, ceiling 16.25 |
| Upper curb and glass | Twelve sides, 17.6 across flats, about 18.22 across corners |
| Roof under the circular light | 44 × 45.5, top 20.5, glass edge 21.25, peak 25 |
| Service roof and north parapet | About 16 and 20 respectively |
| Door line at A | X = 0.5, Y = 233.625, 11.5 between paired door jamb axes |
| A sign masts and front gable | 28.5 and 32 out from glass. Sign apex about 28.4 high. |
| C southwest | X = −179.375, Y ≈ −161.045, cladding recess 2.68 |
| B southeast | X = 260.5, Y = −179.125, recess about 6.37, directory 12.55 inside |

**The circular rim and the rooftop curb are different measurements.** The interior shows a shallow flaring light well, a continuous ring of miniature lamps, recessed downlights and radial members with a crossbar. The overhead clip resolves the twelve outer facets. A flat side faces A. All three skylights use a neutral, two-sided glass material. The AGE control adjusts reflection roughness. Aging, glare, boarding and vandalism in late footage have not been painted onto the glass.

The 80 ft frontage and adjoining SVG lease lines set the scale. In Final Hour the center vault fits a 40.5 ft width, 39.6 ft length and about 20.6 ft rise before rounding. At 04:50 the median offset of 24 held-out rib marks falls from 45.0 to 6.5 pixels with the revised height. The camera still depends on the same recording. Assumptions about the cornice can shift the implied crown between roughly 44.5 and 47.2 ft.

In the montage, 44 rim picks at 17.4, 18.0 and 18.6 s give a free diameter of 16.71 ft and ceiling of 15.98 ft. The fitted center is about 0.93 ft farther toward A than the plan-centered model. Two extra angles at 16.7 and 19.0 s use lower-wall details to estimate rotation, assuming the adjacent viewpoint. Their 26 rim marks are separate from the fit. The adopted opening gives median offsets of 5.6 and 3.7 pixels on the 576 × 1,024 source. Extending the old 22 ft curb down to the same ceiling gives 55.1 and 49.0 pixels.

The north solve uses the A photograph and 11 drone views at separate focal lengths. The court spring, span and plan are constraints, so agreement on the large vault is partly shared. Repeating the fit with changed frame sets and priors puts the outer flats at 17.46–17.80 ft, the small peak at 24.15–25.63 ft and the canopy depth at 31.21–32.33 ft. These are ranges across model assumptions. Image residuals are measured in pixels and cannot establish survey accuracy.

### What remains interpretive

The three entrance assemblies replace the door placeholders and the food court end wall. The initial roof plinth and solid ceiling have also been replaced. C relies mostly on one oblique photograph. B uses 86 registered views of the final walk. The arched directory has a miniature plan. Printed notice lines and map labels are schematic. Older unit labels describe lease positions and may differ from the last occupants.

Lamp spacing, small trim, roof plant, glass in the central band of A’s canopy, unobserved stall faces, pavement, planting, wall thicknesses, furniture positions and lighting are estimated. The model leaves the two department store interiors and other tenant fit-outs largely undescribed. The former boarding at A explains the darkness of the footage. The restored sightline preserves the actual route. No new animation was created.

### Checks and source files

The main A strip runs from Y = 233.21 to Y = 33.60. It is 6 ft wide in the test. The center post or the closed glass is the first surface when looking back along the clear aisle. A 3 ft route passes the directory at B. The C strip is 6 ft wide inside the glass. Two additional 4 ft tests swing one pair of A and C doors open in memory. All tests examine actual geometry from 0.10 to 6.67 ft above the floor. They check the reconstruction only. Floor continuity was sampled separately. Each width describes a tested strip. Original maximum clearances remain unknown.

See **plans/Interior-overlay.svg** for the stage, seating, roof edges and door pivots. It uses the same 292608 × 164592 mm page as the plan. The numeric records in **plans/survey/** include the original wall and integration schedules. The A rows in apertures.csv describe the early single-photo fit. Use north-observations.csv and north-dimensions.csv for the joint solution.

The additional roof check uses three further views from the same north flight. Camera fits use only the surrounding roof edges and the larger vault. The eight near-side joints per image are reserved for testing the smaller skylight against those camera fits. See roof-checks.json.
