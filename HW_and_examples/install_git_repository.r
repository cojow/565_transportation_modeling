library(tidyverse)
install.packages("remotes")
remotes::install_github("byu-transpolab/nhtsr")

tp <- read_rds("https://bit.ly/ce565tripprod")
