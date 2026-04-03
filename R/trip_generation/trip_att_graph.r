library(tidyverse)

# 1. Load the attraction data
# Ensure this matches the filename generated in your attraction step
attr_data <- read_csv("data/prod_attr/tooele_trip_attractions_log.csv")

# 2. Prepare the data for plotting
# Pivot the 'wide' attraction columns into a 'long' format for ggplot
plot_data <- attr_data %>%
  select(Zone, HBW_attr, HBSHP_attr, HBO_attr, NHB_attr) %>%
  pivot_longer(
    cols = ends_with("_attr"),
    names_to = "Trip_Type",
    values_to = "Attractions"
  ) %>%
  # Clean up the labels for the legend (e.g., "HBW_attr" -> "HBW")
  mutate(Trip_Type = str_remove(Trip_Type, "_attr"))

# 3. Create the Plot
# We reorder the Y-axis (Zone) by the sum of total attractions for readability
attr_plot <- ggplot(plot_data, aes(x = reorder(factor(Zone), Attractions, sum), 
                                   y = Attractions, 
                                   fill = Trip_Type)) +
  geom_bar(stat = "identity", position = "stack") +
  coord_flip() +  # Horizontal bars are easier to read with many Zone IDs
  labs(
    title = "Trip Attractions by Purpose and Zone",
    subtitle = "Tooele County Zonal Attraction Analysis (Log-Log Model)",
    x = "Zone ID",
    y = "Total Predicted Daily Attractions",
    fill = "Trip Purpose"
  ) +
  theme_minimal() +
  scale_fill_brewer(palette = "Pastel1") + # Distinct palette from production graph
  theme(
    axis.text.y = element_text(size = 7), # Adjust text size for readability
    legend.position = "bottom"
  )

# 4. Save the plot
ggsave("data/prod_attr/tooele_attraction_distribution_graph.png", plot = attr_plot, 
       width = 10, height = 12, dpi = 300)

# 5. Confirmation
print("Attraction graph generated and saved as 'tooele_attraction_distribution_graph.png'")