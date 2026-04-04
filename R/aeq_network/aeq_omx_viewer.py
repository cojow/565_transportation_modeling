import os
import numpy as np
import pandas as pd
import openmatrix as omx

def export_omx_to_csv(filepath):
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return
        
    print(f"--- Unpacking: {filepath} ---")
    skims = omx.open_file(filepath, 'r')
    
    # 1. Retrieve the Zone Labels (Lookup tables)
    mappings = skims.list_mappings()
    if not mappings:
        print("No zone lookup tables found! Using default row/column numbers.")
        zones = range(skims.shape()[0])
    else:
        # Grab the primary mapping (AequilibraE uses 'main_index', others use 'roots_taz')
        lookup_name = mappings[0]
        print(f"Applying zone labels from lookup table: '{lookup_name}'")
        mapping_dict = skims.mapping(lookup_name)
        
        # Sort the zone IDs by their matrix index so they align perfectly with the data array
        zones = [zone_id for zone_id, idx in sorted(mapping_dict.items(), key=lambda x: x[1])]

    # 2. Extract and Export Each Matrix
    base_name = os.path.splitext(os.path.basename(filepath))[0]
    
    for matrix_name in skims.list_matrices():
        print(f"  -> Exporting '{matrix_name}' matrix to CSV...")
        
        # Load the binary matrix into memory
        matrix_data = np.array(skims[matrix_name])
        
        # Convert it to a Pandas DataFrame using our Zone labels for rows and columns
        df = pd.DataFrame(matrix_data, index=zones, columns=zones)
        
        # Save it to Excel-readable CSV
        out_name = f"{base_name}_{matrix_name}.csv"
        df.to_csv(out_name)
        print(f"     Saved as: {out_name}")
        
    skims.close()
    print("Done!\n")

# Run the unpacker on both of your matrices
export_omx_to_csv('data/network/aeq_skim_time.omx')
export_omx_to_csv('data/omx_files/shortest_path_time.omx')