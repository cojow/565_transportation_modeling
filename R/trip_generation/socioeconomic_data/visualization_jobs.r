library(ggplot2)
library(tidyr)
library(dplyr)

# 1. Prepare data for plotting
plot_data <- final_data %>%
  # Remove 'totemp' so it doesn't stack
  select(-totemp) %>% 
  pivot_longer(
    cols = c(manufa, office, gvedhs, retail),
    names_to = "Category",
    values_to = "Jobs"
  ) %>%
  mutate(Category = recode(Category,
    "manufa" = "Manufacturing/Ag/Const",
    "office" = "Office & Professional",
    "gvedhs" = "Gov/Edu/Health",
    "retail" = "Retail & Hospitality"
  ))

# 2. Create the Stacked Bar Chart using 'zone'
# We use as.factor(zone) to treat zone numbers as labels, not continuous values
ggplot(plot_data, aes(x = reorder(as.factor(zone), -Jobs, sum), y = Jobs, fill = Category)) +
  geom_col() +
  scale_fill_brewer(palette = "Set2") +
  labs(
    title = "Employment Mix by Zone",
    subtitle = "Ranked by Total Employment",
    x = "Zone Number",
    y = "Number of Jobs",
    fill = "Job Sector"
  ) +
  theme_minimal() +
  theme(
    axis.text.x = element_text(angle = 90, vjust = 0.5, hjust = 1),
    legend.position = "bottom"
  )