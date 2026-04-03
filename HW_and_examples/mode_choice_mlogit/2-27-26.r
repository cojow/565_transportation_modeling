library("mlogit")
library("readr")

worktrips <- read_rds("mode_choice/worktrips_dfidx.rds")

m1 <- mlogit(CHOSEN ~ COST, data = worktrips)

summary(m1)