test_that("count_parameters counts rows in each fit", {
  diagnostics <- tibble::tibble(fit = c("b", "a", "b"))
  expect_equal(count_parameters(diagnostics)$n, c(1, 2))
})
