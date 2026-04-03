import subprocess
import shutil
import os

def convert_pbf_to_osm(input_pbf, output_osm):
    """
    Converts a PBF file to an OSM (XML) file using osmium-tool.
    """
    # 1. Check if osmium is installed
    if not shutil.which("osmium"):
        print("Error: 'osmium' tool not found.")
        return

    # 2. Check if input file exists
    if not os.path.exists(input_pbf):
        print(f"Error: Input file '{input_pbf}' not found.")
        return

    print(f"--- Converting {input_pbf} to XML format ---")
    print("Warning: The output file will be significantly larger than the input.")

    # 3. Construct command
    # Syntax: osmium cat input.pbf -o output.osm
    cmd = [
        "osmium", "cat",
        input_pbf,
        "-o", output_osm,
        "--overwrite"
    ]

    try:
        subprocess.run(cmd, check=True)
        print("Success! Conversion complete.")
        print(f"Created: {output_osm}")
        
        # Optional: Compare sizes to show the difference
        pbf_size = os.path.getsize(input_pbf) / (1024 * 1024)
        osm_size = os.path.getsize(output_osm) / (1024 * 1024)
        print(f"Stats: PBF was {pbf_size:.2f} MB. OSM is {osm_size:.2f} MB.")
        
    except subprocess.CalledProcessError as e:
        print("Error running osmium:")
        print(e)

if __name__ == "__main__":
    # Example usage
    # This takes the output from the previous step
    INPUT_FILE = "tooele_city_buffered.osm.pbf" 
    OUTPUT_FILE = "data/osm_pbf/tooele_city.osm"

    convert_pbf_to_osm(INPUT_FILE, OUTPUT_FILE)