library(lehdr)
library(dplyr)
library(sf)
library(stringr)

# 1. Load your Shapefile
# Replace 'path/to/shapefile.shp' with your actual file path
shape_data <- st_read("data/tooele_shape_files 2/tooele_pop_centers.shp")

# 2. Prepare the Shapefile: Create GEOID and keep the 'zone' column
# Make sure to replace 'zone' below with the actual column name in your shapefile (e.g. TAZID, ZONE_ID)
shape_lookup <- shape_data %>%
  st_drop_geometry() %>% # We don't need the geometry (polygons) for the table, just the data
  mutate(
    GEOID = paste0(STATEFP, COUNTYFP, TRACTCE, BLKGRPCE)
  ) %>%
  select(GEOID, zone) # Keep only the ID and the Zone column

# 3. Load WAC Data (Same as before)
ut_wac <- grab_lodes(state = "UT", version = "LODES8", lodes_type = "wac", 
                     year = 2023, job_type = "JT00", segment = "S000", agg_geo = "bg")

wac_processed <- ut_wac %>%
  mutate(
    totemp = C000,
    office = CNS09 + CNS10 + CNS11 + CNS12 + CNS13,
    retail = CNS06 + CNS07 + CNS17 + CNS18,
    gvedhs = CNS14 + CNS15 + CNS16 + CNS19 + CNS20,
    manufa = CNS01 + CNS02 + CNS03 + CNS04 + CNS05 + CNS08
  ) %>%
  select(GEOID = w_bg, totemp, manufa, office, gvedhs, retail)

# 4. Merge WAC data with Shapefile Zones
# inner_join does two things:
# 1. Filters out GEOIDs not in your shapefile
# 2. Adds the "zone" column to your data
final_emp_data <- wac_processed %>%
  inner_join(shape_lookup, by = "GEOID")

# View result
print(final_emp_data)
write_csv(final_emp_data, "data/socioeconomic/tooele_employment.csv")