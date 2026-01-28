When a coordinate falls outside all polygons (often due to GPS jitter or coastal reclamation), a "Nearest Neighbor" search is the best fallback.

Instead of checking every polygon, we use the R-tree to find the closest candidate. GeoPandas provides a specialized function for this called `sjoin_nearest`.

---

## Technical Strategy: Nearest Neighbor Search

The most efficient approach follows a two-step logic:

1. **Strict Join:** Try to find the exact Barangay the point is "within."
2. **Fallback Join:** For the "null" results, find the closest polygon boundary.

### The Implementation Script

This script uses `sjoin_nearest`. **Crucial Note:** To calculate "distance" accurately, we must temporarily project the data from degrees (WGS84) to meters (UTM). For the Philippines, **EPSG:3123** or **EPSG:32651** are standard.

```python
import geopandas as gpd
import pandas as pd
from shapely.geometry import Point

def geocode_with_fallback(points_df, brgy_gdf):
    # 1. Prepare Points
    geometry = [Point(xy) for xy in zip(points_df['lon'], points_df['lat'])]
    points_gdf = gpd.GeoDataFrame(points_df, geometry=geometry, crs="EPSG:4326")

    # 2. First Pass: Strict 'Within' join
    # This is fast and handles 95% of cases
    result_gdf = gpd.sjoin(points_gdf, brgy_gdf, how="left", predicate="within")

    # 3. Identify missed points (NaN psgc_codes)
    missed = result_gdf[result_gdf['index_right'].isna()].copy()
    
    if not missed.empty:
        # Remove the empty columns from the first join
        missed = missed.drop(columns=brgy_gdf.columns.intersection(missed.columns))
        missed = missed.drop(columns=['index_right'])

        # 4. Fallback: Nearest Neighbor
        # We project to a Meter-based CRS for accurate distance calculation
        # EPSG:32651 is UTM Zone 51N (covers most of the PH)
        brgy_projected = brgy_gdf.to_crs("EPSG:32651")
        missed_projected = missed.to_crs("EPSG:32651")

        nearest_match = gpd.sjoin_nearest(
            missed_projected, 
            brgy_projected, 
            how="left", 
            max_distance=1000, # Optional: limit search to 1km
            distance_col="dist_to_border"
        )

        # 5. Merge results back
        # Convert back to 4326 if needed or just keep data
        final_results = pd.concat([
            result_gdf[result_gdf['index_right'].notna()],
            nearest_match
        ])
        return final_results
    
    return result_gdf

```

---

## Why this is more efficient than a loop

### 1. The Haversine Problem

If you were to loop through 42,011 barangays calculating the distance for every "missed" point, the complexity would be  where  is your missed points. For 1,000 missed points, that’s 42 million distance calculations.

### 2. The R-tree `sjoin_nearest` advantage

The R-tree index allows GeoPandas to:

* Identify the nearest bounding box first.
* Only calculate the exact distance to the edges of the polygons in the immediate vicinity.
* This keeps the operation in the  range.

---

## Important Considerations

* **Max Distance:** I included a `max_distance` parameter. This prevents a point in the middle of the ocean from being mapped to a random coastal barangay 500km away.
* **The "Distance" Column:** `sjoin_nearest` (with `distance_col`) is excellent for data cleaning. If you see a point is 5 meters away from a border, it’s likely a GPS error. If it’s 500 meters away, your point might actually be outside the country or in a disputed sea area.
