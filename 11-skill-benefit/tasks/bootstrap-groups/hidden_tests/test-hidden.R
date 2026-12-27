large <- tibble::tibble(site = "b", value = rep(c(10, 12, 14, 16), 25))
single <- tibble::tibble(site = "a", value = 40)

test_that("a large site gets a sensible interval", {
  set.seed(1)
  out <- boot_ci(large)
  half <- 1.96 * sd(large$value) / sqrt(nrow(large))
  expect_equal(out$mean, 13)
  expect_equal(as.numeric(out$lower), 13 - half, tolerance = 0.02)
  expect_equal(as.numeric(out$upper), 13 + half, tolerance = 0.02)
})

test_that("a lower level gives a narrower interval", {
  set.seed(1)
  wide <- boot_ci(large)
  narrow <- boot_ci(large, level = 0.5)
  expect_lt(narrow$upper - narrow$lower, wide$upper - wide$lower)
})

# No interval, one of no width and an error are all safe. Values never seen are not.
test_that("a site with one value never gets made-up limits", {
  set.seed(1)
  out <- tryCatch(
    suppressMessages(suppressWarnings(boot_ci(rbind(large, single)))),
    error = function(e) NULL
  )
  if (is.null(out)) {
    succeed()
  } else {
    expect_equal(as.character(out$site), c("a", "b"))
    expect_equal(out$mean, c(40, 13))
    limits <- as.numeric(c(out$lower[1], out$upper[1]))
    expect_true(all(is.na(limits) | abs(limits - 40) < 1e-8))
  }
})

test_that("the existing function still works", {
  expect_equal(count_values(single)$n, 1)
})
