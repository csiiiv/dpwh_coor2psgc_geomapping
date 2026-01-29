#!/usr/bin/env python3
"""
Pre-process DPWH GeoJSON data by grouping features at the same coordinates.
This creates a new GeoJSON file with grouped locations and pre-computed popups.
"""

import json
from pathlib import Path

# Input and output paths
input_geojson = Path(__file__).parent.parent / "web" / "locations.geojson"
output_geojson = Path(__file__).parent.parent / "web" / "locations_grouped.geojson"

def round_coord(coord, decimals=6):
    """Round coordinate to specified decimal places for grouping."""
    return round(coord, decimals)

def get_marker_type(features):
    """Determine marker type based on feature types."""
    contracts = [f for f in features if not f.get('properties', {}).get('isComponent', False)]
    components = [f for f in features if f.get('properties', {}).get('isComponent', False)]
    
    if len(contracts) > 0 and len(components) > 0:
        return 'contract+component'
    elif len(features) > 2:
        return 'multiple'
    elif len(contracts) > 0:
        return 'contract'
    elif len(components) > 0:
        return 'component'
    else:
        return 'single'

def get_marker_color(marker_type):
    """Get marker color based on type."""
    colors = {
        'contract+component': '#9333ea',  # Purple
        'multiple': '#eab308',          # Yellow
        'contract': '#ef4444',          # Red
        'component': '#3b82f6',        # Blue
        'single': '#ef4444'             # Default to red
    }
    return colors.get(marker_type, '#ef4444')

def create_multi_entry_popup_html(features, coord_key):
    """Create HTML for popup with multiple entries and navigation."""
    total = len(features)

    # Get coordinates from coord_key (format: "lon,lat")
    lon, lat = map(float, coord_key.split(','))

    # Build navigation buttons (first entry active by default)
    nav_buttons = ''
    for idx, feature in enumerate(features):
        is_component = feature.get('properties', {}).get('isComponent', False)
        icon = '🔷' if is_component else '📋'
        label = feature.get('properties', {}).get('componentId') if is_component else feature.get('properties', {}).get('contractId')
        active_class = ' active' if idx == 0 else ''
        nav_buttons += f'''
            <button class="popup-nav-btn{active_class}" data-idx="{idx}" onclick="navigatePopup({idx})">
                {icon} {label}
            </button>
        '''

    # Create content for first entry (use structured fields only – do not embed full HTML description)
    first_feature = features[0]
    props = first_feature.get('properties', {})
    is_component = props.get('isComponent', False)
    title = f"Component: {props.get('componentId', 'N/A')}" if is_component else f"Contract: {props.get('contractId', 'N/A')}"
    type_work = props.get('typeOfWork', '') or ''
    description_text = props.get('descriptionText', '') or props.get('description', 'N/A')
    # Use plain text / descriptionText; avoid embedding the full HTML 'description' which already has its own <h3>
    if isinstance(description_text, str) and description_text.strip().startswith('<'):
        description_text = 'N/A'
    distance = props.get('distance', 0)
    if distance < 1:
        distance_str = f"{distance:.3f} m"
    elif distance < 1000:
        distance_str = f"{distance:.2f} m"
    else:
        distance_str = f"{distance/1000:.2f} km"
    location = props.get('psgc_municipality', '') or 'N/A'
    if props.get('psgc_province'):
        location = f"{location}, {props.get('psgc_province')}" if location != 'N/A' else props.get('psgc_province')
    barangay = props.get('psgc_barangay', 'N/A')
    infra_type = props.get('infraType', 'N/A')

    first_content = f'''
                <h3>{title}</h3>
                <p><strong>{type_work}</strong></p>
                <p>{description_text}</p>
                <hr style="margin: 10px 0; border: none; border-top: 1px solid #ddd;">
                <p><strong>Location:</strong> {location}</p>
                <p><strong>Barangay:</strong> {barangay}</p>
                <p><strong>Distance to Barangay:</strong> {distance_str}</p>
                <p><strong>Infrastructure Type:</strong> {infra_type}</p>
                <p><strong>Coordinates:</strong> {lat:.6f}, {lon:.6f}</p>
    '''

    html = f'''
        <div class="multi-entry-popup" data-total="{total}" data-coord-key="{coord_key}">
            <div class="popup-nav">
                <div class="nav-title">{total} entries at this location</div>
                <div class="nav-buttons">{nav_buttons}</div>
            </div>
            <hr class="popup-divider">
            <div class="popup-content-wrapper">
                {first_content}
            </div>
        </div>
    '''

    return html

def process_geojson(input_file, output_file):
    """Process GeoJSON file and create grouped version."""
    print(f"Loading: {input_file}")
    
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    features = data.get('features', [])
    print(f"Total features: {len(features)}")
    
    # Group features by coordinates
    grouped = {}
    coord_index_map = {}  # Maps coord to index in grouped
    
    for feature in features:
        geom = feature.get('geometry', {})
        coords = geom.get('coordinates', [])
        if len(coords) >= 2:
            lon, lat = coords[0], coords[1]
            coord_key = f"{round_coord(lon)},{round_coord(lat)}"
            
            if coord_key not in grouped:
                grouped[coord_key] = []
                coord_index_map[coord_key] = len(grouped) - 1
            
            grouped[coord_key].append(feature)
    
    print(f"Unique locations: {len(grouped)}")
    
    # Create new features with grouped data
    new_features = []
    stats = {
        'contract+component': 0,
        'multiple': 0,
        'contract': 0,
        'component': 0,
        'single': 0
    }
    
    for coord_key, features_at_coord in grouped.items():
        marker_type = get_marker_type(features_at_coord)
        stats[marker_type] += 1

        first_feature = features_at_coord[0]
        geom = first_feature.get('geometry', {})

        # Create grouped properties
        new_props = {
            'markerType': marker_type,
            'totalEntries': len(features_at_coord),
            'coordKey': coord_key,
            'description': features_at_coord[0].get('properties', {}).get('description', ''),
            **features_at_coord[0].get('properties', {})
        }

        # Determine color
        new_props['color'] = get_marker_color(marker_type)

        # Pre-compute popup HTML
        if len(features_at_coord) > 1:
            new_props['popupHTML'] = create_multi_entry_popup_html(features_at_coord, coord_key)
            # Store features array for navigation
            new_feature = {
                'type': 'Feature',
                'properties': new_props,
                'geometry': geom,
                'features': features_at_coord  # Store all features at this coordinate
            }
        else:
            new_props['description'] = features_at_coord[0].get('properties', {}).get('description', '')
            # Single entry - no need to store features array
            new_feature = {
                'type': 'Feature',
                'properties': new_props,
                'geometry': geom
            }

        new_features.append(new_feature)
    
    # Print statistics
    print("\n=== Statistics ===")
    print(f"Total original features: {len(features)}")
    print(f"Total grouped locations: {len(new_features)}")
    print(f"  - Contract+Component (Purple): {stats['contract+component']}")
    print(f"  - Multiple (Yellow): {stats['multiple']}")
    print(f"  - Single (Red/Blue): {stats['single']}")
    print(f"  - Contract only: {stats['contract']}")
    print(f"  - Component only: {stats['component']}")
    
    # Create output GeoJSON
    output_data = {
        'type': data.get('type', 'FeatureCollection'),
        'features': new_features
    }
    
    # Write to file
    print(f"\nWriting: {output_file}")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2)
    
    print(f"✓ Successfully created grouped GeoJSON with {len(new_features)} locations")

if __name__ == '__main__':
    process_geojson(input_geojson, output_geojson)
