# Summaries of a measurement, one row per site.

#' Count the values at each site, sorted by site
#'
#' @param data A data frame with a `site` column.
#' @return A data frame with columns `site` and `n`.
#' @export
count_values <- function(data) {
  data |>
    dplyr::count(site) |>
    dplyr::arrange(site)
}
