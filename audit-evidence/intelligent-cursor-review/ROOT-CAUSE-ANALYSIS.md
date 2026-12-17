# Cursor inconsistencies

At 07c673b the viewport painted a 45px radius with different peak alphas on each tone. A separate KPI pseudo-element, a polygon cutout, two blend modes and text rectangle checks changed the apparent brightness when moving within the same surface. A nested transparent control could obscure its actual surface. Navigation and card hover used independent styles.

Testing the replacement uncovered two more cases. A row in the Intelligence queue displaced its parent highlight, and Lucide-only matching omitted the five custom Overview SVGs. The final owner selection keeps the KPI border stable while resolving the nearest control icon independently. The Overview SVGs now have a dedicated class. See [Overview samples](overview-cursor.json) and [Intelligence samples](intelligence-cursor.json).
