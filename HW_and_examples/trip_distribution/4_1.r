#' Doubly Constrained Gravity Model (Iterative)
#' @param p vector of target productions (row sums)
#' @param a vector of target attractions (col sums)
#' @param C matrix of impedances (costs/distances)
#' @param b impedance parameter (friction of distance)
#' @param eps convergence threshold (epsilon)
#' @param max_iter maximum number of iterations allowed
gravity_iterative <- function(p, a, C, b, eps = 0.001, max_iter = 100) {
  
  n_rows <- length(p)
  n_cols <- length(a)
  
  # Initial guess for adjusted attractions (A* in your diagram)
  a_star <- a 
  
  # Initialize variables for the loop
  trips_prev <- matrix(0, nrow = n_rows, ncol = n_cols)
  converged <- FALSE
  k <- 1
  
  while (k <= max_iter) {
    # Current trip matrix (T_ij)
    trips_curr <- matrix(0, nrow = n_rows, ncol = n_cols)
    
    # Calculate trips based on current a_star
    for (i in 1:n_rows) {
      denom <- sum(a_star * C[i, ]^(-b))
      for (j in 1:n_cols) {
        trips_curr[i, j] <- p[i] * (a_star[j] * C[i, j]^(-b)) / denom
      }
    }
    
    # Convergence check: |sum sum(T_curr - T_prev)|
    diff <- sum(abs(trips_curr - trips_prev))
    
    if (diff <= eps) {
      message(paste("Converged at iteration:", k))
      converged <- TRUE
      break
    }
    
    # Update a_star for next iteration (A*_{k+1} = A*_k * (A_j / sum_i(T_ij)))
    actual_col_sums <- colSums(trips_curr)
    a_star <- a_star * (a / actual_col_sums)
    
    # Prepare for next loop
    trips_prev <- trips_curr
    k <- k + 1
  }
  
  if (!converged) {
    warning("Failed to converge within max_iter. Returning last result.")
  }
  
  return(trips_curr)
}

# --- Test Case ---
p <- c(100, 200, 100)
a <- c(200, 50, 150)
C <- matrix(c(2,5,4, 5,2,3, 4,3,2), nrow=3, byrow=TRUE)
b <- .23

result <- gravity_iterative(p, a, C, b)
print(result)

# Verify results: row sums should match p, col sums should match a
cat("\nTarget p:", p, "| Resulting Row Sums:", rowSums(result))
cat("\nTarget a:", a, "| Resulting Col Sums:", colSums(result))