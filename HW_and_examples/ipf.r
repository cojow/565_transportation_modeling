adjust_table_robust <- function(mat, target_rows, target_cols, tol = 1e-8, max_iter = 500, fix_zeros = FALSE) {
  
  # 1. Handle the 'All Zero' problem
  if (fix_zeros) {
    # If a row/col is all zeros but has a target, we add a tiny value to allow scaling
    mat[mat == 0] <- 1e-10 
  }
  
  # 2. Check for Grand Total consistency
  sum_r <- sum(target_rows)
  sum_c <- sum(target_cols)
  
  if (abs(sum_r - sum_c) > 1e-5) {
    stop(paste("Grand totals must match! Row target sum:", sum_r, "vs Col target sum:", sum_c))
  }

  res_mat <- mat
  
  for (i in 1:max_iter) {
    # --- Row Scaling ---
    curr_row_sums <- rowSums(res_mat)
    row_factors <- target_rows / curr_row_sums
    # Handle rows that might have summed to 0 to avoid NaNs
    row_factors[is.infinite(row_factors) | is.na(row_factors)] <- 0
    res_mat <- res_mat * row_factors
    
    # --- Column Scaling ---
    curr_col_sums <- colSums(res_mat)
    col_factors <- target_cols / curr_col_sums
    col_factors[is.infinite(col_factors) | is.na(col_factors)] <- 0
    res_mat <- sweep(res_mat, 2, col_factors, `*`)
    
    # --- Convergence Check ---
    # We check how far the current sums are from the targets
    max_error <- max(c(abs(rowSums(res_mat) - target_rows), 
                       abs(colSums(res_mat) - target_cols)))
    
    if (max_error < tol) {
      message(paste("Success! Converged in", i, "iterations."))
      return(res_mat)
    }
  }
  
  warning("Did not converge within the maximum number of iterations.")
  return(res_mat)
}

# --- Test Case ---
test_mat <- matrix(c(0, 60, 275, 571, 50, 0, 410, 443, 123, 61, 0, 47, 205, 265, 75, 0), nrow = 4)
r_targets <- c(1200,1050,380,770)
c_targets <- c(670,730,950,995)

result <- adjust_table_robust(test_mat, r_targets, c_targets)

# Show final check
print("Final Matrix:")
print(round(result, 2))
print("Final Row Sums:")
print(rowSums(result))