library(tidyverse)
library(sf)

# 1. Load the survey data
tp <- read_rds("https://byu.box.com/shared/static/2p5n8w2nyjkw89fqie3ts314o1k23g8p.rds")

# Helper function to enforce strict monotonicity
make_strictly_increasing <- function(x, factor = 1.05) {
  if (length(x) < 2) return(x)
  for (i in 2:length(x)) {
    if (x[i] <= x[i-1]) {
      x[i] <- x[i-1] * factor
    }
  }
  return(x)
}

# 2. Process and Calculate Trip Rates with Strict Bending
trip_rate_chart <- tp %>%
  mutate(
    HBO = rowSums(across(c(HBO, HBSOC, `NA`)), na.rm = TRUE),
    hh_label = case_when(
      hhsize == 1 ~ "HH1",
      hhsize == 2 ~ "HH2",
      hhsize == 3 ~ "HH3",
      hhsize >= 4 ~ "HH4",
      TRUE ~ "Other"
    ),
    veh_label = case_when(
      hhvehcnt == 0 ~ "VEH0",
      hhvehcnt == 1 ~ "VEH1",
      hhvehcnt == 2 ~ "VEH2",
      hhvehcnt >= 3 ~ "VEH3PLUS",
      TRUE ~ "Other"
    )
  ) %>%
  filter(hh_label != "Other", veh_label != "Other") %>%
  group_by(hh_label, veh_label) %>%
  summarize(
    across(c(HBO, HBSHP, HBW, NHB), ~ weighted.mean(.x, wthhfin, na.rm = TRUE)),
    .groups = "drop"
  ) %>%
  complete(hh_label = c("HH1", "HH2", "HH3", "HH4"), 
           veh_label = c("VEH0", "VEH1", "VEH2", "VEH3PLUS"), 
           fill = list(HBO=0, HBSHP=0, HBW=0, NHB=0)) %>%
  mutate(across(c(HBO, HBSHP, HBW, NHB), ~ pmax(.x, 0.1))) %>%
  group_by(hh_label) %>%
  arrange(veh_label) %>% 
  mutate(across(c(HBO, HBSHP, HBW, NHB), make_strictly_increasing)) %>%
  group_by(veh_label) %>%
  arrange(hh_label) %>%
  mutate(across(c(HBO, HBSHP, HBW, NHB), make_strictly_increasing)) %>%
  ungroup() %>%
  mutate(type = paste0(hh_label, "_", veh_label)) %>%
  select(type, HBO, HBSHP, HBW, NHB) %>%
  mutate(across(where(is.numeric), ~ round(.x, 3)))

# --- 3. Apply Rates to Counts ---
# Assumes 'final_HHVeh_data' and 'centroids' are available
zone_trips_detailed <- final_HHVeh_data %>%
  left_join(trip_rate_chart, by = "type") %>%
  mutate(
    HBO_trips   = number * HBO,
    HBSHP_trips = number * HBSHP,
    HBW_trips   = number * HBW,
    NHB_trips   = number * NHB
  )

# --- 4. OPTIONAL: AGGREGATE TO ONE ROW PER ZONE ---
# This step combines all HH types together for each zone
zone_trips_aggregated <- zone_trips_detailed %>%
  group_by(Zone, GEOID) %>%
  summarize(
    across(ends_with("_trips"), sum, na.rm = TRUE),
    total_households = sum(number, na.rm = TRUE),
    .groups = "drop"
  )

# --- 5. Export Results ---

# Choose which version to export (aggregated is standard for zonal models)
write_csv(zone_trips_aggregated, "data/prod_attr/tooele_total_trips_per_zone.csv")

# Spatial Export (Zonal Version)
final_trip_spatial <- centroids %>%
  mutate(GEOID = paste0(str_pad(STATEFP, 2, pad = "0"), 
                        str_pad(COUNTYFP, 3, pad = "0"), 
                        str_pad(TRACTCE, 6, pad = "0"), 
                        str_pad(BLKGRPCE, 1, pad = "0"))) %>%
  select(-any_of("zone")) %>% 
  inner_join(zone_trips_aggregated, by = "GEOID")

# View a preview
print(head(zone_trips_aggregated))