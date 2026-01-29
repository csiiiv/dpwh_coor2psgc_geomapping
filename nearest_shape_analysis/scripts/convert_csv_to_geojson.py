#!/usr/bin/env python3
"""
Convert DPWH nearest_match_entries.csv to GeoJSON format for MapLibre visualization.
"""

import csv
import json
from pathlib import Path

# Input and output paths
csv_path = Path(__file__).parent.parent / "data" / "nearest_match_entries.csv"
geojson_path = Path(__file__).parent.parent / "web" / "locations.geojson"

def convert_csv_to_geojson():
    """Convert CSV to GeoJSON format."""

    features = []

    with open(csv_path, 'r', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)

        for row in reader:
            # Skip rows without coordinates
            if not row['latitude'] or not row['longitude']:
                continue

            try:
                lat = float(row['latitude'])
                lon = float(row['longitude'])

                # Create popup description HTML
                is_component = row['isComponent'].lower() == 'true'

                # Format distance nicely
                distance = float(row['nearest_distance_m'])
                if distance < 1:
                    distance_str = f"{distance:.3f} m"
                elif distance < 1000:
                    distance_str = f"{distance:.2f} m"
                else:
                    distance_str = f"{distance/1000:.2f} km"

                # Create a clean description
                if is_component:
                    title = f"Component: {row['componentId']}"
                    contract_ref = f"Contract: {row['contractId']}"
                else:
                    title = f"Contract: {row['contractId']}"
                    contract_ref = ""

                description_html = f"""
                    <h3>{title}</h3>
                    <p><strong>{row.get('typeOfWork', 'N/A')}</strong></p>
                    <p>{row.get('description', 'N/A')}</p>
                    <hr style="margin: 10px 0; border: none; border-top: 1px solid #ddd;">
                    <p><strong>Location:</strong> {row.get('psgc_municipality', 'N/A')}, {row.get('psgc_province', 'N/A')}</p>
                    <p><strong>Barangay:</strong> {row.get('psgc_barangay', 'N/A')}</p>
                    <p><strong>Distance to Barangay:</strong> {distance_str}</p>
                    <p><strong>Infrastructure Type:</strong> {row.get('infraType', 'N/A')}</p>
                    <p><strong>Coordinates:</strong> {lat:.6f}, {lon:.6f}</p>
                    {f'<p><em>{contract_ref}</em></p>' if contract_ref else ''}
                """

                # Determine color based on isComponent
                color = '#3b82f6' if is_component else '#ef4444'  # Blue for components, Red for contracts

                feature = {
                    "type": "Feature",
                    "properties": {
                        "title": title,
                        "description": description_html,
                        "contractId": row['contractId'],
                        "componentId": row.get('componentId', ''),
                        "isComponent": is_component,
                        "typeOfWork": row.get('typeOfWork', ''),
                        "descriptionText": row.get('description', ''),  # Store raw description
                        "region": row.get('region', ''),
                        "province": row.get('province', ''),
                        "psgc_municipality": row.get('psgc_municipality', ''),
                        "psgc_province": row.get('psgc_province', ''),
                        "psgc_barangay": row.get('psgc_barangay', ''),
                        "infraType": row.get('infraType', ''),
                        "color": color,
                        "distance": distance
                    },
                    "geometry": {
                        "type": "Point",
                        "coordinates": [lon, lat]
                    }
                }

                features.append(feature)

            except (ValueError, KeyError) as e:
                print(f"Skipping row with invalid data: {e}")
                continue

    # Create GeoJSON FeatureCollection
    geojson = {
        "type": "FeatureCollection",
        "features": features
    }

    # Write to file
    with open(geojson_path, 'w', encoding='utf-8') as f:
        json.dump(geojson, f, indent=2)

    print(f"✓ Successfully converted {len(features)} locations to GeoJSON")
    print(f"✓ Output: {geojson_path}")
    print(f"  - Contracts (Red): {sum(1 for f in features if not f['properties']['isComponent'])}")
    print(f"  - Components (Blue): {sum(1 for f in features if f['properties']['isComponent'])}")

if __name__ == "__main__":
    convert_csv_to_geojson()
