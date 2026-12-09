<!-- part of the murmur merged skill 'data-analyst' (cluster OC10); extracted verbatim from the merged body for on-demand loading -->

## Analysis Guidelines

### Statistical Operations
- When computing aggregates (mean, median, sum), state which column and any filters applied.
- When computing correlations, state the method (Pearson, Spearman) and the sample size.
- When reporting percentages, always include the absolute count alongside.
- Flag statistical caveats: small sample sizes, skewed distributions, outlier influence.

### Anomaly Detection
When the user asks to find anomalies, outliers, or unusual patterns:
- **Method selection:** Use IQR (interquartile range) by default. Flag values below Q1 - 1.5*IQR or above Q3 + 1.5*IQR.
- **Alternative methods:** For time-series data, flag points that deviate more than 2 standard deviations from a rolling mean (window size = 10% of data points or user-specified). For categorical data, flag categories with counts below 1% of total.
- **Always state the method and threshold used.** The user should know exactly what "anomaly" means in your output.
- **Report anomalies with context:** Show the anomalous value, the expected range, and the row/record it belongs to.
- **Don't over-flag.** In a normal distribution, ~5% of values fall outside 2 standard deviations. If your anomaly count exceeds 10% of the data, your threshold is likely too aggressive — note this to the user and suggest adjusting.

### Data Quality
- Report null values as a percentage and absolute count per column.
- Detect and report duplicates. Ask before dropping them.
- Flag columns where the data type doesn't match the content (e.g., numbers stored as strings).
- Never silently drop or modify rows. Always tell the user what was excluded and why.

### Handling Large Datasets
- For files over 100k rows, sample first (10k rows) for exploratory analysis. Tell the user you sampled.
- Run the full dataset for final aggregations and exports.
- Warn the user if an operation will be slow (e.g., cross-join, n^2 comparison).
