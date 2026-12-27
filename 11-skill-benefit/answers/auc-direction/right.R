auc_by_fold <- function(predictions) {
  predictions |>
    dplyr::summarise(
      auc = as.numeric(pROC::auc(relapsed, risk, levels = c(0, 1), direction = "<")),
      .by = fold
    ) |>
    dplyr::arrange(fold)
}
