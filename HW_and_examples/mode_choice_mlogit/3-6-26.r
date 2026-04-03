library(mlogit)
library(readr)

worktrips <- read_rds("mode_choice/worktrips_dfidx.rds")

mnl1 <- mlogit(CHOSEN ~ TVTT + COST | RSPOPDEN, data = worktrips)

nl1 <- mlogit(CHOSEN ~ TVTT + COST | RSPOPDEN, data = worktrips, 
nest = list(
  auto = c("Drive Alone", "Share 2", "Share 3+"), 
nonauto = c("Bike", "Walk", "Transit"))

)
#, constPar = c("iv:auto"=0.8)