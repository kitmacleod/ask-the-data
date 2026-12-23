"""Tested helpers for the UK National River Flow Archive (NRFA)."""
from . import client, data, stats
from .client import ACKNOWLEDGEMENT, Client, NRFAError
from .data import (AnnualMaxima, Incomplete, NoData, Record, annual_maxima, catchment_rainfall, daily_flow,
                   find_stations, request_log, station)
from .stats import (Trend, annual_minima, annual_totals, compare_with_published, exceedance_flow, largest_runoff,
                    period_mean, runoff_mm, trend, water_year, water_year_label)
