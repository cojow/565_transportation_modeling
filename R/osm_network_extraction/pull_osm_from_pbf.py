import requests
import subprocess
import shutil
import math  # Needed for coordinate calculations

def get_city_bounding_box(city_query, buffer_miles=5):
    """
    Fetches the bounding box for a city and expands it by a buffer (in miles).
    """
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        'q': city_query,
        'format': 'json',
        'limit': 1
    }
    headers = {'User-Agent': 'PythonCityExtractor/1.0'}

    try:
        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()
        data = response.json()

        if not data:
            return None

        # Nominatim returns strings: [min_lat, max_lat, min_lon, max_lon]
        bbox_data = data[0]['boundingbox']
        
        # Convert strings to floats so we can do math on them
        min_lat = float(bbox_data[0])
        max_lat = float(bbox_data[1])
        min_lon = float(bbox_data[2])
        max_lon = float(bbox_data[3])

        print(f"Original BBox (Lat/Lon): {min_lat}, {min_lon} to {max_lat}, {max_lon}")

        # --- BUFFER CALCULATION ---
        # 1 degree of latitude is approximately 69 miles
        lat_buffer_deg = buffer_miles / 69.0
        
        # 1 degree of longitude varies based on latitude (approx 69 * cos(lat))
        # We use the city's latitude to calculate the correct width
        avg_lat_radians = math.radians((min_lat + max_lat) / 2)
        lon_buffer_deg = buffer_miles / (69.0 * math.cos(avg_lat_radians))

        print(f"Expanding box by {buffer_miles} miles (~{lat_buffer_deg:.4f} deg lat, ~{lon_buffer_deg:.4f} deg lon)...")

        # Apply the buffer to all sides
        new_min_lat = min_lat - lat_buffer_deg
        new_max_lat = max_lat + lat_buffer_deg
        new_min_lon = min_lon - lon_buffer_deg
        new_max_lon = max_lon + lon_buffer_deg

        # Return in the order osmium expects: (min_lon, min_lat, max_lon, max_lat)
        return (new_min_lon, new_min_lat, new_max_lon, new_max_lat)

    except Exception as e:
        print(f"Error fetching coordinates: {e}")
        return None

def extract_city(input_pbf, output_pbf, city_name, buffer_miles=5):
    # 1. Check if osmium is installed
    if not shutil.which("osmium"):
        print("Error: 'osmium' tool not found.")
        return

    print(f"--- Locating '{city_name}' with {buffer_miles} mile buffer ---")
    bbox = get_city_bounding_box(city_name, buffer_miles)
    
    if not bbox:
        print(f"Could not find coordinates for '{city_name}'.")
        return
    
    # 2. Construct the osmium extract command
    # Formatting to 6 decimal places is plenty for OSM precision
    bbox_str = f"{bbox[0]:.6f},{bbox[1]:.6f},{bbox[2]:.6f},{bbox[3]:.6f}"
    
    print(f"Final Extraction BBox: {bbox_str}")

    cmd = [
        "osmium", "extract",
        "-b", bbox_str,
        input_pbf,
        "-o", output_pbf,
        "--overwrite"
    ]

    print("--- Extracting data... ---")
    try:
        subprocess.run(cmd, check=True, text=True, capture_output=True)
        print("Success! Extraction complete.")
        print(f"Saved to: {output_pbf}")
    except subprocess.CalledProcessError as e:
        print("Error running osmium:")
        print(e.stderr)

if __name__ == "__main__":
    # Configuration
    INPUT_FILE = "data/osm_pbf/utah-260125.osm.pbf"
    CITY_NAME = "Tooele, Tooele County, Utah" #Select City name
    OUTPUT_FILE = "data/osm_pbf/tooele_city_buffered_5_miles.osm.pbf"
    BUFFER_MILES = 5 #Buffer around the city to extract osm data

    extract_city(INPUT_FILE, OUTPUT_FILE, CITY_NAME, BUFFER_MILES)