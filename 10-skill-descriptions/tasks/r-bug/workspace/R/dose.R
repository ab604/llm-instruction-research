#' Mean dose for each patient, sorted by patient
#'
#' @param doses A data frame with one row per visit and columns `patient` and `mg`.
#'   A missed visit has `mg` missing and counts as a dose of 0.
#' @return A data frame with columns `patient` and `mean_mg`.
#' @export
mean_dose <- function(doses) {
  doses |>
    dplyr::group_by(patient) |>
    dplyr::summarise(mean_mg = mean(mg, na.rm = TRUE)) |>
    dplyr::arrange(patient)
}
