library(omxr)

# Define the path to the OMX file
omx_file <- "/Users/connor/Desktop/Winter 2026/CE 565/transporation_modeling/data/final_distributed_trips.omx"

# 1. Retrieve the list of matrix names stored in the file
omx_contents <- list_omx(omx_file)
matrix_names <- omx_contents$Matrices$name

print("--- Total Trips per Matrix ---")

# 2. Loop through each matrix, read the data, and calculate the sum
for (m_name in matrix_names) {
  
  # Read the specific matrix into the environment
  mat <- read_omx(omx_file, m_name)
  
  # Calculate the sum of all cells (na.rm = TRUE ensures blanks don't break the math)
  total_trips <- sum(mat, na.rm = TRUE)
  
  # Print the matrix name and its total sum
  print(sprintf("Matrix: %-10s | Total Sum: %.2f", m_name, total_trips))
}

# 3. View a 5x5 slice of the first matrix as a visual sanity check
first_matrix <- matrix_names[1]
sample_mat <- read_omx(omx_file, first_matrix)

print(sprintf("--- Top-Left 5x5 Corner of %s ---", first_matrix))
print(sample_mat[1:5, 1:5])