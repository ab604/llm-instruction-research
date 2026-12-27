# Scores for out-of-fold predictions, one row per patient.

#' Brier score in each fold, sorted by fold
#'
#' @param predictions A data frame with columns `fold`, `relapsed` (0 or 1) and `risk`.
#' @return A data frame with columns `fold` and `brier`.
#' @export
brier_by_fold <- function(predictions) {
  predictions |>
    dplyr::summarise(brier = mean((risk - relapsed)^2), .by = fold) |>
    dplyr::arrange(fold)
}
