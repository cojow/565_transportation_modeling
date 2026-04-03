library(tidyverse)
library(stringr)
library(haven)
library(lubridate)

trips <- read_rds("HW_and_examples/trips.rds")
(trips_tod <- trips |> 
    select(trippurp, strttime, whyfrom, whyto) |>
    mutate(
        # time of day
        # cut the time into bins as am peak being between 7 and 9 am, pm peak between 4 and 6 pm. Other times are off-peak
        time_of_trip = hour(strttime),
        tod = case_when(
            time_of_trip <= 6 ~ "off-peak",
            time_of_trip < 9 ~ "am",
            time_of_trip < 16 ~ "off-peak",
            time_of_trip <= 18  ~ "pm",
            TRUE ~ "off-peak"
        ),
    ) 
)
trips_tod |>
    group_by(trippurp, tod) |>
    summarise(trips = n()) |>
    group_by(trippurp) |>
    mutate(prop = trips / sum(trips)) |>
    select(-trips) |>
    pivot_wider(names_from = tod, values_from = prop)

(trips_od <- trips_tod |>
    # Modified filter to include HBW, HBSHP, and HBO
    filter(trippurp %in% c("HBW", "HBSHP", "HBO")) |>
    # Turn trip factors into character strings for label detection
    mutate(
        whyfrom = as.character(as_factor(whyfrom, levels = "labels")),
        whyto = as.character(as_factor(whyto, levels = "labels"))
    ) |>
    mutate(
        direction_reversed = case_when(
            # Logic: If the destination is "Home", the direction is reversed
            str_detect(whyto, "Regular activities") ~ TRUE,
            TRUE ~ FALSE
        )
    )
)

tod_factors <- trips_od |>
    # Grouping by trippurp ensures separate factors for HBW, HBSHP, and HBO
    group_by(trippurp, tod, direction_reversed) |>
    summarise(count = n(), .groups = "drop_last") |>
    group_by(trippurp) |>
    # Calculate the proportion of trips within each purpose
    mutate(prop = count / sum(count)) |>
    select(-count) |>
    pivot_wider(names_from = tod, values_from = prop)

# Display the factor table
tod_factors 

trips |>
    # get just the time of day from the trip data, which has day and time
    mutate(time_of_trip = lubridate::hour(strttime)) |>
    ggplot(aes(x = time_of_trip, color = trippurp)) +
    geom_density(alpha = 0.5) + 
    facet_wrap(~ trippurp)