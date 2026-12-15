# Writes docs/atlas/README.md (the page GitHub shows) from atlas.Rmd. Run from the repo root:
#   Rscript docs/atlas/knit.R
setwd("docs/atlas")
knitr::knit("atlas.Rmd", output = "README.md", quiet = TRUE, encoding = "UTF-8")
x <- readLines("README.md", encoding = "UTF-8")
if (x[1] == "---") x <- x[-seq_len(which(x == "---")[2])]  # drop the YAML header, GitHub would show it as a table
writeLines(x, "README.md", useBytes = TRUE)
cat("wrote docs/atlas/README.md\n")
