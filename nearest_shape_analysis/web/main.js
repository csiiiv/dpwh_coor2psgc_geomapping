// Distance bins definition
const DISTANCE_BINS = [
    { label: '0-1 m', min: 0, max:1 },
    { label: '1-10 m', min: 1, max: 10 },
    { label: '10-100 m', min: 10, max: 100 },
    { label: '100-1k m', min: 100, max: 1000 },
    { label: '1k-10k m', min: 1000, max: 10000 },
    { label: '10k-100k m', min: 10000, max: 100000 },
    { label: '100k-1M m', min: 100000, max: 1000000 },
    { label: '>1M m', min: 1000000, max: Infinity }
];

// Map style definitions with CORS-friendly tile providers
const MAP_STYLES = {
    osm: {
        name: 'Streets',
        url: 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    },
    satellite: {
        name: 'Satellite',
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        attribution: '© <a href="https://www.esri.com/">Esri</a>'
    },
    terrain: {
        name: 'Terrain',
        url: 'https://tile.opentopomap.org/{z}/{x}/{y}.png',
        attribution: '© <a href="https://opentopomap.org">OpenTopoMap</a>, © <a href="https://openstreetmap.org">OpenStreetMap</a> contributors'
    },
    dark: {
        name: 'Dark',
        url: 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}@2x.png',
        attribution: '© <a href="https://carto.com/">CARTO</a>, © <a href="https://openstreetmap.org">OpenStreetMap</a> contributors'
    }
};

// Store data for filtering and popups (no DOM markers in performance mode)
let locationsGeoJSON = null;   // Loaded GeoJSON with binIndex on each feature
let allMarkers = [];           // Lightweight list for bin counts: { feature, binIndex }
let selectedBins = new Set(DISTANCE_BINS.map((_, i) => i));
let showAll = true;
let currentStyle = 'osm';

// Store features data for popup navigation (coordKey -> { feature, totalEntries, currentEntryIndex })
let markersByCoordKey = new Map();

// Single popup instance (reused for all clicks – better performance)
let clickPopup = null;

const LOCATIONS_SOURCE_ID = 'locations';
const LOCATIONS_LAYER_ID = 'locations-layer';

// Get marker color based on type
function getMarkerColor(markerType) {
    switch (markerType) {
        case 'contract+component':
            return '#9333ea'; // Purple
        case 'multiple':
            return '#eab308';  // Yellow
        case 'contract':
            return '#ef4444'; // Red
        case 'component':
            return '#3b82f6'; // Blue
        default:
            return '#ef4444';
    }
}

// Initialize Map centered on Philippines
const map = new maplibregl.Map({
    container: 'map',
    style: {
        version: 8,
        name: 'DPWH Map',
        sources: {
            'raster-tiles': {
                type: 'raster',
                tiles: ['https://a.tile.openstreetmap.org/{z}/{x}/{y}.png',
                        'https://b.tile.openstreetmap.org/{z}/{x}/{y}.png',
                        'https://c.tile.openstreetmap.org/{z}/{x}/{y}.png'],
                tileSize: 256,
                attribution: MAP_STYLES.osm.attribution
            }
        },
        layers: [
            {
                id: 'simple-tiles',
                type: 'raster',
                source: 'raster-tiles',
                minzoom: 0,
                maxzoom: 19
            }
        ]
    },
    center: [122.5, 12.0], // Center of the Philippines
    zoom: 5
});

// Add navigation controls (zoom, rotate, pitch)
map.addControl(new maplibregl.NavigationControl({
    showCompass: true,
    showZoom: true
}), 'top-right');

// Add scale control
map.addControl(new maplibregl.ScaleControl({
    maxWidth: 100,
    unit: 'metric'
}), 'bottom-left');

// Add fullscreen control
map.addControl(new maplibregl.FullscreenControl(), 'top-right');

// Add locations source and circle layer (WebGL – no DOM markers)
function addLocationsLayer() {
    if (!locationsGeoJSON) return;
    try {
        if (!map.getSource(LOCATIONS_SOURCE_ID)) {
            map.addSource(LOCATIONS_SOURCE_ID, {
                type: 'geojson',
                data: locationsGeoJSON
            });
        }
        if (!map.getLayer(LOCATIONS_LAYER_ID)) {
            map.addLayer({
                id: LOCATIONS_LAYER_ID,
                type: 'circle',
                source: LOCATIONS_SOURCE_ID,
                paint: {
                    'circle-radius': 8,
                    'circle-color': ['get', 'color'],
                    'circle-stroke-width': 2,
                    'circle-stroke-color': '#ffffff'
                },
                filter: ['in', ['get', 'binIndex'], ['literal', [...selectedBins]]]
            });
            map.on('mouseenter', LOCATIONS_LAYER_ID, () => { map.getCanvas().style.cursor = 'pointer'; });
            map.on('mouseleave', LOCATIONS_LAYER_ID, () => { map.getCanvas().style.cursor = ''; });
        } else {
            map.setFilter(LOCATIONS_LAYER_ID, ['in', ['get', 'binIndex'], ['literal', [...selectedBins]]]);
        }
    } catch (e) {
        console.warn('addLocationsLayer:', e);
    }
}

// Click handler for locations layer (top-level so it can be re-attached after style change)
function onLocationClick(e) {
    if (!clickPopup) return;
    const features = map.queryRenderedFeatures(e.point, { layers: [LOCATIONS_LAYER_ID] });
    if (!features.length) return;
    const feat = features[0];
    const html = feat.properties.popupHTML || feat.properties.description;
    clickPopup.setLngLat(feat.geometry.coordinates).setHTML(html).addTo(map);
}

// Function to switch map style
function switchMapStyle(styleName) {
    const style = MAP_STYLES[styleName];
    if (!style) return;

    // Handle different tile URL formats
    let tiles = [style.url];
    if (style.url.includes('{s}')) {
        tiles = [
            style.url.replace('{s}', 'a'),
            style.url.replace('{s}', 'b'),
            style.url.replace('{s}', 'c')
        ];
    }

    // Update the style
    map.setStyle({
        version: 8,
        name: 'DPWH Map',
        sources: {
            'raster-tiles': {
                type: 'raster',
                tiles: tiles,
                tileSize: 256,
                attribution: style.attribution
            }
        },
        layers: [
            {
                id: 'simple-tiles',
                type: 'raster',
                source: 'raster-tiles',
                minzoom: 0,
                maxzoom: 19
            }
        ]
    });

    currentStyle = styleName;

    // Re-add locations layer and click handler after style load (setStyle removes sources/layers)
    map.once('styledata', () => {
        addLocationsLayer();
        applyFilters();
        map.off('click', LOCATIONS_LAYER_ID, onLocationClick);
        map.on('click', LOCATIONS_LAYER_ID, onLocationClick);
    });
}

// Load data and add WebGL circle layer (no DOM markers for performance)
map.on('load', async () => {
    try {
        const response = await fetch('./locations_grouped.geojson');
        const data = await response.json();

        const loadingElement = document.getElementById('loading');
        if (loadingElement) loadingElement.style.display = 'none';

        // Add binIndex to each feature for layer filtering
        data.features.forEach((f) => {
            f.properties.binIndex = getBinIndex(f.properties.distance);
        });
        locationsGeoJSON = data;

        // Build lightweight allMarkers for bin counts and markersByCoordKey for popups
        allMarkers = [];
        markersByCoordKey.clear();
        data.features.forEach((feature) => {
            const binIndex = feature.properties.binIndex;
            const coordKey = feature.properties.coordKey;
            allMarkers.push({ feature, binIndex });
            markersByCoordKey.set(coordKey, {
                feature,
                totalEntries: feature.properties.totalEntries || 1,
                currentEntryIndex: 0
            });
        });

        updateLegendStats(data.features);

        // Single popup instance (reused on every click)
        clickPopup = new maplibregl.Popup({
            offset: 25,
            closeButton: true,
            closeOnClick: true,
            maxWidth: '400px'
        });

        // Add WebGL circle layer (one draw call for all points)
        addLocationsLayer();

        map.on('click', LOCATIONS_LAYER_ID, onLocationClick);

        fitMapToBounds(data.features);

        createDistanceFilters();
        setupFilterListeners();
        setupStyleSwitcher();

        const totalElement = document.getElementById('total-count');
        const visibleElement = document.getElementById('visible-count');
        if (totalElement) totalElement.textContent = allMarkers.length.toLocaleString();
        if (visibleElement) visibleElement.textContent = allMarkers.length.toLocaleString();

        console.log(`✓ Loaded ${data.features.length} locations (WebGL layer – no DOM markers)`);
        console.log(`  - Contract+Component: ${data.features.filter(f => f.properties.markerType === 'contract+component').length}`);
        console.log(`  - Multiple: ${data.features.filter(f => f.properties.markerType === 'multiple').length}`);

    } catch (error) {
        console.error('Error loading map data:', error);

        // Show error in loading overlay
        const loadingElement = document.getElementById('loading');
        if (loadingElement) {
            loadingElement.innerHTML = `
                <div style="color: #ef4444; margin-bottom: 20px;">
                    <svg width="60" height="60" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="10"></circle>
                        <line x1="12" y1="8" x2="12" y2="12"></line>
                        <line x1="12" y1="16" x2="12.01" y2="16"></line>
                    </svg>
                </div>
                <p style="color: #ef4444; margin-bottom: 10px;">Failed to load data</p>
                <p style="font-size: 14px; color: #666;">${error.message}</p>
                <button onclick="window.location.reload()" style="
                    margin-top: 20px;
                    padding: 10px 20px;
                    background-color: #3b82f6;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    cursor: pointer;
                    font-size: 14px;
                ">Retry</button>
            `;
        }
    }
});

// Setup style switcher event listeners
function setupStyleSwitcher() {
    const styleButtons = document.querySelectorAll('.style-button');
    styleButtons.forEach(button => {
        button.addEventListener('click', () => {
            const styleName = button.dataset.style;
            if (styleName !== currentStyle) {
                // Remove active class from all buttons
                styleButtons.forEach(btn => btn.classList.remove('active'));
                // Add active class to clicked button
                button.classList.add('active');
                // Switch map style
                switchMapStyle(styleName);
            }
        });
    });
}

// Get bin index for a given distance
function getBinIndex(distance) {
    for (let i = 0; i < DISTANCE_BINS.length; i++) {
        const bin = DISTANCE_BINS[i];
        if (distance >= bin.min && distance < bin.max) {
            return i;
        }
    }
    return DISTANCE_BINS.length - 1; // Default to last bin
}

// Create distance filter checkboxes (call after allMarkers is populated)
function createDistanceFilters() {
    const filtersContainer = document.getElementById('distance-filters');
    if (!filtersContainer) return;

    // Count locations per bin from allMarkers
    const binCounts = new Array(DISTANCE_BINS.length).fill(0);
    allMarkers.forEach(m => {
        binCounts[m.binIndex]++;
    });

    // Create checkbox for each bin
    DISTANCE_BINS.forEach((bin, index) => {
        const div = document.createElement('div');
        div.className = 'distance-filter-item';
        div.innerHTML = `
            <label style="display: flex; align-items: center; width: 100%; cursor: pointer;">
                <input type="checkbox" class="distance-checkbox" data-bin="${index}" checked>
                <span>${bin.label}</span>
                <span class="filter-count">(${binCounts[index]})</span>
            </label>
        `;
        filtersContainer.appendChild(div);
    });

    // Update total count
    const totalElement = document.getElementById('total-count');
    if (totalElement) {
        totalElement.textContent = allMarkers.length.toLocaleString();
    }
}

// Set up filter event listeners
function setupFilterListeners() {
    // Show all checkbox
    const showAllCheckbox = document.getElementById('show-all');
    const binCheckboxes = document.querySelectorAll('.distance-checkbox');
    
    // Show all checkbox listener
    if (showAllCheckbox) {
        showAllCheckbox.addEventListener('change', (e) => {
            showAll = e.target.checked;
            
            if (showAll) {
                // Select all bins and enable them
                selectedBins = new Set(DISTANCE_BINS.map((_, i) => i));
                binCheckboxes.forEach(cb => {
                    cb.checked = true;
                    cb.disabled = false;
                });
            } else {
                // Uncheck all bins and disable them temporarily
                // The first uncheck of an individual bin will handle the real logic
                selectedBins.clear();
                binCheckboxes.forEach(cb => {
                    cb.checked = false;
                    cb.disabled = false;
                });
            }
            
            applyFilters();
        });
    }

    // Individual bin checkboxes listeners
    binCheckboxes.forEach(checkbox => {
        checkbox.addEventListener('change', () => {
            // If we're clicking a bin checkbox while showAll is true
            if (showAll) {
                // Update showAll checkbox state
                const showAllCheckbox = document.getElementById('show-all');
                showAllCheckbox.checked = false;
                showAll = false;
                
                // Now handle the actual bin selection
                selectedBins.clear();
                binCheckboxes.forEach(cb => {
                    if (cb.checked) {
                        selectedBins.add(parseInt(cb.dataset.bin));
                    }
                });
                
                // Don't disable any bins - let user choose freely
                binCheckboxes.forEach(cb => cb.disabled = false);
            } else {
                // Normal filtering mode
                selectedBins.clear();
                binCheckboxes.forEach(cb => {
                    if (cb.checked) {
                        selectedBins.add(parseInt(cb.dataset.bin));
                    }
                });
            }
            
            // Check if any bins are selected
            if (selectedBins.size === 0 && !showAll) {
                // If no bins selected and showAll is unchecked,
                // check showAll checkbox to enable "Show All"
                const showAllCheckbox = document.getElementById('show-all');
                showAllCheckbox.checked = false;
            } else if (selectedBins.size === DISTANCE_BINS.length && !showAll) {
                // If all bins are selected, check showAll
                const showAllCheckbox = document.getElementById('show-all');
                showAllCheckbox.checked = true;
                showAll = true;
                // Disable all bin checkboxes
                binCheckboxes.forEach(cb => cb.disabled = true);
            }
            
            applyFilters();
        });
    });
}

// Apply filters: update WebGL layer filter (no DOM add/remove)
function applyFilters() {
    const filterArr = [...selectedBins];
    const visibleCount = allMarkers.filter(m => selectedBins.has(m.binIndex)).length;

    try {
        if (map.getLayer(LOCATIONS_LAYER_ID)) {
            map.setFilter(LOCATIONS_LAYER_ID, ['in', ['get', 'binIndex'], ['literal', filterArr]]);
        }
    } catch (e) {
        console.warn('applyFilters:', e);
    }

    const visibleElement = document.getElementById('visible-count');
    if (visibleElement) visibleElement.textContent = visibleCount.toLocaleString();
}

// Update legend statistics
function updateLegendStats(features) {
    const total = features.length;
    const contracts = features.filter(f => f.properties.markerType === 'contract' || f.properties.markerType === 'contract+component').length;
    const components = features.filter(f => f.properties.markerType === 'component').length;

    const statsElement = document.getElementById('legend-stats');
    if (statsElement) {
        statsElement.innerHTML = `
            <p><strong>Total Locations:</strong> ${total.toLocaleString()}</p>
            <p><span style="color: #ef4444;">●</span> Contracts: ${contracts.toLocaleString()}</p>
            <p><span style="color: #3b82f6;">●</span> Components: ${components.toLocaleString()}</p>
        `;
    }
}

// Fit map to show all features with padding
function fitMapToBounds(features) {
    if (features.length === 0) return;

    // Calculate bounds
    const bounds = new maplibregl.LngLatBounds();
    features.forEach(feature => {
        bounds.extend(feature.geometry.coordinates);
    });

    // Fit map to bounds with padding
    map.fitBounds(bounds, {
        padding: 50,
        maxZoom: 12
    });
}

// Handle window resize
window.addEventListener('resize', () => {
    map.resize();
});

// Global navigation function for multi-entry popups
window.navigatePopup = function(index) {
    const popupElement = document.querySelector('.maplibregl-popup');
    if (!popupElement) return;

    // Find the multi-entry popup wrapper
    const multiPopup = popupElement.querySelector('.multi-entry-popup');
    if (!multiPopup) return;

    // Get the coord key
    const coordKey = multiPopup.dataset.coordKey;
    if (!coordKey) {
        console.warn('No coordKey found in multi-popup');
        return;
    }

    const markerData = markersByCoordKey.get(coordKey);
    if (!markerData) {
        console.warn('No marker data found for coord key:', coordKey);
        return;
    }

    // Validate index
    const totalEntries = markerData.totalEntries || 1;
    if (index < 0 || index >= totalEntries) {
        console.warn(`Invalid index ${index} for ${totalEntries} entries`);
        return;
    }

    // Get all navigation buttons and update active states
    const navButtons = multiPopup.querySelectorAll('.popup-nav-btn');
    navButtons.forEach((btn, idx) => {
        if (idx === index) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });

    // Find the content wrapper
    const contentWrapper = multiPopup.querySelector('.popup-content-wrapper');
    if (!contentWrapper) {
        console.warn('No popup content wrapper found');
        return;
    }

    // Update current entry index and refresh popup content
    markerData.currentEntryIndex = index;
    updatePopupContent(contentWrapper, markerData, index);
};

// Update popup content for specific entry
function updatePopupContent(wrapper, markerData, entryIndex) {
    if (!wrapper || !markerData) return;

    const feature = markerData.feature;
    const features = markerData.feature.features || [feature]; // Handle both single and grouped feature formats
    const entryData = features[entryIndex];

    if (!entryData) {
        console.warn('No entry data found at index:', entryIndex);
        return;
    }

    const props = entryData.properties || feature.properties;
    const isComponent = props.isComponent;
    const title = isComponent ? `Component: ${props.componentId}` : `Contract: ${props.contractId}`;

    // Format distance
    const distance = props.distance || 0;
    let distanceStr;
    if (distance < 1) {
        distanceStr = `${distance.toFixed(3)} m`;
    } else if (distance < 1000) {
        distanceStr = `${distance.toFixed(2)} m`;
    } else {
        distanceStr = `${(distance / 1000).toFixed(2)} km`;
    }

    // Use stored properties if available, otherwise parse from description
    const typeOfWork = props.typeOfWork || '';
    const descriptionText = props.descriptionText || props.description || 'N/A';

    let location = 'N/A';
    let barangay = 'N/A';
    let infraType = 'N/A';

    // Try to use stored PSGC properties first (more reliable)
    if (props.psgc_municipality || props.psgc_barangay || props.psgc_province) {
        const parts = [];
        if (props.psgc_municipality) parts.push(props.psgc_municipality);
        if (props.psgc_province && props.psgc_province !== 'N/A') parts.push(props.psgc_province);
        location = parts.join(', ') || 'N/A';
        barangay = props.psgc_barangay || 'N/A';
        infraType = props.infraType || 'N/A';
    } else if (props.description) {
        // Fallback to parsing from description HTML
        const desc = props.description;
        const locationMatch = desc.match(/Location:<\/strong>\s*([^<]*)/);
        const barangayMatch = desc.match(/Barangay:<\/strong>\s*([^<]*)/);
        const infraMatch = desc.match(/Infrastructure Type:<\/strong>\s*([^<]*)/);

        location = locationMatch ? locationMatch[1].trim() : 'N/A';
        barangay = barangayMatch ? barangayMatch[1].trim() : 'N/A';
        infraType = infraMatch ? infraMatch[1].trim() : 'N/A';
    }

    // Get coordinates from geometry
    const coords = feature.geometry?.coordinates || [0, 0];
    const lon = coords[0];
    const lat = coords[1];

    // Build entry HTML
    wrapper.innerHTML = `
        <div class="entry-transition" style="opacity: 0; transform: translateX(-20px); transition: all 0.3s ease;">
            <h3>${title}</h3>
            <p><strong>${typeOfWork || ''}</strong></p>
            <p>${descriptionText}</p>
            <hr style="margin: 10px 0; border: none; border-top: 1px solid #ddd;">
            <p><strong>Location:</strong> ${location}</p>
            <p><strong>Barangay:</strong> ${barangay}</p>
            <p><strong>Distance to Barangay:</strong> ${distanceStr}</p>
            <p><strong>Infrastructure Type:</strong> ${infraType}</p>
            <p><strong>Coordinates:</strong> ${lat.toFixed(6)}, ${lon.toFixed(6)}</p>
        </div>
    `;

    // Animate the transition
    requestAnimationFrame(() => {
        setTimeout(() => {
            const entryElement = wrapper.querySelector('.entry-transition');
            if (entryElement) {
                entryElement.style.opacity = '1';
                entryElement.style.transform = 'translateX(0)';
            }
        }, 50);
    });
}

// Reset entry index when popup closes (for multi-entry navigation)
document.addEventListener('click', (e) => {
    const popupElement = document.querySelector('.maplibregl-popup');
    if (popupElement && !popupElement.contains(e.target)) {
        markersByCoordKey.forEach((data) => {
            data.currentEntryIndex = 0;
        });
    }
});
