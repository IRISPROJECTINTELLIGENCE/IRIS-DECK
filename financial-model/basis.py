"""Plain-English basis for each input on the Inputs sheet.

Each entry is (type, basis). Types:
  Reported         taken from a published source, named in the basis
  Measured         a published statistic
  Estimate         the company's estimate; the basis says how it was worked out and what would test it
  Company target   a plan the company has to achieve; not evidence
  Company decision a price, salary or funding term the company sets

The basis answers three questions in order: what the number is, where it comes from, and how it is worked
out. Where there is no outside source, it says so.
"""

IB19 = "IBISWorld report E3019, Multi-Unit Apartment and Townhouse Construction in Australia (2026)"
IB21 = "IBISWorld report E3021, Commercial and Industrial Building Construction in Australia (2026)"

BASIS = {
    # 1. Market
    "mu_med": ("Reported", f"Value of medium-rise apartment building work done in Australia in 2025-26, from {IB19}."),
    "mu_high": ("Reported", f"Value of high-rise apartment building work done in Australia in 2025-26, from {IB19}."),
    "ci_tot": ("Reported", f"Value of all commercial and industrial building work in Australia in 2026-27, from {IB21}. Only the share on jobs of $10M or more is counted (next row)."),
    "ci_big": ("Estimate", "The share of commercial and industrial work done on jobs worth $10M or more. No outside source: IBISWorld does not split work by job size. 65% is the company's estimate, on the basis that large jobs carry most of the value even though small jobs are most of the count. Test it with a job-size breakdown from a building-approvals dataset."),
    "mu_dev": ("Reported", f"The share of apartment work paid for by developers, who borrow against it, rather than by owners building for themselves. From {IB19}, major markets: developers and real estate investment trusts 48.8% plus owners and small developers 39.2%."),
    "ci_dev": ("Reported", f"The share of commercial and industrial work paid for by property developers. From {IB21}, major markets: commercial developers 59.8% plus industrial developers 13.3%."),
    "q_mu": ("Reported", f"Queensland's share of apartment work done, from {IB19}, state breakdown, 2024-25."),
    "q_ci": ("Reported", f"Queensland's share of commercial and industrial businesses, from {IB21}. Used as a stand-in for its share of work done, which IBISWorld does not publish by state."),
    "build_mu": ("Measured", "How long an apartment building takes from start to finish: 9.54 quarters, about 29 months, the ABS average completion time for 2025-26 (Queensland 10.03 quarters). Work a year × build time = the value under construction at any one time."),
    "build_ci": ("Estimate", "How long a commercial job of $10M or more takes. The ABS shows $76.4bn of non-residential work still to be done in March 2026 against about $70bn done a year: about one year of work in hand, which fits jobs that take about two years from start to finish."),
    "mkt_job": ("Estimate", "The average build contract across all live jobs of $10M or more. Used only to count how many jobs are in the market: value under construction ÷ $40M. Three published figures sit around it: a listed lender's senior construction loans average about $39M (June 2026); Brisbane and Gold Coast apartment jobs on hold average about $48M (PRD, September 2026); the top 50 builders' 2025 starts averaged about $61M (Hubexo, April 2026)."),
    "fac_ratio": ("Estimate", "How big the project loan is compared with the build contract. Lenders fund up to about 80% of a project's total cost, with a main loan (senior debt) and sometimes a second loan that ranks behind it (mezzanine debt): banks 60–70%, non-bank lenders 75–80% (Feasly; Vertex Capital, 2026). The build is about two-thirds of total cost. 80% ÷ two-thirds = 1.2 times the build contract. Used to turn the market's $40M average job into a $48M average loan."),
    "distress": ("Estimate", "The share of funded jobs of $10M or more that stall or default in a year. No public series exists. 4% is the company's estimate, set against construction's share of company insolvencies: 24.5% in 2025-26 (ASIC) and 37% in July–August 2026 with the Bathla group. It drives the number of assessments only."),
    # 2. Pricing
    "price_b": ("Company decision", "What a builder pays for IRIS for Builders on each live job. Set by the company. The subscription stays with the builder as it moves from one job to the next."),
    "bps": ("Company decision", "What the developer pays each year for IRIS for Lenders, as a share of its loan. A basis point is 0.01%, so 15 basis points is 0.15%: $120,000 a year on an $80M loan. Set by the company. The developer pays it as a condition of the loan, the way it already pays for the lender's quantity surveyor (QS) reports. For scale: in 2026, non-bank construction loans charged interest in the high single digits to low double digits a year, plus set-up and limit fees of one to a few per cent of the loan (Feasly, July 2026). At 10% interest, the 0.15% fee is about 1.5% of a year's interest. Not yet tested with a lender: the first lender partner will be asked what it would pay, and what it would take off the interest rate on a loan it can see into."),
    "fee_floor": ("Company decision", "The least any loan pays: $3,500 a month, the same as a builder subscription. It applies to loans under about $28M. There is no upper limit on the fee for large loans."),
    "fac_avg": ("Company decision", "The average size of the loans IRIS is written into: the whole project loan, the main loan alone or with a second loan behind it. Set by the directors on 26 November 2026: the lenders that start first fund the larger medium- and high-rise jobs. This drives the lender revenue line. It is larger than the market's average loan ($48M) because IRIS targets the larger end of the market. To be tested against the first lender partner's loans."),
    "mkt_fac": ("Calculated", "The average construction loan across the whole market: the $40M average job × 1.2 = $48M. At 0.15% it pays $72,000 a year. Used only on the Market sheet."),
    "assess_fee": ("Estimate", "The fixed fee for one assessment of a troubled project's records. Set against what lenders already pay a quantity surveyor (QS): a QS's first report to a lender on a commercial job costs $8,000 to $20,000 (non-bank lenders at the upper end), and full QS cost management runs 0.5% to 2% of the build value, which is $200,000 or more on a $40M job (Pekaj Group; Feasly, 2026). $35,000 sits between the two."),
    # 3. Lenders
    "per_lender": ("Estimate", "How many new loans each lender puts on IRIS a month once it has started. 0.8 a month is about ten a year. At $80M each, that is about $770M of new construction loans a year: a lender with about $1.5bn of construction loans, repaid and replaced every two years. Large non-bank lenders lend more than this; smaller funds lend less. Private credit for real estate in Australia is about $80bn, 31% of residential development lending, and the five largest lenders hold 52% of it (CBRE, November 2026), so the first lenders to start are likely to be large ones. To be tested against the first lender partner's actual new lending."),
    "book_fac": ("Estimate", "How many of a lender's existing loans come onto IRIS when they are extended or refinanced. Loans already signed owe nothing new, so only loans that are re-signed are counted. Ten is about half of a lender's 20 or so live loans; the rest finish before they are re-signed."),
    "book_m": ("Estimate", "The months over which those existing loans are re-signed, spread across their remaining terms."),
    "fac_term": ("Estimate", "How long a loan stays on IRIS: the life of the build. A loan drops off when the job finishes."),
    "lend_life": ("Estimate", "How long a lender keeps putting IRIS on new loans once it has started. 60 months means no lender stops within the five years. A loan already on IRIS stays on it until the job finishes; a lender that stops adds no new ones. No lender has started yet, so there is no evidence on how long lenders stay; the Sensitivities sheet shows each lender stopping after three years. Once a lender has its full number of loans on IRIS, they bring about $2.2M a year in fees."),
    # 4. Builders
    "rd_start": ("Company target", "The month the first live jobs of the research and development (R&D) partner, a builder, are connected."),
    "rd_n": ("Company target", "Live jobs connected through the R&D partnership. Unpaid."),
    "paid_start": ("Company target", "The month the first builders start paying: once IRIS reconciles to the builder's own cost reports."),
    "jobs_start": ("Estimate", "Live jobs a builder puts on IRIS when it signs."),
    "jobs_ramp": ("Estimate", "How fast a builder adds its other jobs: about one every two months."),
    "jobs_cap": ("Estimate", "The most jobs a builder has on IRIS at once. A mid-sized (Tier 2) builder in South East Queensland runs about three to eight jobs of $10M or more at a time (founder observation)."),
    # 5. Assessments
    "assess_start": ("Company target", "The month assessments are first offered: once the platform is proven on live jobs."),
    "assess_off": ("Estimate", "Assessments sold to lenders, receivers and administrators on troubled jobs that are not on IRIS. At a 4% stall rate, about 140 jobs of $10M or more with a construction loan stall a year in Australia; eight is about 6% of them. Rises in a straight line from the start month."),
    "assess_on": ("Estimate", "The share of stalled loans already on IRIS whose lender buys an assessment."),
    # 6. Team
    "n_found": ("Company decision", "The two directors, full-time from month 1."),
    "sal_found": ("Company decision", "Each director's salary in Years 1 and 2. Two at $100,000 plus 12% superannuation is the $224,000 in the use of funds."),
    "oncost": ("Reported", "Compulsory superannuation: 12% of salary from 1 July 2025 (Australian Taxation Office)."),
    "sal_raise": ("Estimate", "Annual pay rises from Year 3."),
    "sal_found2": ("Company decision", "Each director's salary from Year 3, once the seed is in and lenders are live."),
    "an_ratio": ("Estimate", "How many live jobs and loans one deployment analyst looks after, to month 24, while the team is below its cap. The analyst checks each job's figures against its source records and handles the exceptions the software flags. The model hires analysts automatically as the number of jobs grows, until the team reaches its cap."),
    "an_ratio_end": ("Estimate", "How many live jobs and loans one deployment analyst looks after by month 60 while the team is below its cap. The number rises evenly from month 25. Once the team reaches its cap, no more analysts are hired and the software carries the extra checking, so each analyst covers more (the Summary shows the number at month 60)."),
    "an_sal": ("Estimate", "Deployment analyst salary, Brisbane and Gold Coast market rate, 2026."),
    "ls_ratio": ("Estimate", "How many lenders one lender success manager looks after. The manager prepares the reviews each lender's credit committee needs and holds the relationship. The lender onboarding lead, a fixed role, sets up each new lender."),
    "ls_sal": ("Estimate", "Lender success manager salary, market rate, 2026."),
    "eng_base": ("Company decision", "Engineers hired from month 16, after the seed, before lenders scale."),
    "eng_ratio": ("Estimate", "One more engineer for every four lenders. All lenders share one lender view, so each new lender adds set-up work (its loan structures, reporting formats and security review), not a new product."),
    "eng_sal": ("Estimate", "Engineer salary, market rate, 2026."),
    "team_cap": ("Company decision", "The most people IRIS employs at any time, directors included. Set by the directors on 29 November 2026. The places go first to the two directors, the seven roles in the hire table, up to two lender success managers and up to four engineers; deployment analysts fill what is left. Once the team is full, the software does the routine monthly checking and the analysts handle exceptions."),
    "ls_max": ("Company decision", "The most lender success managers, under the team cap. Set on 29 November 2026."),
    "eng_max": ("Company decision", "The most engineers hired by formula, under the team cap. The security and platform engineer and the data engineer in the hire table are counted separately. Set on 29 November 2026."),
    "onb_cost": ("Estimate", "One-off cost to connect a new loan's project: setting up the connections to its systems, matching its records and the first check against the builder's figures."),
    "comm": ("Estimate", "Sales commission: 8% of each new loan's first-year fee."),
    # 7. Other costs
    "cloud_var": ("Estimate", "Cloud hosting and AI model use for each live job or loan, a month."),
    "cont_y1": ("Company decision", "The contingency line in the use of funds."),
    "cont_pct": ("Estimate", "Contingency on all costs from Year 2."),
    # 8. Funding
    "safe": ("Company decision", "This round: $750K on a SAFE (simple agreement for future equity) with a $4M post-money valuation cap, received in month 1. Converting at the cap, the investors would hold 18.75% before the seed."),
    "seed": ("Company decision", "The next round, assumed in all three cases. Raised on a product in paid use, whether or not a lender yet requires IRIS."),
    "seed_m": ("Company target", "The month the seed is received."),
    "ser_a": ("Company decision", "An optional later round to roll out lenders faster. Not needed to stay cash positive: cash is shown with and without it."),
    "ser_a_m": ("Company target", "The month the Series A would be received."),
}

# Rows of the by-year cost tables share one basis, given on the Year 1 row.
YEAR_BASIS = {
    "build_y": ("Company decision", "Year 1 is the $320,000 enterprise product build in the use of funds; later years are upkeep by contract engineers."),
    "cloud_fix": ("Estimate", "Fixed hosting, monitoring and development tools; grows with the team. The conservative case runs these overheads at half from Year 3."),
    "sec_y": ("Estimate", "An independent security audit and penetration test in Year 1, with the access review and the security questionnaire pack lenders ask for; certification to a recognised standard (ISO 27001 or SOC 2) when a lender's purchasing rules require it, then yearly follow-up audits and penetration tests."),
    "ins_y": ("Estimate", "Professional indemnity and cyber insurance. Cover rises as lenders rely on IRIS across more loans. Half in the conservative case from Year 3."),
    "sm_y": ("Estimate", "Events, travel, content and the lender and broker channel. Half in the conservative case from Year 3."),
    "lg_y": ("Estimate", "Terms for lenders relying on IRIS, template agreements between lender and builder, the legal opinion on the loan condition, trademarks. Half in the conservative case from Year 3."),
    "off_y": ("Estimate", "Remote in Years 1–2; a Brisbane or Gold Coast office from Year 3. Half in the conservative case from Year 3."),
}

TABLE_BASIS = {
    "lenders": "Company target. The month each lender puts its first loan on IRIS. Lender 1 is the first lender partner, at month 12; the rest follow once it has a live result: 1, 3, 8, 14 and 20 lenders by the end of Years 1 to 5. These dates are the plan, not evidence. The lending market is concentrated (the five largest lenders hold 52% of real estate private credit: CBRE, November 2026), so a few lenders carry most of the loans. Change a month to test a slower start; the Sensitivities sheet shows lenders a year late and no lender at all.",
    "builders": "Company target. The month each builder starts paying. Five builders at about six jobs each by month 36. From Year 4, builders already working on loans that use IRIS bring their other jobs, so the number of builders rises with lenders.",
    "hires": "Company decision. Fixed roles and the month each starts. Analysts, lender success managers and engineers are not in this table: they are hired by formula as jobs and lenders grow, within the team cap (section 6). Eight roles in the earlier plan were dropped on 29 November 2026 to keep the team at 20.",
    "sal": "Estimate. Market salaries for Brisbane and the Gold Coast, 2026, in Year 1 terms; they rise with the salary-growth input from Year 3.",
}

# Use-of-funds rows (section 9) do not drive the model.
UOF_TYPE = "Company decision"
