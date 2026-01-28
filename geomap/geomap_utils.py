#!/usr/bin/env python3
"""
Utility functions for extracting coordinates from various data formats.

This module provides flexible coordinate extraction functions that can handle
multiple data structures commonly found in APIs, databases, and file formats.
"""

from typing import Optional, Tuple, List, Dict, Any


def extract_coordinates(data: Dict[str, Any]) -> Tuple[Optional[float], Optional[float]]:
    """
    Extract coordinates from various possible locations in a data structure.
    
    This function checks multiple priority levels to find latitude/longitude,
    supporting various common data formats.
    
    Priority order:
    1. Top-level latitude/longitude or lat/lon
    2. Nested data.latitude/longitude or data.lat/lon
    3. location.coordinates (nested dict)
    4. First component's coordinates
    
    Args:
        data: Dictionary potentially containing coordinate data
        
    Returns:
        Tuple of (latitude, longitude). Both can be None if not found.
        
    Examples:
        >>> data = {"latitude": 14.5995, "longitude": 120.9842}
        >>> extract_coordinates(data)
        (14.5995, 120.9842)
        
        >>> data = {"data": {"lat": 14.5995, "lon": 120.9842}}
        >>> extract_coordinates(data)
        (14.5995, 120.9842)
    """
    lat = None
    lon = None
    
    # Priority 1: Top-level latitude/longitude
    lat = data.get("latitude") or data.get("lat")
    lon = data.get("longitude") or data.get("lon")
    
    # Priority 2: data.latitude/longitude
    if lat is None or lon is None:
        data_obj = data.get("data", {})
        if isinstance(data_obj, dict):
            lat = data_obj.get("latitude") or data_obj.get("lat")
            lon = data_obj.get("longitude") or data_obj.get("lon")
    
    # Priority 3: location.coordinates
    if lat is None or lon is None:
        loc = data.get("location") or data.get("data", {}).get("location")
        if loc and isinstance(loc, dict):
            coords = loc.get("coordinates", {})
            if isinstance(coords, dict):
                lat = coords.get("latitude") or coords.get("lat")
                lon = coords.get("longitude") or coords.get("lon")
    
    # Priority 4: First component's coordinates
    if lat is None or lon is None:
        components = data.get("components") or data.get("data", {}).get("components")
        if components and isinstance(components, list) and len(components) > 0:
            first_comp = components[0]
            if isinstance(first_comp, dict):
                comp_coords = first_comp.get("coordinates", {})
                if isinstance(comp_coords, dict):
                    lat = comp_coords.get("latitude") or comp_coords.get("lat")
                    lon = comp_coords.get("longitude") or comp_coords.get("lon")
    
    return lat, lon


def extract_component_coordinates(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Extract per-component coordinates if present.
    
    This function handles two common patterns for component-level coordinates:
    1. Top-level coordinates array (DPWH API style)
    2. Each component's coordinates object (nested in components array)
    
    Args:
        data: Dictionary potentially containing component coordinate data
        
    Returns:
        List of dicts with keys:
            - component_id: str or None - Component identifier
            - lat: float or None - Latitude
            - lon: float or None - Longitude
            - source: str - Where coordinates came from
            
    Examples:
        >>> data = {
        ...     "coordinates": [
        ...         {"componentId": "COMP1", "latitude": 14.5995, "longitude": 120.9842}
        ...     ]
        ... }
        >>> extract_component_coordinates(data)
        [{'component_id': 'COMP1', 'lat': 14.5995, 'lon': 120.9842, 'source': 'coordinates_array'}]
    """
    out = []
    seen = set()

    # Priority 1: top-level coordinates array
    coords_arr = data.get("coordinates")
    if not coords_arr and isinstance(data.get("data"), dict):
        coords_arr = data["data"].get("coordinates")
    if isinstance(coords_arr, list):
        for item in coords_arr:
            if not isinstance(item, dict):
                continue
            component_id = item.get("componentId") or item.get("component_id")
            lat = item.get("latitude") or item.get("lat")
            lon = item.get("longitude") or item.get("lon")
            if component_id and component_id in seen:
                continue
            if component_id:
                seen.add(component_id)
            out.append(
                {
                    "component_id": component_id,
                    "lat": lat,
                    "lon": lon,
                    "source": item.get("source") or "coordinates_array",
                }
            )

    # Priority 2: per-component coordinates
    components = data.get("components") or (data.get("data", {}) if isinstance(data.get("data"), dict) else {}).get("components")
    if isinstance(components, list):
        for comp in components:
            if not isinstance(comp, dict):
                continue
            component_id = comp.get("componentId") or comp.get("component_id")
            if component_id and component_id in seen:
                continue
            coords = comp.get("coordinates")
            if not isinstance(coords, dict):
                continue
            lat = coords.get("latitude") or coords.get("lat")
            lon = coords.get("longitude") or coords.get("lon")
            if component_id:
                seen.add(component_id)
            out.append(
                {
                    "component_id": component_id,
                    "lat": lat,
                    "lon": lon,
                    "source": coords.get("source") or "component_coordinates",
                }
            )

    return out


def extract_lat_lon_from_record(record: Dict[str, Any], 
                              lat_fields: List[str] = None,
                              lon_fields: List[str] = None) -> Tuple[Optional[float], Optional[float]]:
    """
    Extract coordinates from a database record or flat dict.
    
    This is useful for structured data where field names are known in advance.
    
    Args:
        record: Dictionary representing a record
        lat_fields: List of possible latitude field names to check (default: ["latitude", "lat"])
        lon_fields: List of possible longitude field names to check (default: ["longitude", "lon"])
        
    Returns:
        Tuple of (latitude, longitude). Both can be None if not found.
        
    Examples:
        >>> record = {"lat": 14.5995, "lng": 120.9842}
        >>> extract_lat_lon_from_record(record, lon_fields=["lng", "lon"])
        (14.5995, 120.9842)
    """
    if lat_fields is None:
        lat_fields = ["latitude", "lat"]
    if lon_fields is None:
        lon_fields = ["longitude", "lon"]
    
    lat = None
    lon = None
    
    for field in lat_fields:
        if field in record and record[field] is not None:
            lat = record[field]
            break
    
    for field in lon_fields:
        if field in record and record[field] is not None:
            lon = record[field]
            break
    
    return lat, lon


def validate_coordinates(lat: Any, lon: Any, 
                     bounds: Dict[str, Tuple[float, float]] = None) -> Tuple[bool, Optional[str]]:
    """
    Validate coordinate values.
    
    Args:
        lat: Latitude value to validate
        lon: Longitude value to validate
        bounds: Optional dict with 'lat' and 'lon' keys containing (min, max) tuples.
                If not provided, uses Philippines bounds.
                
    Returns:
        Tuple of (is_valid, error_message).
        is_valid: True if coordinates are valid, False otherwise.
        error_message: String describing the error if invalid, None otherwise.
        
    Examples:
        >>> is_valid, error = validate_coordinates(14.5995, 120.9842)
        >>> print(is_valid)
        True
        
        >>> is_valid, error = validate_coordinates(100, 200)
        >>> print(is_valid)
        False
        >>> print(error)
        'Coordinates out of valid bounds'
    """
    # Check if values can be converted to float
    try:
        lat = float(lat)
        lon = float(lon)
    except (ValueError, TypeError):
        return False, f"Invalid coordinate types: lat={lat}, lon={lon}"
    
    # Set default bounds (Philippines)
    if bounds is None:
        bounds = {
            'lat': (4, 22),    # Philippines approximate latitude range
            'lon': (116, 127)   # Philippines approximate longitude range
        }
    
    # Check bounds
    if 'lat' in bounds:
        lat_min, lat_max = bounds['lat']
        if not (lat_min <= lat <= lat_max):
            return False, f"Latitude {lat} out of bounds [{lat_min}, {lat_max}]"
    
    if 'lon' in bounds:
        lon_min, lon_max = bounds['lon']
        if not (lon_min <= lon <= lon_max):
            return False, f"Longitude {lon} out of bounds [{lon_min}, {lon_max}]"
    
    return True, None


def normalize_coordinate(value: Any) -> Optional[float]:
    """
    Normalize a coordinate value to float.
    
    Handles various input types and edge cases.
    
    Args:
        value: Coordinate value to normalize (str, int, float, etc.)
        
    Returns:
        Float value or None if conversion fails.
        
    Examples:
        >>> normalize_coordinate("14.5995")
        14.5995
        >>> normalize_coordinate(None)
        None
    """
    if value is None:
        return None
    
    try:
        return float(value)
    except (ValueError, TypeError):
        return None
