import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, LineString
from geopy.geocoders import Nominatim
import xml.etree.ElementTree as ET
import networkx as nx
import math
import re
import os

# --- CONFIGURATION GENERATORS ---

def generate_use_group_csv(output_csv):
    """Creates the use_group configuration file."""
    print(f"--- Generating Use Group File: {output_csv} ---")
    data = [
        {'mode': 'c', 'description': 'car', 'free_speed_constant': 60},
        {'mode': 't', 'description': 'transit', 'free_speed_constant': 60},
        {'mode': 'b', 'description': 'bike', 'free_speed_constant': 12},
        {'mode': 'p', 'description': 'pedestrian', 'free_speed_constant': 4}
    ]
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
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

def generate_centroid_connectors(centroids_data, osm_nodes_data):
    """Generates two connector links per centroid on opposite sides to prevent stacking."""
    print("\n--- Generating Centroid Connectors ---")
    
    c_df = pd.DataFrame(centroids_data)
    n_df = pd.DataFrame(osm_nodes_data)

    # Project to Web Mercator (EPSG:3857) for accurate spatial distance/angle checks
    c_gdf = gpd.GeoDataFrame(c_df, geometry=gpd.points_from_xy(c_df['x'], c_df['y']), crs="EPSG:4326").to_crs("EPSG:3857")
    n_gdf = gpd.GeoDataFrame(n_df, geometry=gpd.points_from_xy(n_df['x'], n_df['y']), crs="EPSG:4326").to_crs("EPSG:3857")

    connectors = []

    for _, c_row in c_gdf.iterrows():
        c_geom = c_row.geometry
        c_node_id = c_row['node_id']

        # Calculate distances to all street nodes
        distances = n_gdf.distance(c_geom)
        
        # Get the 50 closest street nodes to test for angular difference
        closest_idxs = distances.nsmallest(50).index

        # Always connect to the absolute closest node
        n1_idx = closest_idxs[0]
        n1_geom = n_gdf.loc[n1_idx].geometry

        # Calculate angle of the trajectory from centroid to 1st node
        a1 = math.degrees(math.atan2(n1_geom.y - c_geom.y, n1_geom.x - c_geom.x))

        # Find 2nd node that is at least 90 degrees apart from the 1st
        n2_idx = closest_idxs[1] # Default fallback
        for cand_idx in closest_idxs[1:]:
            cand_geom = n_gdf.loc[cand_idx].geometry
            a2 = math.degrees(math.atan2(cand_geom.y - c_geom.y, cand_geom.x - c_geom.x))
            
            # Check angular difference
            diff = abs(a1 - a2) % 360
            if diff > 180:
                diff = 360 - diff
            
            if diff >= 90:
                n2_idx = cand_idx
                break

        # Create the two links (Need original Lat/Lon for the final output LineString)
        c_lon_lat = (c_row['x'], c_row['y'])
        n1_lon_lat = (n_df.loc[n1_idx, 'x'], n_df.loc[n1_idx, 'y'])
        n2_lon_lat = (n_df.loc[n2_idx, 'x'], n_df.loc[n2_idx, 'y'])

        for target_coords, target_node_id in zip([n1_lon_lat, n2_lon_lat], [n_df.loc[n1_idx, 'node_id'], n_df.loc[n2_idx, 'node_id']]):
            connectors.append({
                'from_node_id': c_node_id,
                'to_node_id': target_node_id,
                'directed': 0,
                'free_speed': 60,
                'lanes': 10,
                'capacity': 0,
                'facility_type': 'connector',
                'allowed_uses': 'ctbp', # All modes
                'geometry': LineString([c_lon_lat, target_coords])
            })

    print(f"Created {len(connectors)} connectors for {len(c_df)} centroids.")
    return connectors

def fix_network_islands(osm_nodes_data, osm_links_df):
    """Identifies disconnected network islands and connects them to the main network."""
    print("\n--- Identifying and Fixing Network Islands ---")
    
    # 1. Build an Undirected Graph to find raw connectivity
    G = nx.from_pandas_edgelist(osm_links_df, 'from_node_id', 'to_node_id')
    
    # 2. Find all connected components (groupings of connected nodes)
    components = list(nx.connected_components(G))
    components.sort(key=len, reverse=True) # Sort by size (largest first)
    
    if len(components) <= 1:
        print("Network is already 100% fully connected!")
        return osm_links_df
        
    main_component = components[0]
    print(f"Found {len(components) - 1} disconnected pieces (islands).")
    print(f"Main network has {len(main_component)} nodes. Linking islands...")

    # 3. Prepare spatial data for nearest-neighbor calculation
    nodes_df = pd.DataFrame(osm_nodes_data)
    nodes_gdf = gpd.GeoDataFrame(
        nodes_df, 
        geometry=gpd.points_from_xy(nodes_df['x'], nodes_df['y']),
        crs="EPSG:4326"
    ).to_crs("EPSG:3857") # Project to metric for accurate distance

    main_nodes_gdf = nodes_gdf[nodes_gdf['node_id'].isin(main_component)]
    new_synthetic_links = []
    
    # 4. Connect each island
    for i, island in enumerate(components[1:]):
        island_nodes_gdf = nodes_gdf[nodes_gdf['node_id'].isin(island)]
        
        # Use GeoPandas spatial join to find the absolute closest main node to any node on this island
        closest = gpd.sjoin_nearest(island_nodes_gdf, main_nodes_gdf, distance_col='dist')
        
        # Sort by distance and pick the top one
        closest_pair = closest.sort_values(by='dist').iloc[0]
        
        from_node = closest_pair['node_id_left']
        to_node = closest_pair['node_id_right']
        
        # Get original Lat/Lon coordinates for the LineString geometry
        from_row = nodes_df[nodes_df['node_id'] == from_node].iloc[0]
        to_row = nodes_df[nodes_df['node_id'] == to_node].iloc[0]
        
        new_synthetic_links.append({
            'from_node_id': from_node,
            'to_node_id': to_node,
            'directed': 0, # Make it two-way so cars don't get trapped
            'free_speed': 25, 
            'lanes': 1,
            'capacity': 0,
            'facility_type': 'synthetic_recovery', # Easily identifiable flag
            'allowed_uses': 'ctbp',
            'geometry': LineString([(from_row['x'], from_row['y']), (to_row['x'], to_row['y'])])
        })
        
    print(f"Generated {len(new_synthetic_links)} synthetic recovery links.")
    
    # 5. Merge the new links with the existing network
    new_links_df = pd.DataFrame(new_synthetic_links)
    updated_links_df = pd.concat([osm_links_df, new_links_df], ignore_index=True)
    
    return updated_links_df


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
    
    allowed_highways = set(filter_df[(filter_df['category'] == 'highway') & (filter_df['keep'] == True)]['value'])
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
                
                if 'access' in tags and tags['access'] in banned_access:
                    elem.clear()
                    continue
                if 'motor_vehicle' in tags and tags['motor_vehicle'] in banned_access:
                    elem.clear()
                    continue

                directed = 1 if tags.get('oneway') == 'yes' else (-1 if tags.get('oneway') == '-1' else 0)

                free_speed = default_speeds.get(hw_type, 25)
                if 'maxspeed' in tags:
                    match = re.search(r'\d+', tags['maxspeed'])
                    if match: 
                        free_speed = int(match.group())

                lane_match = re.search(r'\d+', tags.get('lanes', '1'))
                lanes = int(lane_match.group()) if lane_match else 1
                
                capacity = 0
                facility_type = hw_type
                allowed_uses = determine_allowed_uses(tags, hw_type)

                # Break the way down into segments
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
    print("\nFormatting Nodes...")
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

    # Generate Centroid Connectors
    connector_links_data = generate_centroid_connectors(centroids_data, osm_nodes_data)

    # 4. Format Links
    
    # 4a. Connectors (ID starts at 1)
    connector_links_df = pd.DataFrame(connector_links_data)
    connector_links_df.insert(0, 'link_id', range(1, 1 + len(connector_links_df)))
    
    # 4b. Physical OSM Network Links
    osm_links_df = pd.DataFrame(links_data)
    osm_links_df['from_node_id'] = osm_links_df['osm_from'].map(custom_node_mapping)
    osm_links_df['to_node_id'] = osm_links_df['osm_to'].map(custom_node_mapping)
    osm_links_df = osm_links_df.drop(columns=['osm_from', 'osm_to'])
    
    # --- ISLAND FIXER INTEGRATION ---
    # Fix disconnected pieces of the network before setting final IDs
    osm_links_df = fix_network_islands(osm_nodes_data, osm_links_df)
    
    # Assign link IDs starting safely above the connector IDs
    start_osm_id = max(1000, len(connector_links_df) + 1)
    osm_links_df.insert(0, 'link_id', range(start_osm_id, start_osm_id + len(osm_links_df)))

    # Combine both link types
    all_links_df = pd.concat([connector_links_df, osm_links_df], ignore_index=True)

    # Calculate final Link Lengths
    links_gdf = gpd.GeoDataFrame(all_links_df, geometry='geometry', crs="EPSG:4326")
    links_gdf['length_miles'] = links_gdf.to_crs("EPSG:3857").length * 0.000621371
    
    final_link_cols = [
        'link_id', 'from_node_id', 'to_node_id', 'directed', 'length_miles', 
        'free_speed', 'lanes', 'capacity', 'facility_type', 'allowed_uses', 'geometry'
    ]
    links_gdf = links_gdf[final_link_cols]

    # 5. Export Files
    print("\n--- Exporting Final Network ---")
    all_nodes_df = pd.DataFrame(centroids_data + osm_nodes_data)
    
    os.makedirs(os.path.dirname(output_nodes_csv), exist_ok=True)
    os.makedirs(os.path.dirname(output_links_csv), exist_ok=True)
    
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