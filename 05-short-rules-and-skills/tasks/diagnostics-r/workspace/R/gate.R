# Checks on tables of sampler diagnostics, one row per parameter of each fit.

#' Count the parameters in each fit, sorted by fit
#'
#' @param diagnostics A data frame with a `fit` column.
#' @return A data frame with columns `fit` and `n`.
#' @export
count_parameters <- function(diagnostics) {
  diagnostics |>
    dplyr::count(fit) |>
    dplyr::arrange(fit)
}
