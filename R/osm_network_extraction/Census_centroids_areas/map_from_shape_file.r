library(leaflet)
library(sf)
library(dplyr)
library(tigris)
library(htmlwidgets)

# ---------------------------------------------------------
# STEP 1: Load Local Centroids (Points)
# ---------------------------------------------------------
centroids <- st_read("Census_stuff/tooele_shape_files/tooele_pop_centers.shp") %>%
  mutate(GEOID = paste0(STATEFP, COUNTYFP, TRACTCE, BLKGRPCE)) %>%
  st_transform(st_crs(4326))

# ---------------------------------------------------------
# STEP 2: Download & Filter Census Boundaries
# ---------------------------------------------------------
options(tigris_use_cache = TRUE)

bg_boundaries <- block_groups(state = "UT", county = "Tooele", year = 2023, progress_bar = FALSE) %>%
  st_transform(st_crs(4326)) %>%
  filter(GEOID %in% centroids$GEOID)

# ---------------------------------------------------------
# STEP 3: Merge, Fix Data Type, and Save
# ---------------------------------------------------------
zones_with_polygons <- bg_boundaries %>%
  left_join(st_drop_geometry(centroids), by = "GEOID") %>%
  # FORCE INTEGER: This removes decimals from the 'zone' column
  mutate(zone = as.integer(zone))

# Define the new folder path
output_folder <- "Census_stuff/final_shapes"

# Create the folder if it doesn't exist
if (!dir.exists(output_folder)) {
  dir.create(output_folder, recursive = TRUE)
}

# Save the shapefile into this new folder
st_write(zones_with_polygons, file.path(output_folder, "tooele_zones_poly.shp"), delete_layer = TRUE)

# ---------------------------------------------------------
# STEP 4: Create the Map with White Label Boxes
# ---------------------------------------------------------
final_map <- leaflet(zones_with_polygons) %>%
  addProviderTiles(providers$OpenStreetMap) %>%
  
  # Add Polygons
  addPolygons(
    fillColor = "#444444", 
    color = "#000000", 
    weight = 2, 
    opacity = 1,
    fillOpacity = 0.4
  ) %>%
  
  # Add Labels
  addLabelOnlyMarkers(
    data = centroids,
    label = ~as.character(zone), 
    labelOptions = labelOptions(
      noHide = TRUE,          
      direction = 'center',   
      textOnly = FALSE,       
      style = list(
        "color" = "black", 
        "font-weight" = "bold", 
        "font-size" = "9px",
        "background-color" = "white", 
        "box-shadow" = "1px 1px rgba(0,0,0,0.25)", 
        "padding" = "2px"
      )
    )
  )

# ---------------------------------------------------------
# STEP 5: Save the Map HTML
# ---------------------------------------------------------
saveWidget(final_map, file = "Census_stuff/tooele_zone_map.html")