library(omxr)
library(tidyverse)

# 1. Define File Paths
omx_file_path <- "data/omx_files/final_distributed_trips.omx"
output_summary_csv <- "data/dis_mode_choice/mode_summary_proportions.csv"

# 2. Setup the combinations we want to look up
purposes <- c("HBW", "HBS", "HBO", "NHB")
modes <- c("DA", "CP", "NM")

# Create a dataframe framework for all 12 combinations
summary_df <- expand_grid(Purpose = purposes, Mode_Code = modes) %>%
  mutate(
    Mode = case_when(
      Mode_Code == "DA" ~ "Drive Alone (DA)",
      Mode_Code == "CP" ~ "Carpool (CP)",
      Mode_Code == "NM" ~ "Non-Motorized (NM)"
    ),
    Matrix_Name = paste0("T_", Purpose, "_", Mode_Code),
    Total_Trips = 0  # Placeholder column to fill in the loop
  )

# 3. Loop through the OMX file and calculate the sum for each matrix
for (i in 1:nrow(summary_df)) {
  mat_name <- summary_df$Matrix_Name[i]
  
  # Read the specific matrix
  mat_data <- read_omx(omx_file_path, mat_name)
  
  # Calculate the sum and save it into the dataframe
  summary_df$Total_Trips[i] <- sum(mat_data, na.rm = TRUE)
}

# 4. Calculate Proportions and Pivot
wide_summary_df <- summary_df %>%
  # Group by Purpose so the math isolates each column's total
  group_by(Purpose) %>%
  mutate(Proportion = Total_Trips / sum(Total_Trips)) %>%
  ungroup() %>%
  
  # Select only the columns needed for the final matrix
  select(Mode, Purpose, Proportion) %>%
  
  # Flip the purposes to become the column headers
  pivot_wider(names_from = Purpose, values_from = Proportion) %>%
  
  # Sort the rows so they explicitly appear as DA, CP, NM
  arrange(match(Mode, c("Drive Alone (DA)", "Carpool (CP)", "Non-Motorized (NM)"))) %>%
  
  # Sort the columns in the exact order requested
  select(Mode, HBW, HBS, HBO, NHB) %>%
  
  # Round the proportions to 4 decimal places for clean reading
  mutate(across(where(is.numeric), ~ round(.x, 4)))

# 5. Export to CSV
write_csv(wide_summary_df, output_summary_csv)

# Print the results directly to the console
print("--- Trips by Mode Summary (Proportions) ---")
print(as.data.frame(wide_summary_df))
print(paste("Summary successfully saved to:", output_summary_csv))