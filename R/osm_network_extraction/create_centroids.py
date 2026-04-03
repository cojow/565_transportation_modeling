import pandas as pd
import geopandas as gpd
from shapely.geometry import Point
from geopy.geocoders import Nominatim
import os

def process_census_by_city_radius(city_name, radius_km, census_url, output_file, output_format='shp'):
    # 1. Geocode the city to get coordinates
    print(f"--- Locating '{city_name}' ---")
    geolocator = Nominatim(user_agent="census_radius_extractor")
    location = geolocator.geocode(city_name)
    
    if not location:
        print(f"Error: Could not find city '{city_name}'.")
        return

    city_point = Point(location.longitude, location.latitude)
    print(f"City Center: {location.address}")
    print(f"Coords: {city_point}")

    # 2. Download and Format the Census Data
    print("\n--- Downloading and Processing Census Data ---")
    df = pd.read_csv(census_url, dtype={
        'STATEFP': str, 'COUNTYFP': str, 'TRACTCE': str, 'BLKGRPCE': str
    })
    
    # Explicitly set to float64 to ensure high precision is maintained in memory
    df['LATITUDE'] = df['LATITUDE'].astype('float64')
    df['LONGITUDE'] = df['LONGITUDE'].astype('float64')

    gdf = gpd.GeoDataFrame(
        df, 
        geometry=gpd.points_from_xy(df.LONGITUDE, df.LATITUDE),
        crs="EPSG:4269" # Native Census CRS
    )
    # Reproject to standard WGS84
    gdf = gdf.to_crs("EPSG:4326")

    # 3. Handle Projections for Distance Calculation
    print("\n--- Filtering by Radius ---")
    # Convert city point to GeoSeries
    city_gdf = gpd.GeoSeries([city_point], crs="EPSG:4326")

    # Project both datasets to a metric CRS (Web Mercator) to calculate distance in meters
    target_crs = "EPSG:3857"
    gdf_meter = gdf.to_crs(target_crs)
    city_meter = city_gdf.to_crs(target_crs).iloc[0]

    # 4. Calculate Distance and Filter
    radius_meters = radius_km * 1000
    distances = gdf_meter.distance(city_meter)
    
    # Create mask and apply it to the original unprojected (Lat/Lon) dataframe
    mask = distances <= radius_meters
    subset = gdf.loc[mask].copy()
    
    count = len(subset)
    print(f"Found {count} Census Block Groups within {radius_km} km of the city center.")

    # 5. Process and Export
    if not subset.empty:
        print("Adding 'node_id' column...")
        
        # Restored the 1 to N reindexing as requested
        subset['node_id'] = range(1, count + 1)
        
        # Reorder columns to make node_id the first column
        cols = ['node_id'] + [col for col in subset.columns if col != 'node_id']
        subset = subset[cols]

        if output_format.lower() == 'shp':
            os.environ['SHAPE_RESTORE_SHX'] = 'YES' 
            subset.to_file(output_file)
            print(f"Success! Saved Shapefile to: {output_file}")
            
        elif output_format.lower() == 'csv':
            # Drop geometry column for standard CSV output
            df_out = pd.DataFrame(subset.drop(columns='geometry'))
            
            # float_format strictly prevents pandas from truncating the lat/lon when saving
            df_out.to_csv(output_file, index=False, float_format='%.6f')
            print(f"Success! Saved CSV to: {output_file}")
            
        else:
            print(f"Error: Unsupported format '{output_format}'. Please use 'shp' or 'csv'.")
            return
        
        # Prevent pandas from rounding decimals in the console printout
        pd.set_option('display.precision', 6)
        print("\nPreview of data:")
        print(subset[['node_id', 'POPULATION', 'LATITUDE', 'LONGITUDE']].head())
    else:
        print("No census points found within that range.")

if __name__ == "__main__":
    # --- CONFIGURATION ---
    CITY_NAME = "Tooele, Tooele County, Utah"
    RADIUS_KM = 13
    CENSUS_URL = "https://www2.census.gov/geo/docs/reference/cenpop2020/blkgrp/CenPop2020_Mean_BG49.txt"
    
    OUTPUT_FORMAT = "csv" # Set to 'shp' for Shapefile or 'csv' for CSV
    OUTPUT_FILE = f"data/nodes/tooele_centroids_{RADIUS_KM}km.{OUTPUT_FORMAT}" 

    # --- EXECUTION ---
    process_census_by_city_radius(CITY_NAME, RADIUS_KM, CENSUS_URL, OUTPUT_FILE, OUTPUT_FORMAT)