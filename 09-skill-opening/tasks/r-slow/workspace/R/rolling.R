# Largest value among each reading and the ones before it, up to `width` readings.
rolling_max <- function(x, width) {
  out <- c()
  for (i in seq_along(x)) {
    window <- c()
    for (j in max(1, i - width + 1):i) {
      window <- c(window, x[j])
    }
    out <- c(out, max(window))
  }
  out
}
