import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, LineString
from geopy.geocoders import Nominatim
import xml.etree.ElementTree as ET
import re
import os

# --- CONFIGURATION GENERATORS ---

def generate_use_group_csv(output_csv):
    """Creates the use_group configuration file."""
    print(f"--- Generating Use Group File: {output_csv} ---")
    data = [
        {'mode': 'c', 'description': 'car', 'free_speed_constant': 60},
        {'mode': 't', 'description': 'transit', 'free_speed_constant': 60},
        {'mode': 'b', 'description': 'bike', 'free_speed_constant': 60},
        {'mode': 'p', 'description': 'pedestrian', 'free_speed_constant': 60}
    ]
    pd.DataFrame(data).to_csv(output_csv, index=False)
    print("Success!\n")

def generate_filter_config_csv(output_csv):
    """Creates a configuration file to toggle which OSM tags to keep or drop."""
    print(f"--- Generating Filter Config File: {output_csv} ---")
    data = [
        # Highway Tags (Keep = True means they are allowed in the network)
        {'category': 'highway', 'value': 'motorway', 'keep': True, 'description': 'High-speed restricted access freeway'},
        {'category': 'highway', 'value': 'trunk', 'keep': True, 'description': 'Important roads that are not freeways'},
        {'category': 'highway', 'value': 'primary', 'keep': True, 'description': 'Major arterial roads'},
        {'category': 'highway', 'value': 'secondary', 'keep': True, 'description': 'Minor arterial roads'},
        {'category': 'highway', 'value': 'tertiary', 'keep': True, 'description': 'Collector roads'},
        {'category': 'highway', 'value': 'residential', 'keep': True, 'description': 'Standard residential streets'},
        {'category': 'highway', 'value': 'unclassified', 'keep': True, 'description': 'Minor public roads'},
        {'category': 'highway', 'value': 'motorway_link', 'keep': True, 'description': 'On/off ramps for motorways'},
        {'category': 'highway', 'value': 'trunk_link', 'keep': True, 'description': 'On/off ramps for trunks'},
        {'category': 'highway', 'value': 'primary_link', 'keep': True, 'description': 'Ramps/connectors for primary roads'},
        {'category': 'highway', 'value': 'secondary_link', 'keep': True, 'description': 'Connectors for secondary roads'},
        {'category': 'highway', 'value': 'tertiary_link', 'keep': True, 'description': 'Connectors for tertiary roads'},
        {'category': 'highway', 'value': 'service', 'keep': False, 'description': 'Access roads to buildings, alleys, parking aisles'},
        {'category': 'highway', 'value': 'pedestrian', 'keep': False, 'description': 'Pedestrian-only plazas or malls'},
        {'category': 'highway', 'value': 'footway', 'keep': False, 'description': 'Sidewalks and footpaths'},
        {'category': 'highway', 'value': 'cycleway', 'keep': False, 'description': 'Dedicated bicycle paths'},
        {'category': 'highway', 'value': 'path', 'keep': False, 'description': 'Multi-use paths or dirt trails'},
        {'category': 'highway', 'value': 'steps', 'keep': False, 'description': 'Stairs'},
        {'category': 'highway', 'value': 'track', 'keep': False, 'description': 'Agricultural or forestry tracks'},
        
        # Access Tags (Keep = False means if this tag is present, the link is dropped entirely)
        {'category': 'access', 'value': 'private', 'keep': False, 'description': 'Strictly private access (e.g. gated driveways)'},
        {'category': 'access', 'value': 'no', 'keep': False, 'description': 'No public routing allowed'},
        {'category': 'access', 'value': 'customers', 'keep': False, 'description': 'Restricted to customers only'}
    ]
    pd.DataFrame(data).to_csv(output_csv, index=False)
    print("Success!\n")


# --- HELPER FUNCTIONS ---

def determine_allowed_uses(tags, hw_type):
    """Evaluates OSM tags to determine allowed transportation modes (c, t, b, p)."""
    modes = []
    no_car_types = ['footway', 'cycleway', 'pedestrian', 'path', 'steps', 'corridor', 'elevator', 'track']
    car_banned = tags.get('motor_vehicle') == 'no' or tags.get('motorcar') == 'no' or tags.get('access') in ['private', 'no']
    
    if hw_type not in no_car_types and not car_banned: 
        modes.append('c')
    if 'c' in modes or tags.get('bus') == 'yes' or hw_type in ['bus_guideway', 'busway']: 
        modes.append('t')
    
    no_bike_types = ['motorway', 'motorway_link', 'trunk', 'trunk_link', 'steps', 'corridor']
    if tags.get('bicycle') in ['yes', 'designated'] or (hw_type not in no_bike_types and tags.get('bicycle') != 'no'):
        modes.append('b')
        
    no_ped_types = ['motorway', 'motorway_link', 'trunk', 'trunk_link']
    if tags.get('foot') in ['yes', 'designated'] or (hw_type not in no_ped_types and tags.get('foot') != 'no'):
        modes.append('p')

    return "".join(modes)


# --- CORE PROCESSING FUNCTIONS ---

def get_census_centroids(city_name, radius_miles, census_url):
    print(f"--- Locating '{city_name}' ---")
    geolocator = Nominatim(user_agent="network_model_builder")
    location = geolocator.geocode(city_name)
    if not location: 
        return []

    city_point = Point(location.longitude, location.latitude)
    print(f"City Center: {location.address} | Coords: {city_point}")

    print("\n--- Downloading and Filtering Census Centroids ---")
    df = pd.read_csv(census_url, dtype={'STATEFP': str, 'COUNTYFP': str, 'TRACTCE': str, 'BLKGRPCE': str})
    df['LATITUDE'] = df['LATITUDE'].astype('float64')
    df['LONGITUDE'] = df['LONGITUDE'].astype('float64')

    gdf = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.LONGITUDE, df.LATITUDE), crs="EPSG:4269").to_crs("EPSG:4326")

    target_crs = "EPSG:3857"
    gdf_meter = gdf.to_crs(target_crs)
    city_meter = gpd.GeoSeries([city_point], crs="EPSG:4326").to_crs(target_crs).iloc[0]

    mask = gdf_meter.distance(city_meter) <= (radius_miles * 1609.344)
    subset = gdf.loc[mask].copy()

    centroids_data = []
    for i, (_, row) in enumerate(subset.iterrows(), start=1):
        centroids_data.append({
            'node_id': i, 'zone_id': i, 'x': row['LONGITUDE'], 'y': row['LATITUDE'], 'is_centroid': 1
        })
    return centroids_data


def process_network(osm_file, centroids_data, filter_csv, output_nodes_csv, output_links_csv):
    print(f"\n--- Parsing OSM File: {osm_file} ---")
    
    # 0. Load Filters
    print(f"Loading link filters from {filter_csv}...")
    filter_df = pd.read_csv(filter_csv)
    
    # Create a set of highway types we WANT to keep
    allowed_highways = set(filter_df[(filter_df['category'] == 'highway') & (filter_df['keep'] == True)]['value'])
    # Create a set of access types we WANT to drop
    banned_access = set(filter_df[(filter_df['category'] == 'access') & (filter_df['keep'] == False)]['value'])

    default_speeds = {
        'motorway': 65, 'trunk': 55, 'primary': 45, 'secondary': 35,
        'tertiary': 30, 'residential': 25, 'unclassified': 25, 'service': 15
    }

    # 1. First Pass: Collect all raw OSM nodes
    osm_nodes = {}
    context = ET.iterparse(osm_file, events=('end',))
    for event, elem in context:
        if elem.tag == 'node':
            osm_nodes[elem.attrib['id']] = {'lon': float(elem.attrib['lon']), 'lat': float(elem.attrib['lat'])}
            elem.clear()

    # 2. Second Pass: Collect ways and split into links
    links_data = []
    used_osm_node_ids = set()
    
    context = ET.iterparse(osm_file, events=('end',))
    for event, elem in context:
        if elem.tag == 'way':
            tags = {tag.attrib['k']: tag.attrib['v'] for tag in elem.findall('tag')}
            
            if 'highway' in tags:
                hw_type = tags['highway']
                
                # --- APPLY FILTERS ---
                if hw_type not in allowed_highways:
                    elem.clear()
                    continue
                
                # Check for restrictive access tags (e.g., access=private)
                if 'access' in tags and tags['access'] in banned_access:
                    elem.clear()
                    continue
                if 'motor_vehicle' in tags and tags['motor_vehicle'] in banned_access:
                    elem.clear()
                    continue

                # Directionality
                directed = 1 if tags.get('oneway') == 'yes' else (-1 if tags.get('oneway') == '-1' else 0)

                # Speed Limit
                free_speed = default_speeds.get(hw_type, 25)
                if 'maxspeed' in tags:
                    match = re.search(r'\d+', tags['maxspeed'])
                    if match: 
                        free_speed = int(match.group())

                # Lanes & Logic
                lane_match = re.search(r'\d+', tags.get('lanes', '1'))
                lanes = int(lane_match.group()) if lane_match else 1
                
                capacity = 0
                facility_type = hw_type
                allowed_uses = determine_allowed_uses(tags, hw_type)

                # Break the way down into segments (links)
                nd_refs = [nd.attrib['ref'] for nd in elem.findall('nd')]
                for i in range(len(nd_refs) - 1):
                    start_nd = nd_refs[i]
                    end_nd = nd_refs[i+1]
                    
                    if start_nd in osm_nodes and end_nd in osm_nodes:
                        used_osm_node_ids.add(start_nd)
                        used_osm_node_ids.add(end_nd)
                        
                        start_coords = (osm_nodes[start_nd]['lon'], osm_nodes[start_nd]['lat'])
                        end_coords = (osm_nodes[end_nd]['lon'], osm_nodes[end_nd]['lat'])
                        
                        links_data.append({
                            'osm_from': start_nd, 'osm_to': end_nd,
                            'directed': directed, 'free_speed': free_speed,
                            'lanes': lanes, 'capacity': capacity,
                            'facility_type': facility_type, 'allowed_uses': allowed_uses,
                            'geometry': LineString([start_coords, end_coords])
                        })
            elem.clear()

    # 3. Format Street Nodes and Merge with Centroids
    print("\nMerging Census Centroids with OSM Network...")
    osm_nodes_data = []
    custom_node_mapping = {}
    current_node_id = 10000
    
    for osm_id in used_osm_node_ids:
        custom_node_mapping[osm_id] = current_node_id
        osm_nodes_data.append({
            'node_id': current_node_id, 'zone_id': None, 
            'x': osm_nodes[osm_id]['lon'], 'y': osm_nodes[osm_id]['lat'], 'is_centroid': 0
        })
        current_node_id += 1

    all_nodes_df = pd.DataFrame(centroids_data + osm_nodes_data)

    # 4. Format Links
    links_df = pd.DataFrame(links_data)
    links_df['from_node_id'] = links_df['osm_from'].map(custom_node_mapping)
    links_df['to_node_id'] = links_df['osm_to'].map(custom_node_mapping)
    links_df = links_df.drop(columns=['osm_from', 'osm_to'])
    links_df.insert(0, 'link_id', range(1000, 1000 + len(links_df)))

    links_gdf = gpd.GeoDataFrame(links_df, geometry='geometry', crs="EPSG:4326")
    links_gdf['length_miles'] = links_gdf.to_crs("EPSG:3857").length * 0.000621371
    
    final_link_cols = [
        'link_id', 'from_node_id', 'to_node_id', 'directed', 'length_miles', 
        'free_speed', 'lanes', 'capacity', 'facility_type', 'allowed_uses', 'geometry'
    ]
    links_gdf = links_gdf[final_link_cols]

    # 5. Export Files
    print("\n--- Exporting Final Network ---")
    all_nodes_df.to_csv(output_nodes_csv, index=False, float_format='%.6f')
    links_gdf.to_csv(output_links_csv, index=False)
    print(f"Success! Exported {len(all_nodes_df)} total nodes and {len(links_gdf)} links.")

    
if __name__ == "__main__":
    # --- CONFIGURATION ---
    #Inputs
    CITY_NAME = "Tooele, Tooele County, Utah"
    RADIUS_MILES = 5 #Use the same buffer as was used for the osm file
    CENSUS_URL = "https://www2.census.gov/geo/docs/reference/cenpop2020/blkgrp/CenPop2020_Mean_BG49.txt"
    INPUT_OSM = "data/network/osm_pbf/tooele_city.osm" 

    #Outputs
    OUTPUT_NODES = "data/network/nodes/nodes.csv"
    OUTPUT_LINKS = "data/network/links/links.csv"
    OUTPUT_USES = "data/network/mode/use_group.csv"
    OUTPUT_FILTERS = "data/network/mode/filter_config.csv"



    # --- EXECUTION ---
   # 1. Generate config files ONLY if they don't already exist
    if not os.path.exists(OUTPUT_USES):
        generate_use_group_csv(OUTPUT_USES)
    else:
        print(f"Found existing '{OUTPUT_USES}', skipping generation.")

    if not os.path.exists(OUTPUT_FILTERS):
        generate_filter_config_csv(OUTPUT_FILTERS) # Generates the template
    else:
        print(f"Found existing '{OUTPUT_FILTERS}', applying custom rules.")
    
    # 2. Get the Centroids (Population Centers)
    centroids = get_census_centroids(CITY_NAME, RADIUS_MILES, CENSUS_URL)
    
    # 3. Build and merge the full network
    process_network(INPUT_OSM, centroids, OUTPUT_FILTERS, OUTPUT_NODES, OUTPUT_LINKS)
