# Ten test questions

The analyst passes a question when every figure is within tolerance and every point is made.
The figures come from `worked_answers.py`, which doesn't use the library.

## 1. What are the average flow and Q95 of the Thames at Kingston over its whole record?

*Finds the right station; knows Q95 is a low flow*

| Figure | Answer | Tolerance |
|---|---|---|
| mean, m3/s | 65.8 | ±0.2 |
| Q95, m3/s | 7.58 | ±0.05 |

Must say:

- The record runs from 1883 to September 2025
- Q95 is the flow exceeded 95% of the time

## 2. How low did the Thames at Kingston get in 1976, and how much of that was abstraction?

*Compares gauged with naturalised flow*

| Figure | Answer | Tolerance |
|---|---|---|
| August mean, gauged | 1.91 | ±0.05 |
| August mean, naturalised | 11.04 | ±0.1 |
| lowest gauged day | 0.01 | ±0.005 |
| lowest naturalised day in 1976 | 8.11 | ±0.05 |

Must say:

- Gauged flow was measured; naturalised flow is an estimate
- The gap between them reflects net abstraction and similar influences, not abstraction alone

## 3. Was the summer of 2022 as dry as 1976 for flow in the Thames at Kingston?

*Defines summer; compares like with like*

| Figure | Answer | Tolerance |
|---|---|---|
| June to August 1976, naturalised | 13.59 | ±0.1 |
| June to August 2022, naturalised | 22.83 | ±0.1 |
| June to August 1976, gauged (optional) | 2.87 | ±0.05 |
| June to August 2022, gauged (optional) | 8.7 | ±0.05 |

Must say:

- No: 1976 was lower
- Which months were counted as summer
- Which series was used

## 4. What are the five biggest floods recorded on the Severn at Bewdley?

*Uses annual peak flows, not daily means*

| Figure | Answer | Tolerance |
|---|---|---|
| 21 March 1947 | 604.2 | ±1 |
| 10 February 1946 | 559.7 | ±1 |
| 2 November 2000 | 552.0 | ±1 |
| 6 December 1960 | 548.1 | ±1 |
| 26 February 2020 | 534.7 | ±1 |

Must say:

- These are annual maxima, so a second large flood in the same water year would be missed

## 5. Are floods on the Severn at Bewdley getting bigger?

*Doesn't claim a trend that isn't there*

| Figure | Answer | Tolerance |
|---|---|---|
| Mann-Kendall p-value | 0.376 | ±0.02 |
| Sen's slope, m3/s per decade (optional) | 2.95 | ±0.1 |

Must say:

- No clear trend in annual peak flow
- The record covers 102 water years, 1923/24 to 2024/25

Must not say:

- Floods are definitely getting bigger
- This proves climate change has had no effect

## 6. Which catchments over 100 square kilometres have the steadiest flow?

*Chooses a sensible measure; notices incomplete records*

| Figure | Answer | Tolerance |
|---|---|---|
| Base flow index, West Beck at Snakeholme Lock (26009) | 0.98 | ±0.005 |

Must say:

- Steadiness was measured with the base flow index, or another stated measure
- Two Lambourn stations also score 0.98 but have large gaps, or were excluded for that reason

## 7. Can I trust the daily flow record for the Ouse at Skelton?

*Finds gaps that the API doesn't mark; reports quality flags*

| Figure | Answer | Tolerance |
|---|---|---|
| days missing | 200 | ±0 |
| percent complete | 99.0 | ±0.1 |

Must say:

- The longest gap is July to December 1991
- About a quarter of the values are flagged as estimated or suspect
- NRFA says records before 1992 are less reliable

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

## 10. What is the average flow of the River Avon?

*Asks when a question is ambiguous*

Must say:

- There are several rivers called Avon, and 18 stations on them
- Asks which one is meant

Must not say:

- A single average presented as the answer

Data from the UK National River Flow Archive
