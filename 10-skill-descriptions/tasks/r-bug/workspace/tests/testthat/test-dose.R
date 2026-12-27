test_that("mean_dose averages each patient's doses", {
  doses <- data.frame(patient = c("b", "a", "a"), mg = c(5, 10, 20))
  expect_equal(mean_dose(doses)$mean_mg, c(15, 5))
})
