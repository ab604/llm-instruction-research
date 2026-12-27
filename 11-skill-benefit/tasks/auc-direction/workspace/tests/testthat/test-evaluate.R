test_that("brier_by_fold averages squared errors in each fold", {
  predictions <- tibble::tibble(
    fold = c(2, 1, 1), relapsed = c(1, 0, 1), risk = c(0.5, 0, 1)
  )
  expect_equal(brier_by_fold(predictions)$brier, c(0, 0.25))
})
