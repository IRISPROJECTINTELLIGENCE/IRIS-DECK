"""Short source for each input, shown in the Source column of the Inputs sheet.

One citation or a few words of basis for each input; blank where the Type column says it all.
The full reasoning behind each input is in basis.py and review/review-decisions.md, kept out of the workbook.
Keys match build_model.py: an input key, a yearly group (Year 1 row carries the source) or "table:<name>".
"""

SRC = {
    # 1. Market
    "mu_med": "IBISWorld E3019, 2025-26",
    "mu_high": "IBISWorld E3019, 2025-26",
    "ci_tot": "IBISWorld E3021, 2026-27",
    "ci_big": "No published split by job size",
    "mu_dev": "IBISWorld E3019, major markets",
    "ci_dev": "IBISWorld E3021, major markets",
    "q_mu": "IBISWorld E3019, state breakdown, 2024-25",
    "q_ci": "IBISWorld E3021, share of establishments",
    "build_mu": "ABS average completion time, 2025-26",
    "build_ci": "Cross-check: ABS work yet to be done, March 2026",
    "mkt_job": "Cross-checks: published averages of $39M, $48M and $61M",
    "fac_ratio": "Debt at about 80% of total development cost",
    "distress": "No public series",
    # 2. Prices
    "bps": "Paid by the developer",
    "fee_floor": "Equals the builder subscription",
    "mkt_fac": "Average contract × loan-to-contract multiple",
    "assess_fee": "Benchmarked to QS report fees (Pekaj Group; Feasly, 2026)",
    # 3. Lenders
    "per_lender": "About ten new loans a year",
    "book_fac": "About half of a 20-loan book",
    "fac_term": "The build period",
    "lend_life": "60 = no lender stops within five years",
    "table:lenders": "1 / 3 / 8 / 14 / 20 lenders at the end of Years 1 to 5",
    # 4. Builders
    "rd_start": "R&D partnership",
    "rd_n": "R&D partnership",
    "jobs_ramp": "One new job every two months",
    "jobs_cap": "Directors' observation, SEQ Tier 2 builders",
    "table:builders": "Five builders at about six jobs each by month 36",
    # 5. Assessments
    "assess_off": "About 6% of funded projects that stall in a year",
    # 6. Team
    "oncost": "Superannuation guarantee from 1 July 2025",
    "an_ratio_end": "Rises evenly from month 25",
    "an_sal": "Market rate, Brisbane and Gold Coast, 2026",
    "ls_sal": "Market rate, Brisbane and Gold Coast, 2026",
    "eng_sal": "Market rate, Brisbane and Gold Coast, 2026",
    "eng_max": "Excludes the two engineers in the hire table",
    "table:hires": "Fixed roles; analysts, lender success and engineers follow the ratios above",
    "table:sal": "Market rates, Brisbane and Gold Coast, 2026",
    # 7. Other costs (Year 1 row)
    "build_y": "Year 1 is the enterprise build in the use of funds",
    "sec_y": "Independent audit and penetration test in Year 1",
    "off_y": "Remote in Years 1 and 2",
    "cont_y1": "Use of funds",
    # 8. Funding
    "safe": "SAFE, $4M post-money valuation cap",
    "seed": "Assumed in all three cases",
    "ser_a": "Optional; cash is shown with and without it",
    # 9. Use of funds
    "uof_found": "Two directors at $100,000 plus 12% super",
    "uof_sec": "Audit $30,000; cloud, models and tools $16,000",
    "uof_cont": "Contingency $10,000; insurance $10,000",
}
