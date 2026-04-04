import os
import sys
from aequilibrae.project import Project
from aequilibrae.parameters import Parameters

# 1. BULLETPROOF SPATIALITE CONFIGURATION
p = Parameters()

# Dynamically locate Conda's SpatiaLite extension
spatialite_path = os.path.join(sys.prefix, 'lib', 'mod_spatialite.dylib')

if not os.path.exists(spatialite_path):
    print("CRITICAL ERROR: SpatiaLite is missing from your Conda environment!")
    print(f"Expected location: {spatialite_path}")
    sys.exit(1)

# Force AequilibraE to use the global config directory
p.parameters['system']['spatialite_path'] = spatialite_path
global_config_dir = os.path.expanduser('~/.config/aequilibrae')
os.makedirs(global_config_dir, exist_ok=True)
p.file = os.path.join(global_config_dir, 'parameters.yml')
p.write_back()

print(f"Successfully locked SpatiaLite path to: {spatialite_path}")

# 2. SETUP AND CREATE THE BLANK PROJECT DATABASE
project_path = os.path.join(os.getcwd(), "utah_network_project")

# Clean up any broken previous attempts
if os.path.exists(project_path):
    print(f"Removing old project folder at {project_path}...")
    import shutil
    shutil.rmtree(project_path)

print("Building fresh AequilibraE SpatiaLite database...")
project = Project()

# This command executes the table creations and spatial triggers
project.new(project_path)

print(f"\nSUCCESS! Blank database created at: {os.path.join(project_path, 'project_database.sqlite')}")
print("Ready for data import.")
project.close()