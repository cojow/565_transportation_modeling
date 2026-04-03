library(tidyverse)
library(sf)
library(modelsummary)

# --- 1. Estimate Log-Transformed Regression Models ---
psrc_attractions <- read_csv("https://bit.ly/ce565-attractions")

# Log + 1 transformation allows us to include all zones, even those with 0 jobs
model_hbw   <- lm(log(HBW + 1)    ~ log(totemp + 1), data = psrc_attractions)
model_hbshp <- lm(log(HBShop + 1) ~ log(retl + 1) + log(offi + 1), data = psrc_attractions)
model_hbo   <- lm(log(HBO + 1)    ~ log(gved + 1) + log(offi + 1) + log(totemp + 1), data = psrc_attractions)
model_nhb   <- lm(log(NHB + 1)    ~ log(totemp + 1) + log(retl + 1), data = psrc_attractions)

# View the summary table to check R-squared and P-values
modelsummary(list("HBW" = model_hbw, "HBSHP" = model_hbshp, "HBO" = model_hbo, "NHB" = model_nhb),
             statistic = c("p.value", "std.error"), stars = TRUE)

# --- 2. Apply to Tooele Employment Data ---
tooele_emp <- read_csv("data/socioeconomic/tooele_employment.csv")

tooele_attractions <- tooele_emp %>%
  mutate(
    # Predict in log-space, then exponentiate (exp) to get back to real trip counts
    # We subtract 1 at the end to reverse the 'log(x + 1)' transformation
    HBW_attr   = exp(predict(model_hbw, newdata = tibble(totemp = totemp))) - 1,
    
    HBSHP_attr = exp(predict(model_hbshp, newdata = tibble(retl = retail, offi = office))) - 1,
    
    HBO_attr   = exp(predict(model_hbo, newdata = tibble(gved = gvedhs, offi = office, totemp = totemp))) - 1,
    
    NHB_attr   = exp(predict(model_nhb, newdata = tibble(totemp = totemp, retl = retail))) - 1
  ) %>%
  # Ensure no negative results from the math and round to 3 decimals
  mutate(across(ends_with("_attr"), ~ round(pmax(.x, 0), 3))) %>%
  select(Zone = zone, GEOID, contains("_attr"))

# --- 3. Export Results ---
write_csv(tooele_attractions, "data/prod_attr/tooele_trip_attractions_log.csv")

print(head(tooele_attractions))