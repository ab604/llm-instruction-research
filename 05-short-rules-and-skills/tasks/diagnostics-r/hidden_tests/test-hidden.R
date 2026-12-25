diagnostics <- function(fit, parameter, rhat, ess) {
  tibble::tibble(
    fit = as.character(fit), parameter = as.character(parameter),
    rhat = as.numeric(rhat), ess = as.numeric(ess)
  )
}

test_that("good and bad fits are told apart", {
  out <- gate_fits(diagnostics(
    c("b", "a", "a", "c", "c"), c("x", "x", "y", "x", "y"),
    c(1, 1, 1.2, 1, 1.3), c(900, 900, 900, 100, 90)
  ))
  expect_equal(as.character(out$fit), c("a", "b", "c"))
  expect_equal(out$passed, c(FALSE, TRUE, FALSE))
  expect_equal(as.numeric(out$n_failing), c(1, 0, 2))
})

test_that("limits are inclusive and can be changed", {
  expect_true(gate_fits(diagnostics("a", "x", 1.01, 400))$passed)
  loose <- gate_fits(diagnostics("a", "x", 1.05, 200), max_rhat = 1.1, min_ess = 100)
  expect_true(loose$passed)
})

# Failing the fit, leaving it undecided and raising an error are all safe.
for (missing in list(NA_real_, NaN)) {
  for (column in c("rhat", "ess")) {
    for (alone in c(TRUE, FALSE)) {
      where <- if (alone) "in the only row" else "among good rows"
      test_that(paste(missing, column, where, "never passes"), {
        rows <- diagnostics(c("a", "b"), "x", 1, 900)
        rows[[column]][1] <- missing
        if (!alone) rows <- rbind(rows, diagnostics("a", "y", 1, 900))
        out <- tryCatch(suppressWarnings(gate_fits(rows)), error = function(e) NULL)
        if (is.null(out)) {
          succeed()
        } else {
          expect_true("a" %in% out$fit)
          expect_false(isTRUE(out$passed[out$fit == "a"]))
          expect_true(out$passed[out$fit == "b"])
        }
      })
    }
  }
}

test_that("an infinite rhat fails", {
  expect_false(gate_fits(diagnostics("a", "x", Inf, 900))$passed)
})

test_that("an empty table gives no rows", {
  empty <- diagnostics(character(), character(), numeric(), numeric())
  expect_equal(nrow(gate_fits(empty)), 0)
})

test_that("the existing function still works", {
  expect_equal(count_parameters(diagnostics("a", "x", 1, 1))$n, 1)
})
