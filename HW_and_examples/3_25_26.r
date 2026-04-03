trips <- readRDS("HW_and_examples/trips.rds")

ggplot(trips, aes(trpmiles, color = trippurp))