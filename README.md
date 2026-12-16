# Extreme temperature clustering: Heathrow 2010-2019

I built this over a weekend to test whether extreme hot / cold days are independent of each other

## What it does
I took daily temperature data from the Met Office MIDAS Open site (Heathrow, 2010 to 2019, about 3,700 days) and only kept the columns needed

- cleans it: combines the 12 hour readings into one daily max, checks the observation periods are consistent, removes duplicates and fills in any missing dates
- compares each day's max against the mean and spread of the previous 30 days to get a z-score
- flags the top 1% of z-scores as "extreme", which came out as 37 days, and plots them. This is a screening rule, not a proper hazard estimate
- counts how many of those days land within 3 days of each other and compares that to what you'd expect if extremes were independent
