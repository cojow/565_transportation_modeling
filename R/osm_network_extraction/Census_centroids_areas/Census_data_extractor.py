import pandas as pd
import geopandas as gpd
import xml.etree.ElementTree as ET
import os

def get_osm_xml_bounds(osm_file_path):
    """
    Calculates the bounding box by scanning the nodes in the OSM file.
    Returns: (min_lon, min_lat, max_lon, max_lat)
    """
    print(f"--- Scanning file for bounds: {osm_file_path} ---")
    
    min_lat, min_lon = float('inf'), float('inf')
    max_lat, max_lon = float('-inf'), float('-inf')
    
    try:
        context = ET.iterparse(osm_file_path, events=('start', 'end'))
        context = iter(context)
        event, root = next(context)

        node_count = 0
        
        for event, elem in context:
            if event == 'end' and elem.tag == 'node':
                if 'lat' in elem.attrib and 'lon' in elem.attrib:
                    lat = float(elem.attrib['lat'])
                    lon = float(elem.attrib['lon'])
                    
                    if lat < min_lat: min_lat = lat
                    if lat > max_lat: max_lat = lat
                    if lon < min_lon: min_lon = lon
                    if lon > max_lon: max_lon = lon
                    
                    node_count += 1
                root.clear()
        
        if min_lat == float('inf'):
            print("Error: No nodes found in file.")
            return None
            
        print(f"Scanned {node_count} nodes.")
        print(f"Calculated Bounds: {min_lon}, {min_lat}, {max_lon}, {max_lat}")
        return (min_lon, min_lat, max_lon, max_lat)

    except Exception as e:
        print(f"Error reading OSM bounds: {e}")
        return None

def process_and_export_census_data(census_url, osm_bounds, output_file, output_format='shp'):
    print("--- Downloading and Processing Census Data ---")
    
    # 1. Read the Census Data
    df = pd.read_csv(census_url, dtype={
        'STATEFP': str, 'COUNTYFP': str, 'TRACTCE': str, 'BLKGRPCE': str
    })
    
    # 2. Create GeoDataFrame
    gdf = gpd.GeoDataFrame(
        df, 
        geometry=gpd.points_from_xy(df.LONGITUDE, df.LATITUDE),
        crs="EPSG:4269" # NAD83
    )

    # 3. Reproject to match OSM (WGS84)
    gdf = gdf.to_crs("EPSG:4326")

    # 4. Filter by OSM Extent
    min_x, min_y, max_x, max_y = osm_bounds
    
    # Create a clean copy of the filtered data
    subset = gdf.cx[min_x-0.01 : max_x+0.01, min_y-0.01 : max_y+0.01].copy()
    
    count = len(subset)
    print(f"Found {count} Census Block Groups within the area.")

    if not subset.empty:
        print("Adding 'zone' column...")
        # Create a range from 1 to N
        subset['zone'] = range(1, count + 1)
        
        # 5. Export Data based on selected format
        if output_format.lower() == 'shp':
            os.environ['SHAPE_RESTORE_SHX'] = 'YES' 
            subset.to_file(output_file)
            print(f"Success! Saved Shapefile to: {output_file}")
            
        elif output_format.lower() == 'csv':
            # Drop the spatial 'geometry' column for a clean standard CSV
            # The original LATITUDE and LONGITUDE columns remain in the data
            df_out = pd.DataFrame(subset.drop(columns='geometry'))
            df_out.to_csv(output_file, index=False)
            print(f"Success! Saved CSV to: {output_file}")
            
        else:
            print(f"Error: Unsupported format '{output_format}'. Please use 'shp' or 'csv'.")
            return
        
        # Optional: Print first few rows to verify
        print("\nPreview of data:")
        print(subset[['zone', 'POPULATION', 'TRACTCE']].head())
    else:
        print("No census points found within the OSM file's extent.")

if __name__ == "__main__":
    # --- CONFIGURATION ---
    INPUT_OSM = "R/osm_network_extraction/tooele_city.osm" 
    CENSUS_URL = "https://www2.census.gov/geo/docs/reference/cenpop2020/blkgrp/CenPop2020_Mean_BG49.txt"
    
    # Toggle these depending on your desired output
    OUTPUT_FORMAT = "shp" # Set to 'shp' for Shapefile or 'csv' for CSV
    OUTPUT_FILE = "data/nodes/tooele_census_pop_centers.shp" # Adjust extension to match format

    # --- EXECUTION ---
    bounds = get_osm_xml_bounds(INPUT_OSM)
    if bounds:
        process_and_export_census_data(CENSUS_URL, bounds, OUTPUT_FILE, OUTPUT_FORMAT)