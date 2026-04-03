library(mlogit)
library(readr)

worktrips <- read_rds("mode_choice/worktrips_dfidx.rds")

m1 <- mlogit(CHOSEN~ TVTT, data=worktrips,method = "nr" )

nulllh <- log(1/6)*5029
mslh <- sum(log(m1$freq/5029)*m1$freq)

mc <- mlogit(CHOSEN ~ 1, data = worktrips)