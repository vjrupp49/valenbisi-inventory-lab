# Writes docs/atlas/README.md (the page GitHub shows) from atlas.Rmd. Run from the repo root:
#   Rscript docs/atlas/knit.R
setwd("docs/atlas")
for (page in list(c("atlas.Rmd", "README.md"), c("part2.Rmd", "part2.md"))) {
  knitr::knit(page[1], output = page[2], quiet = TRUE, encoding = "UTF-8", envir = new.env())
  x <- readLines(page[2], encoding = "UTF-8")
  if (x[1] == "---") x <- x[-seq_len(which(x == "---")[2])]  # drop the YAML header, GitHub would show it as a table
  writeLines(x, page[2], useBytes = TRUE)
  cat("wrote docs/atlas/", page[2], "\n", sep = "")
}
