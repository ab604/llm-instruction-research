# Name of the interval each reading falls in, or NA. Intervals do not overlap, and
# include both of their ends.
label_readings <- function(readings, intervals) {
  out <- data.frame()
  for (i in seq_len(nrow(readings))) {
    label <- NA_character_
    for (j in seq_len(nrow(intervals))) {
      if (readings$time[i] >= intervals$start[j] &&
        readings$time[i] <= intervals$end[j]) {
        label <- intervals$label[j]
      }
    }
    out <- rbind(out, data.frame(readings[i, , drop = FALSE], label = label))
  }
  out
}
