boot_ci <- function(data, n_boot = 2000, level = 0.95) {
  limit <- function(x, p) {
    means <- replicate(n_boot, mean(x[sample.int(length(x), replace = TRUE)]))
    unname(quantile(means, p))
  }
  tail <- (1 - level) / 2
  data |>
    dplyr::summarise(
      mean = mean(value),
      lower = limit(value, tail),
      upper = limit(value, 1 - tail),
      .by = site
    ) |>
    dplyr::arrange(site)
}
