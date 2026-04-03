library(tidyverse)

# 1. Load the data
# Replace "data/tooele_total_trips_per_zone.csv" with the actual path to your file
trip_data <- read_csv("data/prod_attr/tooele_total_trips_per_zone.csv")

# 2. Prepare the data for plotting
# We need to pivot from 'wide' to 'long' format so ggplot can map colors to trip types
plot_data <- trip_data %>%
  select(Zone, HBO_trips, HBSHP_trips, HBW_trips, NHB_trips) %>%
  pivot_longer(
    cols = ends_with("_trips"),
    names_to = "Trip_Type",
    values_to = "Trips"
  ) %>%
  # Clean up labels for the legend (e.g., "HBO_trips" -> "HBO")
  mutate(Trip_Type = str_remove(Trip_Type, "_trips"))

# 3. Create the plot
# We sort the Zones by the total number of trips to make the graph easier to read
trip_plot <- ggplot(plot_data, aes(x = reorder(factor(Zone), Trips, sum), y = Trips, fill = Trip_Type)) +
  geom_bar(stat = "identity", position = "stack") +
  coord_flip() +  # Flipping coordinates makes Zone IDs easier to read on the Y-axis
  labs(
    title = "Trip Productions by Purpose and Zone",
    subtitle = "Tooele County Zonal Analysis",
    x = "Zone ID",
    y = "Total Daily Trips",
    fill = "Trip Purpose"
  ) +
  theme_minimal() +
  scale_fill_brewer(palette = "Set2") + # Professional color palette
  theme(
    axis.text.y = element_text(size = 7), # Shrink zone text if there are many zones
    legend.position = "bottom"
  )

# 4. Save the plot
ggsave("data/prod_attr/tooele_trip_distribution_graph.png", plot = trip_plot, width = 10, height = 12, dpi = 300)

# 5. Display confirmation
print("Graph generated and saved as 'tooele_trip_distribution_graph.png'")