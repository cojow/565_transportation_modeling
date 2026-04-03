library(mlogit)
library(readr)

worktrips <- read_rds("mode_choice/worktrips_dfidx.rds")

# example <-head(worktrips, n=12)

m1 <- mlogit(CHOSEN ~ TVTT, data = worktrips)

m1es <- sum(m1$freq *log(1/6))
m1mks <- sum(m1$freq *log(m1$freq/sum(m1$freq)))

m1rhoes <- 1- logLik(m1)/m1es
m1rhomks <- 1- logLik(m1)/m1mks

m2 <- mlogit(CHOSEN ~ TVTT + COST, data = worktrips)

m3 <- mlogit(CHOSEN ~ OVTT + IVTT, data = worktrips)

m4 <- mlogit(CHOSEN ~ COSTINC | WKEMPDEN + RSPOPDEN , data = worktrips)

summary (m2)
