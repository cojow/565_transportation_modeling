library(tidyverse)
library(omxr)

# 1. Define Paths
input_omx  <- "data/omx files/final_distributed_trips.omx"
output_omx <- "data/omx files/tod_trips.omx"

# 2. Definitions
purposes <- c("HBW", "HBO", "HBS")
modes    <- c("CP", "DA", "NM")

# Helper: Map file purpose (HBS) to factor table purpose (HBSHP)
get_factor_purp <- function(p) if(p == "HBS") "HBSHP" else p

# 3. Initialize the Output File
# We read one matrix just to be 100% sure of the dimensions
example_mat <- read_omx(input_omx, "T_HBW_DA")
create_omx(output_omx, numrows = nrow(example_mat), numcols = ncol(example_mat))

# 4. Loop through Purposes and Modes
for (p in purposes) {
  factor_purp <- get_factor_purp(p)
  
  # Extract factors once per purpose
  f_am_norm <- extract_f(tod_factors, factor_purp, "am", FALSE)
  f_am_rev  <- extract_f(tod_factors, factor_purp, "am", TRUE)
  f_pm_norm <- extract_f(tod_factors, factor_purp, "pm", FALSE)
  f_pm_rev  <- extract_f(tod_factors, factor_purp, "pm", TRUE)
  
  for (m in modes) {
    internal_name <- paste0("T_", p, "_", m)
    daily_mat <- read_omx(input_omx, internal_name)
    
    # Prefix for output layers
    out_name <- paste0(p, "_", m)
    
    # Write the 5 variations by explicitly naming 'file' to force correct argument mapping
    write_omx(daily_mat,             file = output_omx, name = out_name)
    write_omx(daily_mat * f_am_norm, file = output_omx, name = paste0(out_name, "_AM_NORMAL"))
    write_omx(t(daily_mat) * f_am_rev, file = output_omx, name = paste0(out_name, "_AM_REVERSED"))
    write_omx(daily_mat * f_pm_norm, file = output_omx, name = paste0(out_name, "_PM_NORMAL"))
    write_omx(t(daily_mat) * f_pm_rev, file = output_omx, name = paste0(out_name, "_PM_REVERSED"))
    
    message("Finished: ", internal_name)
  }
}