# Figures for part 2 of the atlas. Run from the repo root:  Rscript docs/atlas/figures_more.R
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
read <- function(x) read.csv(file.path(dir_data, paste0(x, ".csv")), encoding = "UTF-8")
save_fig <- function(name, plot, w = 9, h = 7) {
  ggsave(file.path(dir_fig, paste0(name, ".png")), plot, width = w, height = h, dpi = 130, bg = "white",
         device = ragg::agg_png)
}
blue <- "#2a78d6"; orange <- "#eb6834"; green <- "#1b5e20"; ink <- "#191919"; muted <- "#666666"
theme_chart <- theme_minimal(base_size = 11) +
  theme(plot.title = element_text(face = "bold", colour = ink), plot.subtitle = element_text(colour = muted, size = 9),
        panel.grid.minor = element_blank(), legend.position = "top", strip.text = element_text(face = "bold"))

st <- read("stations")
meta <- read("meta")
asp <- 1 / cos(mean(st$lat) * pi / 180)
type_names <- c("Morning drains", "Steady", "Always low", "Morning magnets")
hours_x <- scale_x_continuous(breaks = seq(0, 21, 3))

# 12. A calendar of every day ----------------------------------------------------------------------
cal <- read("calendar") |> mutate(date = as.Date(local_date),
                                  week = date - (as.integer(format(date, "%u")) - 1),
                                  day = factor(as.integer(format(date, "%u")), 7:1,
                                               rev(c("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"))),
                                  holiday = !is.na(holiday_name) & holiday_name != "",
                                  rain = !is.na(rain_hours) & rain_hours >= 3)
cal_plot <- function(var, high, title, labels) {
  ggplot(cal, aes(week, day)) +
    geom_tile(aes(fill = .data[[var]]), width = 6.4, height = 0.9) +
    geom_tile(data = filter(cal, holiday), fill = NA, colour = ink, linewidth = 0.9, width = 6.4, height = 0.9) +
    geom_point(data = filter(cal, rain), shape = 21, fill = "white", colour = ink, size = 1.8) +
    geom_text(aes(label = as.integer(format(date, "%d"))), size = 2.4, colour = "#222222", nudge_x = -2.1, nudge_y = 0.22) +
    scale_fill_gradient(low = "#f4f4f4", high = high, labels = labels, name = NULL) +
    scale_x_date(date_labels = "%b", date_breaks = "1 month") +
    labs(title = title, x = NULL, y = NULL) + theme_chart + theme(panel.grid = element_blank(), legend.position = "right")
}
save_fig("12_calendar", cal_plot("movement", "#3c8c40", "Bike movements per day", comma) /
           cal_plot("stockout_rate", "#d9705f", "Share of station-time with no bike", percent_format(1)) +
           plot_annotation(caption = "Black outline = public holiday. White dot = rain in 3 or more hours of the day."), 11, 7)

# 13. Christmas ------------------------------------------------------------------------------------
periods <- c("Ordinary weekdays", "Christmas week weekdays", "Ordinary weekends", "Christmas Day")
xh <- read("christmas_hour") |> mutate(period = factor(period, periods))
xcols <- c(`Ordinary weekdays` = blue, `Christmas week weekdays` = orange, `Ordinary weekends` = "#9aa0a6", `Christmas Day` = ink)
line13 <- function(var, title, labels) {
  ggplot(xh, aes(hour, .data[[var]], colour = period)) + geom_line(linewidth = 0.9) +
    scale_colour_manual(values = xcols, name = NULL) + hours_x + scale_y_continuous(labels = labels, limits = c(0, NA)) +
    labs(x = "Hour of day", y = NULL, title = title) + theme_chart
}
save_fig("13_christmas_rhythm", line13("movement", "Bike movements per hour", comma) +
           line13("stockout_rate", "Share of stations with no bike", percent_format(1)) +
           plot_layout(guides = "collect") & theme(legend.position = "top"), 11, 5)

# 14. Which places go quiet at Christmas ------------------------------------------------------------
xs <- read("christmas_station") |>
  filter(period %in% c("Ordinary weekdays", "Christmas week weekdays")) |>
  select(station_id, period, movement_per_day) |>
  pivot_wider(names_from = period, values_from = movement_per_day) |>
  rename(usual = `Ordinary weekdays`, xmas = `Christmas week weekdays`) |>
  filter(usual >= 10) |>
  filter(!is.na(xmas)) |>
  mutate(change = xmas / usual - 1) |>
  inner_join(st, by = "station_id")
write.csv(select(xs, station_id, name, usual, xmas, change, cluster), file.path(dir_data, "christmas_change.csv"), row.names = FALSE)
save_fig("14_christmas_map", ggplot(xs[order(abs(xs$change)), ], aes(lon, lat)) +
  geom_point(aes(fill = change, size = usual), shape = 21, colour = "grey45", stroke = 0.25) +
  scale_fill_gradient2(low = "#b2182b", mid = "#eeeeee", high = "#1a5fa8", limits = c(-0.6, 0.6), oob = squish,
                       labels = percent, name = "Change in movement") +
  scale_size_area(max_size = 6, name = "Usual movements per day") +
  coord_fixed(ratio = asp) + theme_void(base_size = 11) +
  theme(legend.position = "bottom", plot.title = element_text(face = "bold"), plot.subtitle = element_text(colour = muted, size = 9),
        legend.box = "vertical", plot.margin = margin(8, 8, 8, 8)) +
  labs(title = "Where Christmas week was quieter, and where it wasn't",
       subtitle = "Weekdays of Christmas week compared with four ordinary weeks. Red = quieter, blue = busier."), 8.5, 8.5)

# 15. Week by week ---------------------------------------------------------------------------------
wk <- read("weekly") |> mutate(week = as.Date(week))
panel <- function(var, title, col, labels) {
  ggplot(wk, aes(week, .data[[var]])) + geom_line(colour = col, linewidth = 0.9) + geom_point(colour = col, size = 1.6) +
    scale_y_continuous(labels = labels, limits = c(0, NA)) + scale_x_date(date_labels = "%d %b") +
    labs(title = title, x = NULL, y = NULL) + theme_chart + theme(plot.title = element_text(size = 10))
}
save_fig("15_weekly", (panel("movement", "Bike movements per day", green, comma) +
                       panel("temp_c", "Average temperature (°C)", orange, comma)) /
                      (panel("stockout_rate", "Share of station-time with no bike", "#8e1b10", percent_format(1)) +
                       panel("blockout_rate", "Share of station-time with no free dock", "#0d3f7a", percent_format(1))) /
                      (panel("bikes_disabled", "Bikes marked out of service", muted, comma) +
                       panel("rain_hours", "Hours with rain in the week", blue, comma)) +
           plot_annotation(title = "Week by week", subtitle = "Full Monday-to-Sunday weeks only.",
                           theme = theme(plot.title = element_text(face = "bold"), plot.subtitle = element_text(colour = muted, size = 9))), 10, 8.5)

# 16. Every station's day in one picture -------------------------------------------------------------
sd <- read("station_day")
finger <- sd |> filter(day_type == "weekday") |> inner_join(st[, c("station_id", "cluster")], by = "station_id")
# order stations inside each group by when in the day they are fullest, then by how full
ord <- finger |> group_by(station_id, cluster) |>
  summarise(peak = sum(hour * fill) / sum(fill), level = mean(fill), .groups = "drop") |> arrange(cluster, peak, level)
finger$row <- factor(finger$station_id, rev(ord$station_id))
finger$group <- factor(type_names[finger$cluster], type_names)
save_fig("16_fingerprints", ggplot(finger, aes(hour, row, fill = fill)) +
  geom_raster() +
  facet_grid(group ~ ., scales = "free_y", space = "free_y", switch = "y") +
  scale_fill_gradientn(colours = c("#b2182b", "#e88264", "#e8e8e8", "#67a0cd", "#154c8c"),
                       values = c(0, 0.2, 0.45, 0.65, 1), limits = c(0, 1), labels = percent, name = "Share of docks with a bike") +
  scale_x_continuous(breaks = seq(0, 21, 3), expand = c(0, 0)) +
  labs(title = "Every station's weekday, one line each", subtitle = "Read across for one station's day. Red = empty, blue = full.",
       x = "Hour of day", y = NULL) +
  theme_minimal(base_size = 11) +
  theme(axis.text.y = element_blank(), panel.grid = element_blank(), legend.position = "top", panel.spacing = unit(4, "pt"),
        plot.title = element_text(face = "bold"), strip.placement = "outside", strip.text.y.left = element_text(angle = 90, face = "bold")), 8, 11)

# 17. Where the bikes are -----------------------------------------------------------------------------
tb <- read("type_bikes") |> mutate(group = factor(type_names[cluster], type_names[c(1, 2, 3, 4)]))
save_fig("17_where_bikes_are", ggplot(tb, aes(hour, bikes, fill = group)) +
  geom_area(colour = "white", linewidth = 0.4) +
  facet_wrap(~day_type) +
  scale_fill_manual(values = c(`Morning drains` = orange, Steady = "#c9c9c9", `Always low` = "#8a8f98",
                               `Morning magnets` = blue), name = NULL) +
  scale_y_continuous(labels = comma) + scale_x_continuous(breaks = seq(0, 21, 3)) +
  labs(x = "Hour of day", y = "Bikes parked", title = "Where the parked bikes are, hour by hour",
       subtitle = "On weekdays the morning magnets swell while the morning drains shrink.") + theme_chart, 10, 5.5)

# 18. Report cards for the hardest stations ------------------------------------------------------------
hard <- st |> mutate(bad = stockout_rate + blockout_rate) |> filter(n_days >= 30) |> slice_max(bad, n = 12, with_ties = FALSE)
cards <- sd |> filter(day_type == "weekday") |> inner_join(hard[, c("station_id", "name", "bad")], by = "station_id") |>
  mutate(label = paste(station_id, substr(name, 1, 30))) |>
  pivot_longer(c(stockout_rate, blockout_rate), names_to = "what", values_to = "share") |>
  mutate(what = ifelse(what == "stockout_rate", "No bike", "No free dock"),
         label = reorder(label, -bad))
save_fig("18_report_cards", ggplot(cards, aes(hour, share, fill = what)) +
  geom_col(width = 0.85) + facet_wrap(~label, ncol = 3) +
  scale_fill_manual(values = c(`No bike` = "#c0392b", `No free dock` = blue), name = NULL) +
  scale_y_continuous(labels = percent) + scale_x_continuous(breaks = seq(0, 18, 6)) +
  labs(x = "Hour of day", y = "Share of time", title = "The 12 hardest stations to use",
       subtitle = "Weekdays. Ranked by time spent empty or full.") + theme_chart + theme(strip.text = element_text(size = 8.5)), 10, 9)

# 19. Geography of the commute ---------------------------------------------------------------------------
centre <- c(lat = 39.4699, lon = -0.3763)  # city hall square
geo <- st |> mutate(km = 111.2 * sqrt((lat - centre[["lat"]])^2 + ((lon - centre[["lon"]]) / asp)^2),
                    group = factor(type_names[cluster], type_names))
save_fig("19_distance", ggplot(geo, aes(km, morning_change)) +
  geom_hline(yintercept = 0, colour = "grey60") +
  geom_point(data = select(geo, -group), colour = "#dddddd", size = 1.5) +
  geom_point(colour = blue, size = 1.8) + facet_wrap(~group, ncol = 4) +
  labs(x = "Kilometres from the city hall square", y = "Bikes gained, 06:00 to 10:00",
       title = "How far from the centre is each kind of station?",
       subtitle = "Each panel highlights one group; grey dots are all stations.") + theme_chart, 11, 4.2)
cat("part 2 figures written to", dir_fig, "\n")
