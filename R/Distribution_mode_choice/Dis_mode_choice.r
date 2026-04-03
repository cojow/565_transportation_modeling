library(omxr)
library(tidyverse)
library(rhdf5)

# 1. Define File Paths
time_omx_path   <- "data/omx_files/shortest_path_time.omx"
length_omx_path <- "data/omx_files/shortest_path_length.omx"
attr_file_path  <- "data/prod_attr/tooele_trip_attractions_log.csv"
prod_file_path  <- "data/arod_attr/tooele_total_trips_per_zone.csv"
output_csv_path <- "data/dis_mode_choice/final_distributed_trips_by_mode.csv"
output_omx_path <- "data/omx_files/final_distributed_trips.omx"

# 2. Read the Input Data
time_matrix    <- read_omx(time_omx_path, "cost")
length_matrix  <- read_omx(length_omx_path, "cost") 
attractions_df <- read_csv(attr_file_path)
productions_df <- read_csv(prod_file_path)

# 3. Coordinate Zone Numbers via Direct HDF5 Read
actual_zones <- as.vector(rhdf5::h5read(time_omx_path, "lookup/roots_taz"))

rownames(time_matrix) <- actual_zones
colnames(time_matrix) <- actual_zones

rownames(length_matrix) <- actual_zones
colnames(length_matrix) <- actual_zones

# 4. Convert Matrices to Long Dataframes
time_df <- time_matrix %>%
  as.data.frame() %>%
  rownames_to_column(var = "From") %>%
  pivot_longer(cols = -From, names_to = "To", values_to = "time") %>%
  mutate(From = as.numeric(From), To = as.numeric(To))

length_df <- length_matrix %>%
  as.data.frame() %>%
  rownames_to_column(var = "From") %>%
  pivot_longer(cols = -From, names_to = "To", values_to = "length_ft") %>%
  mutate(
    From = as.numeric(From), 
    To = as.numeric(To),
    # 3 mph * 5280 ft/mile / 60 mins/hr = 264 ft/min
    nm_time = length_ft / 264,
    dist_miles = length_ft / 5280
  )

# 5. Process Utilities, Logsums, and Attractions
travel_times_df <- time_df %>%
  # Join the time and length dataframes together
  left_join(length_df, by = c("From", "To")) %>%
  mutate(

    # --- Utilities (U) ---
    u_HBW_DA = 0      - (0.0021  * time),
    u_HBW_CP = -3.261  - (0.0021 * time),
    u_HBW_NM = -2.695 - (0.0021 * nm_time),
    
    u_HBS_DA = -0 - (0.007 * time),
    u_HBS_CP = -1.247  - (0.007 * time),
    u_HBS_NM = -2.940 - (0.004 * nm_time),
    
    u_HBO_DA = -0 - (0.007 * time),
    u_HBO_CP = -1.062 - (0.007 * time),
    u_HBO_NM = -1.310  - (0.007 * nm_time),
    
    u_NHB_DA = -0   - (0.035 * time),
    u_NHB_CP = -0.839  - (0.035 * time),
    u_NHB_NM = -0.257  - (0.035 * nm_time),
    
    # --- Mode Choice Logsums (MCLS) ---
    MCLS_HBW = log(exp(u_HBW_DA) + exp(u_HBW_CP) + exp(u_HBW_NM)),
    MCLS_HBS = log(exp(u_HBS_DA) + exp(u_HBS_CP) + exp(u_HBS_NM)),
    MCLS_HBO = log(exp(u_HBO_DA) + exp(u_HBO_CP) + exp(u_HBO_NM)),
    MCLS_NHB = log(exp(u_NHB_DA) + exp(u_NHB_CP) + exp(u_NHB_NM))
  ) %>%
  
  # Join Attractions Data (by Destination)
  left_join(attractions_df, by = c("To" = "Zone")) %>%
  mutate(

    v_HBW = log(pmax(HBW_attr, 0.0001))   + MCLS_HBW +((-0.0005*(dist_miles^5))+((0.0066+0.0063)*(dist_miles^4))-((0.0632+0.0611)*(dist_miles^3))+((0.2623+0.2622)*(dist_miles^2))-((0.4517+0.4653)*(dist_miles))+(0.199+0.11858)),
    v_HBS = log(pmax(HBSHP_attr, 0.0001)) + MCLS_HBS +((-0.0006*(dist_miles^5))+((0.0081+0.0068)*(dist_miles^4))-((0.0783+0.0651)*(dist_miles^3))+((0.329+0.2687)*(dist_miles^2))-((0.549+0.4379)*(dist_miles))+(0.2217+0.1714)),
    v_HBO = log(pmax(HBO_attr, 0.0001))   + MCLS_HBO +((-0.0005*(dist_miles^5))+((0.0061+0.0067)*(dist_miles^4))-((0.0579+0.0622)*(dist_miles^3))+((0.2427+0.2512)*(dist_miles^2))-((0.427+0.4201)*(dist_miles))+(0.2102+0.2138)),
    v_NHB = log(pmax(NHB_attr, 0.0001))   + MCLS_NHB +(((-0.002+0.0007)*(dist_miles^5))+((0.0503-0.0138)*(dist_miles^4))+((-0.4320+0.082)*(dist_miles^3))+((1.5602-0.1438)*(dist_miles^2))+((-2.3024+0.0289)*(dist_miles))+(0.8979+0.0741)),

    # Calculate exponentials for the destination choice formula
    exp_v_HBW = exp(v_HBW),
    exp_v_HBS = exp(v_HBS),
    exp_v_HBO = exp(v_HBO),
    exp_v_NHB = exp(v_NHB)
  )


# 6. Distribute Trips using Productions
distributed_trips_df <- travel_times_df %>%
  # 1. Group by Origin to calculate the denominator
  group_by(From) %>%
  mutate(
    sum_exp_HBW = sum(exp_v_HBW, na.rm = TRUE),
    sum_exp_HBS = sum(exp_v_HBS, na.rm = TRUE),
    sum_exp_HBO = sum(exp_v_HBO, na.rm = TRUE),
    sum_exp_NHB = sum(exp_v_NHB, na.rm = TRUE)
  ) %>%
  ungroup() %>%
  
  # Join Productions Data (by Origin)
  left_join(productions_df, by = c("From" = "Zone")) %>%
  mutate(
    # Use the pre-calculated sum_exp_ columns! DO NOT use sum() here.
    T_HBW = HBW_trips   * (exp_v_HBW / sum_exp_HBW),
    T_HBS = HBSHP_trips * (exp_v_HBS / sum_exp_HBS), 
    T_HBO = HBO_trips   * (exp_v_HBO / sum_exp_HBO),
    T_NHB = NHB_trips   * (exp_v_NHB / sum_exp_NHB)
  )
# 7. Apply Mode Choice Probabilities (The 12 Combinations)
final_trips_df <- distributed_trips_df %>%
  mutate(
    T_HBW_DA = T_HBW * (exp(u_HBW_DA) / exp(MCLS_HBW)),
    T_HBW_CP = T_HBW * (exp(u_HBW_CP) / exp(MCLS_HBW)),
    T_HBW_NM = T_HBW * (exp(u_HBW_NM) / exp(MCLS_HBW)),
    
    T_HBS_DA = T_HBS * (exp(u_HBS_DA) / exp(MCLS_HBS)),
    T_HBS_CP = T_HBS * (exp(u_HBS_CP) / exp(MCLS_HBS)),
    T_HBS_NM = T_HBS * (exp(u_HBS_NM) / exp(MCLS_HBS)),
    
    T_HBO_DA = T_HBO * (exp(u_HBO_DA) / exp(MCLS_HBO)),
    T_HBO_CP = T_HBO * (exp(u_HBO_CP) / exp(MCLS_HBO)),
    T_HBO_NM = T_HBO * (exp(u_HBO_NM) / exp(MCLS_HBO)),
    
    T_NHB_DA = T_NHB * (exp(u_NHB_DA) / exp(MCLS_NHB)),
    T_NHB_CP = T_NHB * (exp(u_NHB_CP) / exp(MCLS_NHB)),
    T_NHB_NM = T_NHB * (exp(u_NHB_NM) / exp(MCLS_NHB))
  ) %>%
  select(From, To, time, length_ft, nm_time, starts_with("T_")) %>%
  arrange(From, To)

# 8. Export to CSV
write_csv(final_trips_df, output_csv_path)

# 9. Export to OMX 
rhdf5::h5closeAll()

if (file.exists(output_omx_path)) {
  file.remove(output_omx_path)
}

num_zones <- length(actual_zones)
create_omx(output_omx_path, numrows = num_zones, numcols = num_zones)

mode_cols <- c("T_HBW_DA", "T_HBW_CP", "T_HBW_NM",
               "T_HBS_DA", "T_HBS_CP", "T_HBS_NM",
               "T_HBO_DA", "T_HBO_CP", "T_HBO_NM",
               "T_NHB_DA", "T_NHB_CP", "T_NHB_NM")

for (mode in mode_cols) {
  wide_matrix <- final_trips_df %>%
    select(From, To, all_of(mode)) %>%
    pivot_wider(names_from = To, values_from = all_of(mode)) %>%
    arrange(From) %>%
    select(-From) %>%
    as.matrix()
  
  rownames(wide_matrix) <- NULL
  colnames(wide_matrix) <- NULL
  
  write_omx(file = output_omx_path, matrix = wide_matrix, name = mode)
}

write_lookup(file = output_omx_path, lookup_v = actual_zones, name = "roots_taz")
write_lookup(file = output_omx_path, lookup_v = actual_zones, name = "leafs_taz")

rhdf5::h5closeAll()

print("Processing complete. Files cleanly exported.")