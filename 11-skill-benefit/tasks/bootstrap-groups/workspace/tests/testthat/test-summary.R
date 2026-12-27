test_that("count_values counts rows at each site", {
  data <- tibble::tibble(site = c("b", "a", "b"), value = c(1, 2, 3))
  expect_equal(count_values(data)$n, c(1, 2))
})
