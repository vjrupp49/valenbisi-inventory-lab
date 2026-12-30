# Figures for the Valencia bike atlas. Run from the repo root:
#   Rscript docs/atlas/figures.R
suppressPackageStartupMessages({
  library(ggplot2)
  library(dplyr)
  library(tidyr)
  library(ggrepel)
  library(patchwork)
  library(scales)
})

dir_data <- "docs/atlas/data"
dir_fig <- "docs/atlas/figures"
dir.create(dir_fig, showWarnings = FALSE)
read <- function(x) read.csv(file.path(dir_data, paste0(x, ".csv")), encoding = "UTF-8")
save_fig <- function(name, plot, w = 9, h = 7) {
  ggsave(file.path(dir_fig, paste0(name, ".png")), plot, width = w, height = h, dpi = 130, bg = "white",
         device = ragg::agg_png)
}

blue <- "#2a78d6"; red <- "#c0392b"; ink <- "#191919"; muted <- "#666666"; ghost <- "#d9d9d9"
st <- read("stations")
meta <- read("meta")
n_days <- nrow(read("city_day"))
period <- paste(format(as.Date(meta$first_day), "%d %b"), "to", format(as.Date(meta$last_day), "%d %b %Y"))
asp <- 1 / cos(mean(st$lat) * pi / 180)

theme_map <- theme_void(base_size = 11) +
  theme(plot.title = element_text(face = "bold", colour = ink), plot.subtitle = element_text(colour = muted, size = 9),
        legend.position = "bottom", legend.title = element_text(size = 9), strip.text = element_text(face = "bold", size = 10),
        plot.margin = margin(8, 8, 8, 8))
theme_chart <- theme_minimal(base_size = 11) +
  theme(plot.title = element_text(face = "bold", colour = ink), plot.subtitle = element_text(colour = muted, size = 9),
        panel.grid.minor = element_blank(), legend.position = "top")

# A 1 km scale bar in the lower left corner of a map.
km_lon <- 1 / (111.2 * cos(mean(st$lat) * pi / 180))
scale_bar <- list(
  annotate("segment", x = min(st$lon), xend = min(st$lon) + km_lon, y = min(st$lat) - 0.002, yend = min(st$lat) - 0.002,
           linewidth = 0.8, colour = ink),
  annotate("text", x = min(st$lon) + km_lon / 2, y = min(st$lat) - 0.0038, label = "1 km", size = 2.8, colour = muted))
base_map <- function(d, ...) ggplot(d, aes(lon, lat)) + coord_fixed(ratio = asp) + theme_map + scale_bar

# 1. The network --------------------------------------------------------------------------------
places <- data.frame(
  station_id = c(113, 188), label = c("University campus", "Hospital La Fe")) |>
  left_join(st[, c("station_id", "lon", "lat")], by = "station_id")
save_fig("01_network", base_map(st) +
  geom_point(aes(size = capacity), shape = 21, fill = blue, colour = "white", stroke = 0.4) +
  geom_label_repel(data = places, aes(label = label), size = 3.2, colour = ink, box.padding = 1.2, min.segment.length = 0,
                   seed = 1) +
  scale_size_area(max_size = 6, name = "Docks") +
  labs(title = paste(nrow(st), "stations,", comma(sum(st$capacity)), "docks"),
       subtitle = "Each dot is a Valenbisi station; bigger dots have more docks."), 8, 7.5)

# 2. Where it runs empty and where it runs full ---------------------------------------------------
map_rate <- function(var, high, title) {
  base_map(st[order(st[[var]]), ]) +
    geom_point(aes(fill = pmin(.data[[var]], 0.3)), shape = 21, size = 2.8, colour = "grey55", stroke = 0.25) +
    scale_fill_gradient(low = "#f4f4f4", high = high, limits = c(0, 0.3), labels = c("0%", "10%", "20%", "30%+"),
                        breaks = c(0, 0.1, 0.2, 0.3), name = "Share of time") +
    labs(title = title)
}
save_fig("02_empty_full", map_rate("stockout_rate", "#8e1b10", "Where there is no bike") +
           map_rate("blockout_rate", "#0d3f7a", "Where there is no free dock"), 11, 6.5)

# 3. Station personalities ------------------------------------------------------------------------
types <- c("Morning drains: full overnight, emptied by 09:00",
           "Steady: about the same all day",
           "Always low: rarely more than a quarter full",
           "Morning magnets: empty overnight, filled by 09:00")
prof <- read("profiles")
curve <- prof |> group_by(cluster, hour) |> summarise(mid = median(fill), lo = quantile(fill, .25), hi = quantile(fill, .75), .groups = "drop")
n_type <- st |> count(cluster) |> arrange(cluster)
labs_type <- setNames(paste0(types, " (", n_type$n, " stations)"), n_type$cluster)
p_curve <- ggplot(curve, aes(hour, mid)) +
  geom_ribbon(aes(ymin = lo, ymax = hi), fill = blue, alpha = 0.18) +
  geom_line(colour = blue, linewidth = 1) +
  facet_wrap(~cluster, ncol = 2, labeller = as_labeller(labs_type)) +
  scale_y_continuous(labels = percent, limits = c(0, 1)) +
  scale_x_continuous(breaks = seq(0, 24, 6)) +
  labs(x = "Hour of day (Madrid)", y = "Share of docks holding a bike", title = "Four kinds of station",
       subtitle = "Weekdays. Line = typical (median) station in the group; band = middle half of the group.") +
  theme_chart + theme(strip.text = element_text(face = "bold", hjust = 0, size = 9))
save_fig("03_personalities", p_curve, 10, 6)

facets <- bind_rows(lapply(1:4, function(k) mutate(st, panel = k, on = cluster == k)))
short <- setNames(sub(":.*", "", types), 1:4)
save_fig("04_personality_map", base_map(facets[order(facets$on), ]) +
  geom_point(aes(colour = on, size = on)) +
  scale_colour_manual(values = c(`FALSE` = ghost, `TRUE` = blue), guide = "none") +
  scale_size_manual(values = c(`FALSE` = 0.8, `TRUE` = 1.8), guide = "none") +
  facet_wrap(~panel, ncol = 2, labeller = as_labeller(short)) +
  labs(title = "Where each kind of station sits") + theme(strip.text = element_text(margin = margin(4, 0, 6, 0))), 9, 9)

# 4. The morning tide -----------------------------------------------------------------------------
tide <- st |> filter(!is.na(morning_change)) |> arrange(abs(morning_change))
map_tide <- function(var, title, sub) {
  base_map(tide) +
    geom_point(aes(fill = .data[[var]]), shape = 21, size = 2.8, colour = "grey55", stroke = 0.25) +
    scale_fill_gradient2(low = "#b2182b", mid = "#eeeeee", high = "#1a5fa8", limits = c(-12, 12), oob = squish,
                         name = "Change in bikes") +
    labs(title = title, subtitle = sub)
}
save_fig("05_tide", (map_tide("morning_change", "Morning, 06:00 to 10:00", "red = loses bikes, blue = gains") +
           map_tide("evening_change", "Evening, 16:00 to 20:00", "same colour scale")) +
           plot_layout(guides = "collect") & theme(legend.position = "bottom"), 11, 6.5)

# 5. The week -------------------------------------------------------------------------------------
wk <- read("week_hour") |> mutate(day = factor(dow, 7:1, rev(c("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"))))
heat <- function(var, high, title, fmt, name) {
  ggplot(wk, aes(hour, day, fill = .data[[var]])) +
    geom_tile(colour = "white", linewidth = 0.6) +
    scale_fill_gradient(low = "#f4f4f4", high = high, labels = fmt, name = name) +
    scale_x_continuous(breaks = seq(0, 21, 3), expand = c(0, 0)) +
    labs(title = title, x = NULL, y = NULL) + theme_chart +
    theme(panel.grid = element_blank(), legend.position = "right", legend.title = element_text(size = 9))
}
save_fig("06_week", heat("activity_per_day", "#1b5e20", "How busy: bike arrivals and departures per hour", comma, "Changes") /
           heat("stockout_rate", "#8e1b10", "Share of stations with no bike", percent_format(1), "Empty") /
           heat("blockout_rate", "#0d3f7a", "Share of stations with no free dock", percent_format(1), "Full"), 10, 8)

# 6. Bikes in the racks ---------------------------------------------------------------------------
city <- read("city_hour")
day <- read("city_day") |> mutate(date = as.Date(local_date))
p_fleet <- ggplot(city, aes(hour, bikes_docked, colour = day_type)) +
  geom_line(linewidth = 1) +
  scale_colour_manual(values = c(weekday = blue, `weekend/holiday` = "#eb6834"), name = NULL) +
  scale_x_continuous(breaks = seq(0, 21, 3)) + scale_y_continuous(labels = comma) +
  labs(x = "Hour of day", y = "Bikes sitting in racks", title = "Fewer bikes in the racks means more out on the street",
       subtitle = "Average total across stations. The axis does not start at zero.") + theme_chart
daily <- function(var, title, col) {
  ggplot(day, aes(date, .data[[var]])) + geom_line(colour = col, linewidth = 0.7) +
    scale_y_continuous(labels = comma, limits = c(0, NA)) + scale_x_date(date_labels = "%d %b", date_breaks = "2 weeks") +
    labs(x = NULL, y = NULL, title = title) + theme_chart + theme(plot.title = element_text(size = 10))
}
save_fig("07_fleet", p_fleet / daily("activity", "Bike movements per day", "#1b5e20") /
           daily("bikes_docked", "Average bikes in racks, per day", blue) + plot_layout(heights = c(2, 1, 1)), 10, 9)

# 7. Is there a bike a short walk away? -----------------------------------------------------------
near <- read("nearby_by_hour")
cov <- st |> filter(n_empty >= 100) |> arrange(desc(covered_share))
worst <- cov |> filter(n_neighbours > 0) |> slice_min(covered_share, n = 6, with_ties = FALSE)
p_cov <- base_map(cov) +
  geom_point(aes(fill = covered_share, size = stockout_rate), shape = 21, colour = "grey45", stroke = 0.25) +
  scale_fill_gradient(low = "#8e1b10", high = "#f4f4f4", limits = c(0.5, 1), oob = squish,
                      labels = percent, name = "Bike within 400 m\nwhen this one is empty",
                      guide = guide_colourbar(barwidth = 12, title.position = "top")) +
  scale_size_area(max_size = 5, labels = percent, name = "Time empty", guide = guide_legend(title.position = "top")) +
  geom_text_repel(data = worst, aes(label = station_id), size = 3, seed = 2, min.segment.length = 0) +
  labs(title = "Empty stations with no backup", subtitle = "Dark = when this station is empty, its neighbours often are too. Numbers are station ids.")
save_fig("08_backup", p_cov, 8.5, 8)

# 8. Activity concentration -----------------------------------------------------------------------
lz <- st |> arrange(desc(activity_per_day)) |> mutate(share_st = row_number() / n(), share_act = cumsum(activity_per_day) / sum(activity_per_day))
half <- lz$share_st[which(lz$share_act >= 0.5)[1]]
p_act <- base_map(st[order(st$activity_per_day), ]) +
  geom_point(aes(size = activity_per_day), colour = "#1b5e20", alpha = 0.75) +
  scale_size_area(max_size = 7, name = "Changes per day") + labs(title = "Where the action is")
p_lz <- ggplot(lz, aes(share_st, share_act)) +
  geom_abline(linetype = 2, colour = "grey60") + geom_line(colour = "#1b5e20", linewidth = 1) +
  annotate("point", x = half, y = 0.5, size = 2.5) +
  annotate("text", x = half + 0.03, y = 0.47, hjust = 0, size = 3.2,
           label = paste0("Busiest ", percent(half, 1), " of stations\nsee half the movement")) +
  scale_x_continuous(labels = percent) + scale_y_continuous(labels = percent) + coord_fixed() +
  labs(x = "Stations, busiest first", y = "Share of all movement", title = "How concentrated it is",
       subtitle = "Dashed line = every station equally busy") + theme_chart
save_fig("09_activity", p_act + p_lz, 11, 6)

# 9. Rain -----------------------------------------------------------------------------------------
w <- read("weather_hour") |> mutate(sky = ifelse(precip_mm > 0, "Rain", "Dry"))
rain <- w |> group_by(sky) |> summarise(v = mean(relative_activity), hours = n(), days = n_distinct(local_date), .groups = "drop")
# How uncertain is that? Resample whole days (hours within a day share their weather).
set.seed(1)
by_day <- split(w, w$local_date)
boot <- replicate(2000, {
  x <- bind_rows(by_day[sample(length(by_day), replace = TRUE)])
  m <- tapply(x$relative_activity, x$sky, mean)
  unname(m["Rain"] / m["Dry"] - 1)
})
rain_ci <- quantile(boot, c(.025, .975), na.rm = TRUE)
dry <- rain$v[rain$sky == "Dry"]
rain$lo <- ifelse(rain$sky == "Rain", dry * (1 + rain_ci[1]), NA)
rain$hi <- ifelse(rain$sky == "Rain", dry * (1 + rain_ci[2]), NA)
write.csv(data.frame(change = rain$v[rain$sky == "Rain"] / dry - 1, lo = rain_ci[1], hi = rain_ci[2],
                     rain_hours = rain$hours[rain$sky == "Rain"], rain_days = rain$days[rain$sky == "Rain"]),
          file.path(dir_data, "rain_summary.csv"), row.names = FALSE)
save_fig("10_rain", ggplot(rain, aes(sky, v, fill = sky)) +
  geom_col(width = 0.55, show.legend = FALSE) +
  geom_errorbar(aes(ymin = lo, ymax = hi), width = 0.12, na.rm = TRUE) +
  geom_text(aes(y = 0.06, label = paste0(percent(v, 1), "\n", hours, " hours\non ", days, " days")), vjust = 0, size = 3.4) +
  scale_fill_manual(values = c(Dry = "#c9c9c9", Rain = "#8fbbee")) +
  scale_y_continuous(labels = percent, limits = c(0, 1.15), breaks = seq(0, 1, 0.25)) +
  labs(x = NULL, y = "Bike movement vs. usual for that hour", title = "Less movement when it rains",
       subtitle = "Same hour, same kind of day. Line = 95% range from resampling days.") + theme_chart, 6.5, 5)

# 10. Sudden big arrivals -------------------------------------------------------------------------
j <- read("jumps") |> left_join(st[, c("station_id", "cluster")], by = "station_id") |>
  mutate(group = ifelse(cluster == 4, "Morning magnets", "All other stations")) |>
  group_by(group, hour) |> summarise(added = sum(added), removed = -sum(removed), .groups = "drop") |>
  pivot_longer(c(added, removed), names_to = "direction", values_to = "n")
save_fig("11_jumps", ggplot(j, aes(hour, n, fill = group)) +
  geom_col(width = 0.75, colour = "white", linewidth = 0.3) +
  geom_hline(yintercept = 0, colour = ink) +
  scale_fill_manual(values = c(`Morning magnets` = blue, `All other stations` = "#b9b9b9"), name = NULL) +
  scale_x_continuous(breaks = seq(0, 21, 3)) + scale_y_continuous(labels = function(x) comma(abs(x))) +
  labs(x = "Hour of day", y = "Jumps of 8+ bikes  (removed below, added above)",
       title = "Big sudden changes: a truck, or a crowd of commuters?",
       subtitle = paste("Changes of 8 or more bikes between two readings 10 minutes apart, all", n_days, "days")) + theme_chart, 10, 5.5)

# Social / README hero: the two personalities that move the city -----------------------------------
hero_d <- st |> mutate(kind = case_when(cluster == 1 ~ "Emptied in the morning", cluster == 4 ~ "Filled in the morning", TRUE ~ "Other")) |>
  arrange(kind != "Other")
save_fig("00_hero", base_map(hero_d) +
  geom_point(aes(colour = kind, size = capacity)) +
  scale_colour_manual(values = c(`Emptied in the morning` = "#eb6834", `Filled in the morning` = blue, Other = ghost), name = NULL) +
  scale_size_area(max_size = 4.5, guide = "none") +
  guides(colour = guide_legend(override.aes = list(size = 3.5))) +
  labs(title = "Where Valencia's bikes go in the morning",
       subtitle = paste0("Weekdays, ", period, ", from ", n_days, " days of live station data")), 8, 7.5)
cat("figures written to", dir_fig, "\n")
