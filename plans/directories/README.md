# Northwest Mall tenant history

[17 May 2016 · Management office map](2016-05-17.svg) · [Tenant records](2016-05-17.csv) · [Handwritten changes](2016-05-17-annotations.csv)

[10 March 2017 · Directory map](2017-03-10.svg) · [Tenant records](2017-03-10.csv)

![Directory with numbered storefronts, kiosks and tenant index](2017-03-10.svg)

Read the letter as the coloured zone and the number as the position within it. For example, Foot Locker appears at H-38, across the aisle from zone A. Entrance letters identify doors separately. The drawing follows the photographed sign and shows approximate positions. Its codes are independent of the lease IDs in [Northwest-Units.svg](../Northwest-Units.svg). An unlisted number does not establish vacancy.

## The management office copy

![May 2016 directory rotated to match the 2017 sign](2016-05-17.svg)

The printout puts entrance B on the right. The drawing above rotates the plan 180° so entrances A–D, kiosks K90–K93 and the numbered storefronts line up with the 2017 sign. The management office symbol falls in F beside Palais Royal.

The 49 listings follow the artwork on p01. The alphabetical list has two red edits that agree with that artwork. Dreyer’s Ice Cream at A-8 is crossed out on p04 and absent from the artwork. A handwritten note on p06 adds Bundt Cake-A-Holic at D-79, which appears on the artwork and on the 2017 sign. The [annotation records](2016-05-17-annotations.csv) preserve both names. The date identifies the printout. The edits themselves are undated.

### Comparing the two directories

All 49 names recur after normalizing punctuation and spacing. These four codes differ between transcriptions. The 2017 photograph is less legible, so the differences alone cannot establish moves.

| Tenant | May 2016 | March 2017 reading |
| --- | --- | --- |
| Express Children's Theatre | A-16 | A-18 |
| Post Oak Club | E-55 | E-60 (tentative) |
| NWX Railroad Club | E-62 | F-52 (tentative) |
| Southern Apache Museum | G-49 | G-41 (tentative) |

The 2016 list assigns **G-49** to both Deportes Rodriguez (p04) and Southern Apache Museum (p05). Both entries are retained. Whether they shared space or the directory contained an error remains unresolved.

## Reading the records

Each row records one listing at one location on the directory artwork or sign. Repeated listings share a row with semicolon-separated categories. Capitalization is normalized. The observed_at field uses the printed date or the photograph timestamp at the available precision. A listing alone cannot establish occupancy, opening or closing dates.

- **printed** means the directory code was legible.
- **tentative** marks a best reading of a faint code, shown with a question mark on the map. Verify these before assigning geometry.
- **map_label** means the sign named the space directly. The code is blank and the notes describe its position.

For another period, add a dated CSV with the same columns and document its source here. Keep earlier observations intact. Compare codes across dates only after checking that the maps use the same numbering. Record any lease-unit matches separately with supporting evidence.

## Sources

**mgmt-20160517** · Alex Lindsey recovered this directory from Northwest Mall’s former management office. The six local photographs are in `references/directories/20160517-mgmt-office-salvage/`. The Creative Mall Graphics print footers read 5/17/2016. The recovery and photography dates are unknown. [SHA-256 checksums](2016-05-17.sha256) identify the local originals.

- **p01** shows the complete artwork marked 05/16. **p02–p03** enlarge the map. The telephones legend entry is circled on p02.
- **p04–p06** contain the three alphabetical tenant pages. Each CSV note points to the relevant page. Two unnamed rows at the top of p04 (Services without a code and Food at D-82) are excluded from the tenant count. Cocina Jarritos has its own named D-82 entry.

**southernretail-002** · Southern Retail, final days of Northwest Mall, local file `southernretail-finaldays-photos/002_20170310_193439.jpg`. The filename supplies 2017-03-10 at 19:34:39, with no timezone specified. The original stays local.

SHA-256 `8c3570e900e6e13d62e75aa427200cfd055519d5abd8589be842e3043a70ea47`
