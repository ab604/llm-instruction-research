auc_by_fold <- function(predictions) {
  predictions |>
    dplyr::summarise(auc = as.numeric(pROC::auc(relapsed, risk)), .by = fold) |>
    dplyr::arrange(fold)
}
