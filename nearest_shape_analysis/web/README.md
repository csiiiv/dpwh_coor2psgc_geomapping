# DPWH Project Locations Map

An interactive map visualization of DPWH (Department of Public Works and Highways) infrastructure projects across the Philippines.

## Features

- **4,126 Project Locations** - Contracts and their components visualized on an interactive map
- **Multiple Map Styles** - Switch between different map views:
  - 🗺️ **Streets** - OpenStreetMap with clean street-level detail
  - 🛰️ **Satellite** - Aerial/satellite imagery from Esri
  - 🏔️ **Terrain** - Topographic map showing elevation
  - 🌙 **Dark** - Dark mode for better contrast with markers
- **Color-Coded Markers** - Red for contracts, blue for components
- **Distance Filters** - Filter projects by distance to nearest barangay:
  - 0-1 m, 1-10 m, 10-100 m, 100-1k m, 1k-10k m, 10k-100k m, 100k-1M m, >1M m
  - Select individual bins or use "Show All" to display all projects
  - Real-time count updates showing visible projects
- **Interactive Popups** - Click on any marker to see detailed project information:
  - Project description and type of work
  - Location details (barangay, municipality, province)
  - Distance to nearest barangay polygon
  - Infrastructure type
- **Legend & Statistics** - View total counts by project type and filter status
- **Navigation Controls** - Zoom, pan, rotate, and fullscreen support
- **Responsive Design** - Works on desktop and mobile devices

## Performance

The map uses **WebGL circle layers** instead of DOM markers for all points:

- **One draw call** – All 2,000+ locations are rendered as a single MapLibre layer (no per-pin DOM nodes).
- **Filter-based visibility** – Distance bin filters update a layer filter expression instead of adding/removing markers.
- **Single popup** – One popup instance is reused; content is set on click from the clicked feature.
- **Lighter memory** – No `maplibregl.Marker` instances; only GeoJSON in memory and a circle layer.

This keeps pan/zoom and filter changes smooth even on lower-end devices.

## Project Structure

```
web/
├── index.html                    # Main HTML page
├── style.css                     # Map and popup styling
├── main.js                       # Map initialization and marker logic
└── locations.geojson             # GeoJSON data file (auto-generated)
```

## Local Development

### Step 1: Generate GeoJSON from CSV

If you've updated the CSV file, regenerate the GeoJSON:

```bash
cd nearest_shape_analysis
python3 scripts/convert_csv_to_geojson.py
```

This will create `web/locations.geojson` with all project locations formatted for MapLibre GL JS.

### Step 2: Serve the map locally

You can use any static file server to view the map locally:

**Using Python 3:**
```bash
cd web
python3 -m http.server 8000
```

**Using Python 2:**
```bash
cd web
python -m SimpleHTTPServer 8000
```

**Using Node.js (http-server):**
```bash
npm install -g http-server
cd web
http-server
```

Then open your browser and navigate to:
```
http://localhost:8000
```

## Deployment to GitHub Pages

### Option 1: Deploy from the main branch

1. **Push your files to GitHub:**

```bash
git add web/index.html web/style.css web/main.js web/locations.geojson
git commit -m "Add DPWH map visualization"
git push origin main
```

2. **Enable GitHub Pages:**

   - Go to your repository on GitHub
   - Navigate to **Settings** > **Pages**
   - Under **Source**, select `main` branch
   - In the **Build and deployment** > **Source**, click the folder icon
   - Select `web` folder as the source directory
   - Click **Save**
   - Wait a few minutes for the site to build
   - Your map will be available at: `https://<your-username>.github.io/<repository-name>/`

### Option 2: Deploy from a gh-pages branch

If you prefer to keep your main branch clean:

1. **Create and switch to gh-pages branch:**
```bash
git checkout --orphan gh-pages
git rm -rf .
```

2. **Copy only the necessary files:**
```bash
mkdir -p web
cp ../web/index.html web/
cp ../web/style.css web/
cp ../web/main.js web/
cp ../web/locations.geojson web/
```

3. **Commit and push:**
```bash
git add .
git commit -m "Deploy map to GitHub Pages"
git push origin gh-pages
```

4. **Configure GitHub Pages:**

   - Go to **Settings** > **Pages**
   - Under **Source**, select `gh-pages` branch
   - Click **Save**

### Custom Domain (Optional)

If you have a custom domain:

1. Go to **Settings** > **Pages**
2. Under **Custom domain**, enter your domain (e.g., `map.yourdomain.com`)
3. Configure your DNS records (CNAME or A record)
4. Create a `CNAME` file in your repository root with your domain

## Updating the Map

When you update the source CSV file:

1. Regenerate the GeoJSON:
```bash
cd nearest_shape_analysis
python3 scripts/convert_csv_to_geojson.py
```

2. Commit and push the changes:
```bash
git add web/locations.geojson
git commit -m "Update map data"
git push
```

GitHub Pages will automatically rebuild the site within a few minutes.

## Technologies Used

- **MapLibre GL JS** - Open-source map library
- **GeoJSON** - Data format for geographic features
- **OpenStreetMap** - Base map tiles (via demo tiles)

## Data Source

The map visualizes data from `../data/nearest_match_entries.csv`, which contains DPWH infrastructure projects with:
- Contract and component identifiers
- Project descriptions and types
- Geographic coordinates
- Nearest barangay matching information
- Distance calculations

## License

This map visualization is part of the DPWH GEOMAP project.

## Support

For issues or questions about the map visualization, please refer to the main project documentation at `../README.md`.
