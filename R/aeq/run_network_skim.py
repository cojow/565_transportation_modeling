import os
import pandas as pd
import geopandas as gpd
from shapely import wkt
import numpy as np
from aequilibrae.project import Project
from aequilibrae.parameters import Parameters
from aequilibrae.paths import PathResults, NetworkSkimming

# 1. In-Memory SpatiaLite Config (for Mac/Conda)
p = Parameters()
p.parameters['system']['spatialite_path'] = 'mod_spatialite'

# 2. Load the CSV Data
print("Loading CSV files...")
nodes_df = pd.read_csv("nodes.csv")
links_df = pd.read_csv("links.csv")

# 3. Clean and Format Nodes
# AequilibraE needs 'node_id', 'x', and 'y' (yours already match)
# We convert X/Y to a Shapely point geometry for the spatial database
nodes_gdf = gpd.GeoDataFrame(
    nodes_df, 
    geometry=gpd.points_from_xy(nodes_df.x, nodes_df.y),
    crs="EPSG:4326" # Assuming standard GPS coordinates
)

# Extract centroids dynamically using your `is_centroid` column!
centroids = nodes_df[nodes_df['is_centroid'] == 1]['node_id'].to_numpy(dtype=np.int64)

# 4. Clean and Format Links
# Rename your columns to AequilibraE standards
links_df.rename(columns={
    'from_node_id': 'a_node',
    'to_node_id': 'b_node',
    'allowed_uses': 'modes',
    'length_miles': 'distance',
    'directed': 'direction'
}, inplace=True)

# Calculate an impedance/cost field (Time in minutes)
# Time = (Distance / Speed) * 60
links_df['free_flow_time'] = (links_df['distance'] / links_df['free_speed']) * 60

# Convert the text "LINESTRING(...)" into actual map geometry
links_df['geometry'] = links_df['geometry'].apply(wkt.loads)
links_gdf = gpd.GeoDataFrame(links_df, geometry='geometry', crs="EPSG:4326")

# 5. Create a New AequilibraE Project
project_path = os.path.join(os.getcwd(), "utah_custom_network")
if os.path.exists(project_path):
    import shutil
    shutil.rmtree(project_path) # Clean up old runs for testing

project = Project()
project.new(project_path)

# 6. Add your formatted DataFrames to the network
print("Building AequilibraE network from GeoDataFrames...")
project.network.add_nodes(nodes_gdf)
project.network.add_links(links_gdf)

# 7. Run Skims on your custom network!
print("Preparing graph and running skims...")
project.network.build_graphs()
graph = project.network.graphs['c'] # 'c' matches the 'c' in your 'ctbp' string
graph.set_graph("free_flow_time")
graph.set_skimming(["free_flow_time", "distance"])

graph.prepare_graph(centroids)

skm = NetworkSkimming(graph)
skm.execute()

# Export the results
skm.results.skims.export("utah_skims.omx")
print("Successfully generated utah_skims.omx!")

project.close()