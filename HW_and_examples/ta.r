library(tidyverse)

psrc_attractions <- read_csv("https://bit.ly/ce565-attractions")

ggplot(psrc_attractions, aes(x=HBW))+
  geom_histogram()+
  scale_x_log10()

ggplot(psrc_attractions, aes(x=offi, y=HBW) ) +
  geom_point()

m1 <- lm(HBW ~ offi + manu + gved -1, data = psrc_attractions)
summary(m1)