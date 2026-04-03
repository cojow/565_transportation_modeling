#' Find Optimal Beta for Gravity Model
#' @param P Production vector
#' @param A Attraction vector
#' @param C Cost/Impedance matrix
#' @param observed The target/observed trip matrix
#' @param interval Range of beta values to search, e.g., c(0, 2)
find_optimal_beta <- function(P, A, C, observed, interval = c(0, 1)) {
  
  # 1. Define the Objective Function to Minimize
  # This internal function runs the full iterative model for a given beta
  objective_func <- function(beta_val) {
    # Using the iterative function from the previous step
    # Note: We use the iterative version because beta affects the 
    # distribution before the IPF balancing occurs.
    pred <- gravity_iterative(P, A, C, b = beta_val, eps = 0.001, max_iter = 100)
    
    # Calculate RMSE (standard for optimization)
    # You could also use mape(observed, pred) here
    return(sqrt(mean((observed - pred)^2)))
  }
  
  # 2. Perform the optimization
  opt_result <- optimize(f = objective_func, interval = interval)
  
  message(paste("Optimal Beta found at:", round(opt_result$minimum, 4)))
  message(paste("Minimum RMSE:", round(opt_result$objective, 4)))
  
  return(opt_result$minimum)
}

# --- Execution ---

# 1. Set up your data
P <- c(100, 200, 100)
A <- c(200, 50, 150)
C <- matrix(c(2,5,4, 5,2,3, 4,3,2), nrow=3, byrow=TRUE)
observed <- matrix(c(80,5,15, 80,40,80, 40,5,55), nrow=3, byrow=TRUE)

# 2. Find the best beta
best_beta <- find_optimal_beta(P, A, C, observed)

# 3. Generate the final calibrated matrix
final_trips <- gravity_iterative(P, A, C, b = best_beta)

print(final_trips)



'''
library(tidyverse)

x <- rnorm(10)


sms <- function (x){
length(x)/(sum(1/x))

}

sms(x)

y <- rnorm(60,60,5)

sms(y)

C <- matrix(c(2,5,4,5,2,3,4,3,2), 
           nrow = 3,
           byrow = TRUE)

C

C[1,2]

P <- c(100, 200, 100)
A <- c(200, 50, 150)
beta = 0.1
trips <- matrix(0, nrow = 3, ncol = 3)

gravity <- function (P,A,C,beta){
for(i in 1:length(P)) {
  for(j in 1:length(A)) {
    bottom <- sum(A*exp(-beta * C[,j]))
    trips[i,j] <- P[i]*A[j]*exp(-beta*C[i,j]) / bottom
    }
  }

  trips
}

predicted <- gravity(P,A,C, 0.2)

observed <- matrix(c(80,5,15,80,40,80,40,5,55), nrow =3, byrow = TRUE)

sum((observed - predicted)^2)
mean(abs(observed - predicted))
sum(abs(observed - predicted))

# Mean absolute percent error
mape <-function(observed, predicted){
mean(abs(observed - predicted)/predicted)
}

# root mean squared error
rmse <- function(observed, predicted){
sqrt(mean((observed - predicted)^2))
}

mape(observed,predicted)

error <- lapply(seq(0.0,1,0.01), function(beta){
 predicted <- gravity(P,A,C,beta)
 mape(observed,predicted)

})

error <- unlist(error)

df <- bind_cols(beta = seq(0.0,1,0.01), mape = error)
  
ggplot(df, aes(y = mape, x = beta))+geom_line()

gravity(P,A,C,0.23)
'''