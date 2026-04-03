library(tidyverse)
library(haven)

# 1. Data Cleaning & Filtering
# Convert types AND filter out trips > 12 miles
trips_clean <- trips |>
  mutate(
    trpmiles = as.numeric(trpmiles),
    trippurp = as_factor(trippurp),
    mode     = as_factor(mode)
  ) |> 
  filter(trpmiles <= 12) # This removes all data above 12 miles for all following steps

# 2. Density Plot
ggplot(trips_clean, aes(x = trpmiles, color = trippurp)) +
  geom_density() +
  scale_x_continuous(
    limits = c(0, 12), # Updated limit
    breaks = seq(0, 12, by = 1) # Shows every mile marker from 0 to 12
  ) +
  labs(
    title = "Trip Distance Density by Purpose (Up to 12 Miles)", 
    x = "Trip Miles", 
    color = "Purpose"
  )

# 3. Table: Mode Share by Trip Purpose
trips_clean |>
  group_by(trippurp, mode) |>
  summarise(count = n(), .groups = "drop_last") |>
  group_by(trippurp) |>
  mutate(prop = count / sum(count)) |>
  select(-count) |>
  pivot_wider(names_from = mode, values_from = prop)

# 4. Table: Distance Bin Distribution by Trip Purpose
trips_clean |>
  mutate(
    # Updated breaks to stop at 12
    dist_bins = cut(trpmiles, breaks = c(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12))
  ) |>
  group_by(dist_bins, trippurp) |>
  summarise(count = n(), .groups = "drop_last") |>
  group_by(trippurp) |>
  mutate(prop = count / sum(count)) |>
  select(-count) |>
  pivot_wider(names_from = trippurp, values_from = prop)