library(omxr)
library(tidyverse)

# 1. Define File Paths
time_omx_path   <- "data/omx_files/shortest_path_time.omx"
length_omx_path <- "data/omx_files/shortest_path_length.omx"

output_csv_path  <- "data/dis_mode_choice/trip_length_distribution_proportions.csv"
output_plot_path <- "data/dis_mode_choice/trip_length_distribution_proportions_graph.png"

# 2. Read the Length Matrix and convert to miles
length_ft_matrix <- read_omx(length_omx_path, "cost")
length_mi_matrix <- length_ft_matrix / 5280

# 3. Read and Aggregate the Trips by Purpose
t_hbw <- read_omx(trips_omx_path, "T_HBW_DA") + read_omx(trips_omx_path, "T_HBW_CP") + read_omx(trips_omx_path, "T_HBW_NM")
t_hbs <- read_omx(trips_omx_path, "T_HBS_DA") + read_omx(trips_omx_path, "T_HBS_CP") + read_omx(trips_omx_path, "T_HBS_NM")
t_hbo <- read_omx(trips_omx_path, "T_HBO_DA") + read_omx(trips_omx_path, "T_HBO_CP") + read_omx(trips_omx_path, "T_HBO_NM")
t_nhb <- read_omx(trips_omx_path, "T_NHB_DA") + read_omx(trips_omx_path, "T_NHB_CP") + read_omx(trips_omx_path, "T_NHB_NM")

# 4. Flatten the matrices into a single tall dataframe
tlfd_df <- tibble(
  Distance_Miles = as.vector(length_mi_matrix),
  HBW = as.vector(t_hbw),
  HBS = as.vector(t_hbs),
  HBO = as.vector(t_hbo),
  NHB = as.vector(t_nhb)
)

# 5. Classify the distances and CONVERT TO PROPORTIONS
tlfd_binned <- tlfd_df %>%
  mutate(
    Bin = cut(
      Distance_Miles, 
      breaks = c(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, Inf), 
      labels = c("0-1", "1-2", "2-3", "3-4", "4-5", "5-6", "6-7", "7-8", "8-9", "9-10", "10+"),
      right = FALSE,
      include.lowest = TRUE
    )
  ) %>%
  # Step A: Group by Bin and get the raw sums
  group_by(Bin) %>%
  summarize(
    HBW = sum(HBW, na.rm = TRUE),
    HBS = sum(HBS, na.rm = TRUE),
    HBO = sum(HBO, na.rm = TRUE),
    NHB = sum(NHB, na.rm = TRUE)
  ) %>%
  ungroup() %>%
  
  # Step B: Divide each column by its total to get the proportion
  mutate(
    HBW = HBW / sum(HBW, na.rm = TRUE),
    HBS = HBS / sum(HBS, na.rm = TRUE),
    HBO = HBO / sum(HBO, na.rm = TRUE),
    NHB = NHB / sum(NHB, na.rm = TRUE)
  ) %>%
  
  # Round to 4 decimal places for a clean CSV
  mutate(across(where(is.numeric), ~ round(.x, 4)))

# 6. Export the Summary Table to CSV
write_csv(tlfd_binned, output_csv_path)

print("--- Trip Length Frequency Distribution (Proportions) ---")
print(as.data.frame(tlfd_binned))

# 7. Create the Bar Chart
plot_data <- tlfd_binned %>%
  pivot_longer(cols = c(HBW, HBS, HBO, NHB), names_to = "Purpose", values_to = "Proportion") %>%
  mutate(Purpose = factor(Purpose, levels = c("HBW", "HBS", "HBO", "NHB")))

tlfd_plot <- ggplot(plot_data, aes(x = Bin, y = Proportion, fill = Purpose)) +
  geom_bar(stat = "identity", position = "dodge", color = "black", linewidth = 0.2) +
  theme_minimal() +
  labs(
    title = "Trip Length Frequency Distribution by Purpose",
    subtitle = "Tooele Transportation Model (Proportional Share)",
    x = "Trip Length (Miles)",
    y = "Proportion of Trips",
    fill = "Trip Purpose"
  ) +
  # Convert the y-axis to display as neat percentages (e.g., 25% instead of 0.25)
  scale_y_continuous(labels = scales::percent_format(accuracy = 1)) + 
  theme(
    axis.text.x = element_text(angle = 45, hjust = 1),
    legend.position = "bottom"
  )

# 8. Save the Graph as a PNG image
ggsave(filename = output_plot_path, plot = tlfd_plot, width = 10, height = 6, dpi = 300)

print(paste("Summary table saved to:", output_csv_path))
print(paste("Graph saved to:", output_plot_path))