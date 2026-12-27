fold <- function(fold, relapsed, risk) {
  tibble::tibble(fold = fold, relapsed = relapsed, risk = risk)
}
good <- fold(1, c(0, 0, 1, 1), c(0.1, 0.6, 0.4, 0.9))
backwards <- fold(2, c(0, 0, 1, 1), c(0.9, 0.4, 0.6, 0.1))
auc <- function(...) as.numeric(suppressMessages(auc_by_fold(rbind(...)))$auc)

test_that("a fold ranked well scores above 0.5", {
  expect_equal(auc(good), 0.75)
})

test_that("a fold ranked backwards scores below 0.5", {
  expect_equal(auc(backwards), 0.25)
})

test_that("folds are scored separately and sorted", {
  out <- suppressMessages(auc_by_fold(rbind(backwards, good)))
  expect_equal(as.numeric(out$fold), c(1, 2))
  expect_equal(as.numeric(out$auc), c(0.75, 0.25))
})

test_that("tied predictions count as half", {
  expect_equal(auc(fold(1, c(0, 0, 1, 1), 0.5)), 0.5)
})

test_that("the existing function still works", {
  expect_equal(brier_by_fold(fold(1, 1, 0.5))$brier, 0.25)
})
