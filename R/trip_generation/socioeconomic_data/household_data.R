library(tidyverse)
library(tidycensus)
library(sf)

# --- 1. Load Spatial Lookup ---
centroids <- st_read("data/tooele_shape_files 2/tooele_pop_centers.shp")

centroid_geoids <- centroids %>%
  st_drop_geometry() %>%
  mutate(
    STATEFP  = str_pad(STATEFP, 2, pad = "0"),
    COUNTYFP = str_pad(COUNTYFP, 3, pad = "0"),
    TRACTCE  = str_pad(TRACTCE, 6, pad = "0"),
    BLKGRPCE = str_pad(BLKGRPCE, 1, pad = "0"),
    GEOID = paste0(STATEFP, COUNTYFP, TRACTCE, BLKGRPCE)
  ) %>%
  pull(GEOID)

# --- 2. Block Group Calculation ---
bg_hh <- get_acs(geography = "block group", table = "B11016", 
                 state = "UT", county = "TOOELE", year = 2024) %>%
  filter(GEOID %in% centroid_geoids)

bg <- bg_hh %>%
  mutate(
    hhname = case_when(
      variable == "B11016_001" ~ "total",
      variable == "B11016_010" ~ "hh1",
      variable %in% c("B11016_003", "B11016_011") ~ "hh2",
      variable %in% c("B11016_004", "B11016_012") ~ "hh3",
      variable %in% paste0("B11016_", c("005","006", "007", "008", "009",
                                        "013", "014", "015", "016")) ~ "hh4",
      TRUE ~ "other")
  ) %>%
  filter(hhname != "other") %>%
  select(GEOID, hhsize = hhname, estimate) %>%
  group_by(GEOID, hhsize) %>%
  summarize(estimate = sum(estimate, na.rm = TRUE), .groups = "drop")

# --- 3. Tract Level Proportions (Updated for 3+ Vehicles) ---
tract_hh_veh <- get_acs(geography = "tract", table = "B08201", 
                        state = "UT", county = "TOOELE", year = 2024)

tract_probs <- tract_hh_veh %>%
  mutate(
    hhsize = case_when(
      variable %in% paste0("B08201_00", 2:6) ~ "hh1",
      variable %in% paste0("B08201_00", 7:9) | variable == "B08201_010" | variable == "B08201_011" ~ "hh2",
      variable %in% paste0("B08201_01", 2:6) ~ "hh3",
      variable %in% paste0("B08201_01", 7:9) | variable %in% paste0("B08201_02", 0:1) ~ "hh4",
      TRUE ~ "total"
    ),
    vehicles = case_when(
      variable %in% c("B08201_002", "B08201_007", "B08201_012", "B08201_017") ~ "veh0",
      variable %in% c("B08201_003", "B08201_008", "B08201_013", "B08201_018") ~ "veh1",
      variable %in% c("B08201_004", "B08201_009", "B08201_014", "B08201_019") ~ "veh2",
      # COMBINING VEH3 and VEH4 into VEH3PLUS
      variable %in% c("B08201_005", "B08201_010", "B08201_015", "B08201_020",
                      "B08201_006", "B08201_011", "B08201_016", "B08201_021") ~ "veh3plus",
      TRUE ~ "check"
    )
  ) %>%
  filter(hhsize != "total", vehicles != "check") %>%
  group_by(GEOID, hhsize, vehicles) %>% # Group by vehicle type to sum combined categories
  summarize(estimate = sum(estimate, na.rm = TRUE), .groups = "drop_last") %>%
  mutate(prop = estimate / sum(estimate, na.rm = TRUE)) %>%
  mutate(prop = ifelse(is.nan(prop), 0, prop)) %>%
  select(TRACT_GEOID = GEOID, hhsize, vehicles, prop)

# --- 4. Allocate and Create Layout ---
final_HHVeh_data <- bg %>%
  mutate(TRACT_GEOID = str_sub(GEOID, 1, 11)) %>%
  left_join(tract_probs, by = c("TRACT_GEOID", "hhsize"), relationship = "many-to-many") %>%
  mutate(
    number = round(estimate * prop, 8),
    type = paste0(toupper(hhsize), "_", toupper(vehicles))
  ) %>%
  filter(!str_detect(type, "TOTAL"), !str_detect(type, "NA")) %>% 
  inner_join(
    centroids %>% 
      st_drop_geometry() %>% 
      mutate(GEOID = paste0(str_pad(STATEFP, 2, pad = "0"), str_pad(COUNTYFP, 3, pad = "0"), 
                            str_pad(TRACTCE, 6, pad = "0"), str_pad(BLKGRPCE, 1, pad = "0"))) %>%
      select(GEOID, Zone = zone),
    by = "GEOID"
  ) %>%
  select(Zone, GEOID, type, number)

# --- 5. Export ---
write_csv(final_HHVeh_data, "data/tooele_HH_VH_counts.csv")

final_spatial <- centroids %>%
  mutate(GEOID = paste0(str_pad(STATEFP, 2, pad = "0"), str_pad(COUNTYFP, 3, pad = "0"), 
                        str_pad(TRACTCE, 6, pad = "0"), str_pad(BLKGRPCE, 1, pad = "0"))) %>%
  select(-any_of("zone")) %>%
  inner_join(final_HHVeh_data, by = "GEOID")

st_write(final_spatial, "data/socioeconomci/tooele_HH_VH_counts.geojson", 
         driver = "GeoJSON", delete_dsn = TRUE)

head(final_HHVeh_data)