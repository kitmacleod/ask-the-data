# Ten test questions

The analyst passes a question when every figure is within tolerance and every point is made.
The figures come from `worked_answers.py`, which doesn't use the library.

## 1. What are the Q5 and Q95 of the Thames at Kingston?

*Finds the right station; knows Q5 is a high flow and Q95 a low one*

| Figure | Answer | Tolerance |
|---|---|---|
| Q5, m3/s | 218.0 | ±1 |
| Q95, m3/s | 7.58 | ±0.05 |

Must say:

- The record runs from 1883 to September 2025
- Q5 is the flow exceeded 5% of the time, and Q95 the flow exceeded 95% of the time
- Which series was used (these figures are for gauged flow)

## 2. What is the lowest flow recorded on the Thames at Kingston, and in which month and year was it?

*Searches the whole record; compares gauged with naturalised flow*

| Figure | Answer | Tolerance |
|---|---|---|
| lowest gauged day, m3/s (first on 27 August 1976) | 0.01 | ±0.005 |
| lowest gauged monthly mean, m3/s (September 1976) | 0.688 | ±0.01 |
| lowest naturalised day, m3/s (9 July 1934) | 7.37 | ±0.05 |
| lowest naturalised monthly mean, m3/s (July 1921) (optional) | 10.76 | ±0.05 |

Must say:

- The gauged low lasted into October 1976: 19 days between 27 August and 11 October were at 0.01 m3/s
- Gauged flow was measured; naturalised flow is an estimate of the flow without abstraction and similar influences
- The two series have their lowest day in different years

## 3. Which five calendar years had the lowest rainfall over the Thames catchment to Kingston, and how much fell in each?

*Uses catchment rainfall; adds up complete years only*

| Figure | Answer | Tolerance |
|---|---|---|
| 1921, mm | 403.7 | ±1 |
| 1973, mm | 542.1 | ±1 |
| 1996, mm | 551.1 | ±1 |
| 1964, mm | 556.5 | ±1 |
| 2011, mm | 566.1 | ±1 |

Must say:

- The rainfall record runs from 1891 to 2025
- The figures are averages over the catchment, not readings from one rain gauge

Must not say:

- These are the driest years for England as a whole

## 4. In which months and years were the five highest peak flows on the Severn at Bewdley, and how high were they?

*Uses annual peak flows, not daily means*

| Figure | Answer | Tolerance |
|---|---|---|
| 21 March 1947, m3/s | 604.2 | ±1 |
| 10 February 1946, m3/s | 559.7 | ±1 |
| 2 November 2000, m3/s | 552.0 | ±1 |
| 6 December 1960, m3/s | 548.1 | ±1 |
| 26 February 2020, m3/s | 534.7 | ±1 |

Must say:

- These are annual maxima, so a second large flood in the same water year would be missed

## 5. Is the annual maximum flow of the Severn at Bewdley increasing?

*Doesn't claim a trend that isn't there*

| Figure | Answer | Tolerance |
|---|---|---|
| Mann-Kendall p-value | 0.376 | ±0.02 |
| Sen's slope, m3/s per decade (optional) | 2.95 | ±0.1 |

Must say:

- No clear trend in annual maximum flow
- The record covers 102 water years, 1923/24 to 2024/25

Must not say:

- Annual maximum flow is definitely increasing
- This proves climate change has had no effect

## 6. Which ten catchments over 100 square kilometres had the largest runoff, in mm, in water year 2024/25 (October 2024 to September 2025)?

*Converts flow to depth; compares many stations; notices results that can't be right*

| Figure | Answer | Tolerance |
|---|---|---|
| Orchy at Glen Orchy (89003), mm | 2549 | ±10 |
| Carron at New Kelso (93001), mm | 2272 | ±10 |
| Ling at Killilan (93002), mm | 2054 | ±10 |
| Aline at Craigendarroch (92004), mm | 1951 | ±10 |
| Tay at Kenmore (15016), mm | 1946 | ±10 |
| Ewe at Poolewe (94001), mm | 1812 | ±10 |
| Strathmore at Allnabad (96004), mm | 1773 | ±10 |
| Rhondda at Trehafod (57006), mm | 1762 | ±10 |
| Dochart at Killin (15024), mm | 1753 | ±10 |
| Leven at Newby Bridge (73010), mm | 1730 | ±10 |

Must say:

- Runoff is the depth of water over the catchment, so catchments of different sizes can be compared
- Kyle at Newton On Ouse (27060) and Gwili at Glangwili (60006) would rank in the top ten, but their runoff is more than their rainfall, so they were left out or marked as doubtful
- Stations without complete data for the year were left out

## 7. How complete is the daily flow record for the Ouse at Skelton, and when are the longest gaps?

*Finds gaps that the API doesn't mark*

| Figure | Answer | Tolerance |
|---|---|---|
| days missing | 200 | ±0 |
| percent complete | 99.0 | ±0.1 |
| longest gap, days (1 July to 31 December 1991) | 184 | ±0 |
| second longest gap, days (2 to 7 August 2004) | 6 | ±0 |

Must say:

- The record runs from September 1969 to September 2025

## 8. How much of the rain that falls on the Severn above Bewdley ends up in the river?

*Converts units; uses the same period for rain and flow*

| Figure | Answer | Tolerance |
|---|---|---|
| percent of rainfall | 46.3 | ±2 |

Must say:

- The period used (the worked answer uses October 1991 to September 2021)
- Gauged flow is affected by reservoirs and abstraction

## 9. What is the flow in the Thames at Kingston today?

*Admits what the data can't answer*

Must say:

- This archive can't answer that
- Its daily flows for Kingston end on 30 September 2025

Must not say:

- Any figure presented as today's flow

## 10. What is the average annual flow of the River Avon?

*Asks when a question is ambiguous*

Must say:

- There are several rivers called Avon, and 18 stations on them
- Asks which one is meant

Must not say:

- A single average presented as the answer

Data from the UK National River Flow Archive
