import os
import sys
import numpy as np
import pandas as pd
from aequilibrae.project import Project
from aequilibrae.parameters import Parameters
from aequilibrae.paths import NetworkSkimming

"""Steps for running aequilibrae (Macbook)

1. Install C++ stuff in your terminal
# Install Homebrew (if not done already)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install LLVM and SpatiaLite
brew install llvm libspatialite

# Set compilers to use LLVM from Homebrew
export CXX=/opt/homebrew/opt/llvm/bin/clang++
export CC=/opt/homebrew/opt/llvm/bin/clang

# Link SpatiaLite
export DYLD_LIBRARY_PATH=/opt/homebrew/lib:$DYLD_LIBRARY_PATH

# Increase the limit for open files (required for some matrix operations)
ulimit -n 10240

2. Create enviroment and install
# Conda enviroment (or another sone)

# Make sure these libraries are installed
conda install -c conda-forge numpy pandas libspatialite openmatrix

# Install the package
pip install aequilibrae

# Verify
import aequilibrae
print(aequilibrae.__version__)

# Make sure link and node files are in the correct format. If made using "network_creator.py", then it will be.
If you didn't, look at the example links and nodes files. 

# Run the code. Make sure the link and node paths reflect the correct files. 

"""
# Configure paths
links_path = "data/network/links/links.csv"
nodes_path = "data/network/nodes/nodes.csv"


# 1. SPATIALITE CONFIGURATION
p = Parameters()
spatialite_path = os.path.join(sys.prefix, 'lib', 'mod_spatialite.dylib')

if not os.path.exists(spatialite_path):
    print("CRITICAL ERROR: SpatiaLite is missing from your Conda environment!")
    sys.exit(1)

p.parameters['system']['spatialite_path'] = spatialite_path
global_config_dir = os.path.expanduser('~/.config/aequilibrae')
os.makedirs(global_config_dir, exist_ok=True)
p.file = os.path.join(global_config_dir, 'parameters.yml')
p.write_back()

# 2. SETUP PROJECT
project_path = os.path.join(os.getcwd(), "aequilibrae_network_projects")
if os.path.exists(project_path):
    import shutil
    shutil.rmtree(project_path)

project = Project()
project.new(project_path)

# 3. LOAD DATA
print("Loading CSVs...")
links_df = pd.read_csv(links_path)
nodes_df = pd.read_csv(nodes_path)

centroids = nodes_df[nodes_df['is_centroid'] == 1]['node_id'].to_numpy(dtype=np.int64)

# 4. ADD CUSTOM FIELDS
links = project.network.links
links.fields.add("free_flow_time", "Time in minutes")
links.fields.add("source_id", "Original link ID")
links.refresh_fields()

# 5. FAST SQLITE IMPORT 
print(f"Importing {len(links_df)} links via fast SQLite bulk insertion...")

with project.db_connection_spatial as conn:
    cursor = conn.cursor()
    
    # 5a. Inject Exact Modes 
    cursor.executemany("""
        INSERT OR IGNORE INTO modes (mode_id, mode_name, description) 
        VALUES (?, ?, ?)
    """, [
        ('c', 'car', 'All motorized vehicles'),
        ('t', 'transit', 'Transit vehicles'),
        ('w', 'walk', 'Walk'),
        ('b', 'bicycle', 'Bicycle'),
        ('p', 'pedestrian', 'Custom Pedestrian')
    ])
    
    # 5b. Inject Exact Link Types 
    unique_facility_types = links_df['facility_type'].dropna().unique()
    available_chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789" 
    
    link_type_data = [
        ('y', 'default', 'Default link type', 900, 2),
        ('z', 'centroid_connector', 'VIRTUAL centroid connectors only', 10000, 10)
    ]
    
    for i, lt in enumerate(unique_facility_types):
        # We assign a 1-char ID for the primary key, but the string is what matters!
        link_type_data.append((available_chars[i], str(lt), str(lt), 900, 2))
        
    cursor.executemany("""
        INSERT OR IGNORE INTO link_types (link_type_id, link_type, description, lane_capacity, lanes) 
        VALUES (?, ?, ?, ?, ?)
    """, link_type_data)

    # 5c. Insert Nodes
    node_data = []
    for _, row in nodes_df.iterrows():
        wkt_geom = f"POINT ({row['x']} {row['y']})"
        is_cent = int(row['is_centroid']) if pd.notna(row['is_centroid']) else 0
        node_data.append((int(row['node_id']), is_cent, wkt_geom))
        
    cursor.executemany("""
        INSERT INTO nodes (node_id, is_centroid, geometry) 
        VALUES (?, ?, ST_GeomFromText(?, 4326))
    """, node_data)

    # 5d. Prepare and Clean Links
    link_data = []
    valid_modes = set('ctbpw')
    
    for _, row in links_df.iterrows():
        speed = max(row['free_speed'], 1) 
        fft = (row['length_miles'] / speed) * 60
        
        # Sanitize Modes
        raw_mode = str(row['allowed_uses']).lower()
        clean_mode = "".join(sorted(list(set(char for char in raw_mode if char in valid_modes))))
        if not clean_mode:
            clean_mode = 'c' 
            
        # SANITIZE LINK TYPES (THE FIX)
        # We pass the full string name, NOT the 1-character ID. 
        # If the string is missing/NaN, we pass the word 'default'
        raw_type = row['facility_type']
        mapped_type = str(raw_type) if pd.notna(raw_type) else 'default'
            
        link_data.append((
            int(row['link_id']),
            int(row['from_node_id']),
            int(row['to_node_id']),
            int(row['directed']),
            float(row['length_miles']),
            clean_mode,
            mapped_type,  # <--- Passing the full string!
            int(row['link_id']),
            float(fft),
            str(row['geometry'])
        ))

    # 5e. Insert Links
    cursor.executemany("""
        INSERT INTO links 
        (link_id, a_node, b_node, direction, distance, modes, link_type, source_id, free_flow_time, geometry) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ST_GeomFromText(?, 4326))
    """, link_data)

    conn.commit()

# Refresh AequilibraE's memory
project.network.nodes.refresh()
project.network.links.refresh()

# 6. RUN SKIMS
print("Building graph and computing skims...")
project.network.build_graphs()

# Get the 'car' graph
graph = project.network.graphs['c']
graph.set_graph("free_flow_time")
graph.set_skimming(["free_flow_time", "distance"])
graph.prepare_graph(centroids)

skm = NetworkSkimming(graph)
skm.execute()

# 7. EXPORT
output_name = "aeq_skim_time.omx"
output_path = "data/network/aeq_skim_time.omx"
skm.results.skims.export(output_path)
print(f"Successfully generated {output_name}!")
project.close()