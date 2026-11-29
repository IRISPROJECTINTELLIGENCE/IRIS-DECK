"""Build the IRIS five-year market, revenue, cost and cash model (openpyxl, formulas only).

Run: python3 build_model.py <output.xlsx>
All inputs live on the Inputs sheet (three cases side by side: Base, Upside, Conservative).
Every other number is a formula. Month 1 is the month the pre-seed round closes.
Version of 26 November 2026: five years, three revenue lines, lender book conversion (D-37), terms of D-39.
D-49 (owner, 26 November): one average facility for the market and the lender line, contract value × debt
multiple, flexed by case. D-52: the market counts jobs at the $40M market average; the lender line uses the facilities under IRIS.
D-50 (owner, 26 November): facilities under IRIS of $80M base, $102M upside, $48M conservative, entered directly.
D-54 (26 November): the serviceable market is the jobs that carry a construction facility, nationally, so the three
tiers nest; Queensland is shown as the first market. D-55: a lender-retention input (no base-case change) and the
downside cases on the Sensitivities sheet; the Summary adds the run-rate bridge and the contribution per facility.
The investor copy (D-47): labels cleared of internal references, the round's use of funds added to the Inputs
and Summary sheets. D-48 (owner, 26 November): the developer-direct line of the 4 November build is removed,
and the workbook is formatted as plain Excel (Calibri 11, black text, bold headings, thin rules, no fills).
29 November 2026: every label and note rewritten in plain English, and a How it works sheet that walks through
the model step by step. No input or formula changed.
"""
import sys
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as CL

OUT = sys.argv[1]
import os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from basis import BASIS, YEAR_BASIS, TABLE_BASIS
# Sensitivity runs pass input changes as JSON: {"key": [base, upside, conservative]} or {"table:lenders_shift": months}.
OVERRIDE = json.loads(os.environ.get("IRIS_OVERRIDE", "{}"))
SENS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sensitivities.json")
FONT = "Calibri"
BLUE = BLACK = GREEN = GREY = "000000"  # one text colour: inputs sit on the Inputs sheet, the rest is formula


def font(color=BLACK, bold=False, italic=False, size=11):
    """Excel's default text: Calibri 11, black. The colour and italic arguments are accepted and not applied."""
    return Font(name=FONT, bold=bold, size=size, family=2, scheme="minor")


# Plain Excel look: no cell fills. Headers carry a thin rule beneath, totals a thin rule above.
FILL_SEC = FILL_KEY = FILL_OUT = PatternFill(fill_type=None)
TOPLINE = Border(top=Side(style="thin"))
BOTTOMLINE = Border(bottom=Side(style="thin"))

F_MONEY = '$#,##0;($#,##0);"-"'
F_MONEY_M = '$#,##0.0;($#,##0.0);"-"'
F_BN = '#,##0.0;(#,##0.0);"-"'
F_PCT = '0.0%;(0.0%);"-"'
F_CNT = '#,##0;(#,##0);"-"'
F_CNT1 = '#,##0.0;(#,##0.0);"-"'
F_NUM = '#,##0.0;(#,##0.0);"-"'
F_INT = '0'
F_NONE = '[=99]"None";0'  # the working rows use 99 for 'cash does not fall below zero'

CASES = [("base", "B", "Base"), ("up", "C", "Upside"), ("cons", "D", "Conservative")]
MONTHS = 60
YEARS = 5

wb = openpyxl.Workbook()
wi = wb.active
wi.title = "Inputs"
REF = {}
VAL = {}  # base-case value of each input, used to write the How it works sheet


def setw(ws, widths):
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


setw(wi, {"A": 76, "B": 13, "C": 13, "D": 13, "E": 26, "F": 18, "G": 120})
wi["A1"] = "IRIS five-year model: inputs (every assumption)"
wi["A1"].font = font(bold=True, size=14)
wi["A2"] = ("Every assumption in the model is on this sheet. Columns B, C and D hold the three cases: Base (the plan), Upside and Conservative. "
            "Column E is the unit, F the type of number and G where it comes from. A row marked Calculated is worked out from the rows it names. "
            "Money is in Australian dollars, excluding GST. Month 1 is the month the pre-seed round closes. "
            "A blank start month means that lender, builder, hire or round does not happen within the five years in that case.")
wi["A2"].font = font(GREY, italic=True)
for i, h in enumerate(["Input", "Base", "Upside", "Conservative", "Unit", "Type", "Where the number comes from"], 1):
    c = wi.cell(row=4, column=i, value=h)
    c.font = font(bold=True)
    c.border = BOTTOMLINE
    if 2 <= i <= 4:
        c.alignment = Alignment(horizontal="right")
    elif i == 5:
        c.alignment = Alignment(indent=1)
wi.freeze_panes = "A5"
row = 5


def section(title):
    global row
    row += 1
    c = wi.cell(row=row, column=1, value=title)
    c.font = font(bold=True)
    for col in range(1, 8):
        wi.cell(row=row, column=col).fill = FILL_SEC
    row += 1


def inp(key, label, base, up, cons, unit, typ, source, fmt, key_decision=False):
    global row
    if key in BASIS:
        typ, source = BASIS[key]
    elif key[:-1] in YEAR_BASIS:
        typ = YEAR_BASIS[key[:-1]][0]
        source = YEAR_BASIS[key[:-1]][1] if key.endswith("1") else "Same basis as the Year 1 row above."
    if key in OVERRIDE:
        base, up, cons = OVERRIDE[key]
    VAL[key] = base
    wi.cell(row=row, column=1, value=label).font = font()
    for col, val in ((2, base), (3, up), (4, cons)):
        c = wi.cell(row=row, column=col, value=(None if val == 999 else val))
        c.font = font(BLUE)
        c.number_format = fmt
        if key_decision:
            c.fill = FILL_KEY
    u = wi.cell(row=row, column=5, value=unit)
    u.font = font(GREY)
    u.alignment = Alignment(indent=1)  # a gap between the right-aligned figures and their unit
    wi.cell(row=row, column=6, value=typ).font = font(GREY)
    s = wi.cell(row=row, column=7, value=source)
    s.font = font(GREY)
    s.alignment = Alignment(wrap_text=True, vertical="top")
    REF[key] = row
    row += 1


def derived(key, label, fn, unit, source, fmt):
    """A row on the Inputs sheet worked out from other inputs: one formula for each case."""
    global row
    wi.cell(row=row, column=1, value=label).font = font()
    for col, letter in ((2, "B"), (3, "C"), (4, "D")):
        c = wi.cell(row=row, column=col, value=fn(letter))
        c.font = font()
        c.number_format = fmt
    u = wi.cell(row=row, column=5, value=unit)
    u.font = font(GREY)
    u.alignment = Alignment(indent=1)
    wi.cell(row=row, column=6, value="Calculated").font = font(GREY)
    if key in BASIS:
        source = BASIS[key][1]
    sc = wi.cell(row=row, column=7, value=source)
    sc.font = font(GREY)
    sc.alignment = Alignment(wrap_text=True, vertical="top")
    REF[key] = row
    row += 1


def table(key, title, rows_, header, source, fmt=F_INT):
    global row
    source = TABLE_BASIS.get(key, source)
    shift = OVERRIDE.get(f"table:{key}_shift")
    if shift:
        rows_ = [(r[0], (999 if r[1] == 999 or r[1] + shift > 60 else r[1] + shift), r[2], r[3]) for r in rows_]
    wi.cell(row=row, column=1, value=title).font = font(bold=True)
    s = wi.cell(row=row, column=7, value=source)
    s.font = font(GREY)
    s.alignment = Alignment(wrap_text=True, vertical="top")
    row += 1
    for i, h in enumerate(header, 1):
        c = wi.cell(row=row, column=i, value=h)
        c.font = font(bold=True)
        c.border = BOTTOMLINE
        if i > 1:
            c.alignment = Alignment(horizontal="right")
    row += 1
    first = row
    for r in rows_:
        wi.cell(row=row, column=1, value=r[0]).font = font()
        for col, val in zip((2, 3, 4), r[1:4]):
            c = wi.cell(row=row, column=col, value=(None if val == 999 else val))
            c.font = font(BLUE)
            c.number_format = fmt
        row += 1
    REF[key] = (first, row - 1)
    row += 1


IB19 = "IBISWorld E3019 Multi-Unit Apartment and Townhouse Construction in Australia (2026)"
IB21 = "IBISWorld E3021 Commercial and Industrial Building Construction in Australia (2026)"

section("1. The market: building work in Australia (used on the Market sheet)")
for key, label, val, src in [
    ("mu_med", "Apartment building work a year: medium-rise (4 to 8 storeys)", 18.9, IB19 + ", 2025-26: $18.9bn."),
    ("mu_high", "Apartment building work a year: high-rise (9 storeys and up)", 14.6, IB19 + ", 2025-26: $14.6bn."),
    ("ci_tot", "Commercial and industrial building work a year, all job sizes", 70.9, IB21 + ", 2026-27: $70.9bn."),
]:
    inp(key, label, val, val, val, "A$bn a year", "Reported", src, F_BN)
inp("ci_big", "Share of commercial and industrial work on jobs of $10M or more", 0.65, 0.65, 0.65, "% of value", "Estimate",
    "IBISWorld does not split by job size. Cross-check: the top 50 builders started 722 projects worth $43.9bn in 2025, about $61M each (Hubexo, April 2026).", F_PCT)
inp("mu_dev", "Share of apartment work paid for by developers", 0.88, 0.88, 0.88, "% of value", "Reported", IB19 + ", major markets: developers and REITs 48.8% plus owners and small developers 39.2%.", F_PCT)
inp("ci_dev", "Share of commercial and industrial work paid for by developers", 0.731, 0.731, 0.731, "% of value", "Reported", IB21 + ", major markets: commercial 59.8% plus industrial 13.3% property developers.", F_PCT)
inp("q_mu", "Queensland's share of apartment work", 0.196, 0.196, 0.196, "% of value", "Reported", IB19 + ", geographic breakdown, 2024-25.", F_PCT)
inp("q_ci", "Queensland's share of commercial and industrial work", 0.182, 0.182, 0.182, "% of value", "Reported (proxy)", IB21 + ", share of establishments; used as the proxy for work done.", F_PCT)
inp("build_mu", "Time to build an apartment project", 29, 29, 29, "months", "Measured", "ABS average completion time, FY2025-26: 9.54 quarters (10.03 in Queensland).", F_INT)
inp("build_ci", "Time to build a commercial or industrial job of $10M or more", 24, 24, 24, "months", "Estimate", "Cross-check: ABS non-residential work yet to be done $76.4bn at March 2026 against about $70bn of work a year.", F_INT)
inp("mkt_job", "Average build contract across the market (jobs of $10M or more)", 40, 40, 40, "A$M", "Estimate", "Counts the live jobs in the market. Cross-checks: SEQ apartment jobs on hold average about $48M (PRD, Sep 2026); a listed lender's senior construction loans about $39M (Jun 2026); the top 50 builders' 2025 starts averaged about $61M (Hubexo, April 2026). Kept apart from the facilities under IRIS below (D-52), so targeting larger jobs does not shrink the count of jobs in the market.", F_NUM)
inp("fac_ratio", "Size of the project loan compared with the build contract", 1.2, 1.2, 1.2, "times", "Estimate",
    "The fee is charged on the whole debt facility, senior alone or senior plus mezzanine. Lenders fund 60–80% of total development cost (banks 60–70%, non-banks 75–80%: Feasly, Vertex Capital 2026) and the build is about two-thirds of that cost. Senior plus mezzanine at 80% of cost is 1.2 times the build contract. Used to turn the market's average job into an average facility.", '0.00')
inp("distress", "Share of jobs with a construction loan that stall or default in a year", 0.04, 0.05, 0.03, "% a year", "Estimate",
    "Construction was 24.5% of FY2025-26 insolvencies (3,472 of 14,153, ASIC) and 37% in July–August 2026 with Bathla. There is no public series for funded $10M-plus projects; 4% is the company's estimate.", F_PCT)

section("2. Prices")
inp("price_b", "IRIS for Builders: subscription per live job", 3500, 3500, 3500, "A$ a month", "Company", "Follows the builder across its jobs.", F_MONEY)
inp("bps", "IRIS for Lenders: fee on each loan, a year", 15, 15, 12.5, "basis points (15 = 0.15%)", "Company", "On the full project debt stack, paid by the developer as a condition of the facility, as it pays the QS. Cross-check: QS progress monitoring on a job of this size is in the same range (Pekaj Group 2026; Feasly 2026).", '0.0')
inp("fee_floor", "Lowest fee on any loan", 3500, 3500, 3500, "A$ a month", "Company", "No facility pays less than a builder subscription.", F_MONEY)
inp("fac_avg", "Average size of the loans using IRIS", 80, 102, 48, "A$M", "Company decision", "The size of the facilities IRIS is written into, senior debt alone or senior with mezzanine. Set by the owner on 26 November 2026: the lenders that adopt first write the larger mid- and high-rise jobs. Base $80M is $120,000 a year at 15 bps; no cap (D-51). Drives the lender line only; the market is sized on the market average job above.", F_NUM)
derived("mkt_fac", "Average size of a construction loan across the market", lambda L: f"={L}{REF['mkt_job']}*{L}{REF['fac_ratio']}", "A$M", "Market average job × debt multiple; prices the facility fee in the Market sheet ($48M, $72,000 a year at 15 bps).", F_NUM)
inp("assess_fee", "Fee for one distressed-project assessment", 35000, 45000, 25000, "A$", "Estimate (benchmarked)",
    "Benchmark: a QS initial financier's report on a commercial job is $8,000–20,000, non-bank lenders at the upper end; a final account review $2,000–5,000 (Pekaj Group, 2026); full QS cost management runs 0.5–2% of build value (Feasly, 2026). An assessment on a stalled $40M job sits between an initial report and a cost-management engagement.", F_MONEY)

section("3. IRIS for Lenders: how many lenders and loans")
inp("per_lender", "New loans each lender puts on IRIS a month, once started", 0.8, 1.0, 0.5, "loans a month", "Estimate",
    "About ten facilities a year of $80M, roughly $770M of originations: a construction book of about $1.5bn turning over on 24-month terms. Larger lenders write more; the average across twenty includes smaller funds.", "0.00")
inp("book_fac", "Existing loans each lender brings onto IRIS when they are re-signed", 10, 14, 6, "loans", "Estimate",
    "A lender's live book re-papers at extensions and refinances; about half of a 20-facility book is assumed to come under the condition in the 18 months after adoption. The rest completes before it re-papers.", F_INT)
inp("book_m", "Months over which those existing loans are re-signed", 18, 15, 24, "months", "Estimate", "Extensions and refinances fall across the book's remaining terms.", F_INT)
inp("fac_term", "Months each loan stays on IRIS (the build)", 24, 24, 24, "months", "Estimate", "Facilities leave the count at completion.", F_INT)
inp("lend_life", "Months each lender keeps adding new loans after it starts", 60, 60, 60, "months", "Estimate", "Retention. 60 means no lender stops within the five years.", F_INT)
table("lenders", "Lender start dates: the month each lender puts its first loan on IRIS",
      [(f"Lender {i}", b, u, c) for i, (b, u, c) in enumerate([
          (12, 12, 12), (18, 17, 21), (22, 20, 27), (26, 23, 33), (29, 26, 40), (32, 28, 48), (34, 30, 56), (36, 32, 999),
          (39, 34, 999), (41, 36, 999), (43, 38, 999), (45, 40, 999), (47, 42, 999), (48, 44, 999), (50, 46, 999), (52, 48, 999),
          (54, 50, 999), (56, 52, 999), (58, 54, 999), (60, 56, 999)], 1)],
      ["Lender", "Base", "Upside", "Conservative"],
      "Company target: 1 / 3 / 8 / 14 / 20 lenders by the end of Years 1–5. The design partner is lender 1 (month 12). Lenders 2 onwards follow a live result at lender 1.")

section("4. IRIS for Builders: how many builders and jobs")
inp("rd_start", "Month the research partner's trial jobs start", 3, 3, 3, "month", "Company", "Two live jobs connected through the R&D partnership by month 3.", F_INT)
inp("rd_n", "Trial jobs with the research partner (unpaid)", 2, 2, 2, "jobs", "Company", "", F_INT)
inp("paid_start", "Month the first builders start paying", 6, 6, 7, "month", "Company", "After the position reconciles to the builder's own cost reports.", F_INT)
inp("jobs_start", "Jobs each builder puts on IRIS when it signs", 2, 2, 2, "jobs", "Company", "", F_INT)
inp("jobs_ramp", "Further jobs each builder adds a month", 0.5, 0.5, 0.33, "jobs a month", "Estimate", "A new job about once in two months.", "0.00")
inp("jobs_cap", "Most jobs one builder has on IRIS at once", 6, 7, 5, "jobs", "Estimate", "A SEQ Tier 2 builder runs about three to eight jobs of $10M or more at a time (founder observation).", F_INT)
table("builders", "Builder start dates: the month each builder starts paying",
      [(f"Builder {i}", b, u, c) for i, (b, u, c) in enumerate([
          (6, 6, 7), (6, 6, 7), (12, 11, 15), (20, 17, 24), (28, 22, 33), (33, 26, 42), (37, 30, 51), (40, 33, 60), (43, 36, 999), (46, 39, 999),
          (48, 42, 999), (50, 44, 999), (52, 46, 999), (54, 48, 999), (56, 50, 999), (58, 52, 999), (60, 54, 999), (999, 56, 999), (999, 58, 999), (999, 60, 999)], 1)],
      ["Builder", "Base", "Upside", "Conservative"],
      "Company target: five builders at about six jobs each by month 36, and a sixth from month 33. From Year 4 builders under a lender condition bring their other jobs and the count rises with lender adoption.")


section("5. Distressed-project assessments")
inp("assess_start", "Month assessments are first offered", 30, 27, 36, "month", "Company", "After the platform is proven on live jobs.", F_INT)
inp("assess_off", "Assessments a year on projects not using IRIS, by Year 5", 8, 12, 3, "assessments a year", "Estimate",
    "Lenders, receivers and administrators on projects not under the condition. Ramps linearly from the start month. About 140 funded $10M-plus projects a year stall nationally at a 4% rate; 8 is about 6% of them.", F_INT)
inp("assess_on", "Share of stalled loans on IRIS whose lender buys an assessment", 0.6, 0.75, 0.4, "%", "Estimate", "A lender already on IRIS usually needs the assessment when a facility stalls.", F_PCT)

section("6. Team and staff costs")
inp("n_found", "Directors (the two founders), full-time from month 1", 2, 2, 2, "people", "Company", "", F_INT)
inp("sal_found", "Director salary each, Years 1 and 2", 100000, 100000, 100000, "A$ a year", "Company decision", "", F_MONEY, key_decision=True)
inp("oncost", "Superannuation on top of salaries", 0.12, 0.12, 0.12, "% of salary", "Reported", "Superannuation guarantee 12% from 1 July 2025.", F_PCT)
inp("sal_raise", "Pay rise a year, from Year 3", 0.03, 0.03, 0.03, "% a year", "Estimate", "", F_PCT)
inp("sal_found2", "Director salary each, from Year 3", 180000, 180000, 150000, "A$ a year", "Company", "Market rate once the seed is in and lenders are live.", F_MONEY)
inp("an_ratio", "Jobs and loans one deployment analyst looks after, to month 24", 8, 10, 10, "per analyst", "Estimate", "An analyst keeps each position checked against its source records monthly; about eight live jobs each at launch. Analysts are hired by formula as the count grows.", F_INT)
inp("an_ratio_end", "Jobs and loans one deployment analyst looks after, by month 60", 15, 15, 15, "per analyst", "Estimate", "The software takes on more of the monthly checking as it matures: the ratio rises evenly from month 25 to month 60 (D-59).", F_INT)
inp("an_sal", "Deployment analyst salary", 110000, 110000, 110000, "A$ a year", "Estimate", "", F_MONEY)
inp("ls_ratio", "Lenders one lender success manager looks after", 4, 4, 4, "per manager", "Estimate", "Runs credit-committee reviews and holds the relationship; the lender onboarding lead (a fixed role) sets up each book (D-59).", F_INT)
inp("ls_sal", "Lender success manager salary", 140000, 140000, 140000, "A$ a year", "Estimate", "", F_MONEY)
inp("eng_base", "Engineers from month 16, before extra ones for lenders", 2, 2, 1, "people", "Company", "Connectors, platform, reliability.", F_INT)
inp("eng_ratio", "Lenders for each extra engineer", 4, 4, 4, "per engineer", "Estimate", "The lender view is shared across lenders: each new lender adds set-up work (facility structures, reporting formats, security review), not a new product (D-59).", "0.0")
inp("eng_sal", "Engineer salary", 170000, 170000, 170000, "A$ a year", "Estimate", "", F_MONEY)
inp("team_cap", "Most people on the team at any time", 20, 20, 20, "people", "Company decision", "", F_INT, key_decision=True)
inp("ls_max", "Most lender success managers", 2, 2, 2, "people", "Company decision", "", F_INT)
inp("eng_max", "Most engineers, besides the two engineering roles in the hire table", 4, 4, 4, "people", "Company decision", "", F_INT)
inp("onb_cost", "One-off cost to connect each new loan", 4000, 4000, 5000, "A$", "Estimate", "Connector setup, record mapping and the first reconciliation, mostly contractor and analyst time.", F_MONEY)
inp("comm", "Sales commission on each new loan", 0.08, 0.08, 0.08, "% of its first-year fee", "Estimate", "Paid on each new facility's first-year fee.", F_PCT)
HIRES = [
    ("Commercial lead (lenders and builders)", 160000, 16, 14, 19),
    ("Lender onboarding lead", 150000, 18, 16, 999),
    ("Head of product and risk", 180000, 22, 19, 999),
    ("Security and platform engineer", 170000, 34, 29, 999),
    ("Sales, lenders", 160000, 37, 31, 999),
    ("Finance and operations", 130000, 38, 33, 999),
    ("Data and machine-learning engineer", 180000, 45, 39, 999),
]
# 29 November 2026 (owner, D-60): the team is capped at 20 people. Eight roles of the earlier table were dropped
# (product manager, second lender salesperson, head of sales, second data engineer, two support roles, marketing,
# legal and compliance); their work sits with the directors, the roles above and outside advisers.
table("hires", "Other hires: the month each role starts",
      [(r[0], r[2], r[3], r[4]) for r in HIRES], ["Role", "Base", "Upside", "Conservative"],
      "Fixed roles. Deployment analysts, lender success managers and engineers are hired by formula as facilities and lenders grow (inputs above). Salaries in the next table.")
table("sal", "Salaries for those hires (A$ a year in Year 1; rising with the pay-rise input from Year 3)",
      [(r[0], r[1], r[1], r[1]) for r in HIRES], ["Role", "Base", "Upside", "Conservative"], "Market rates for Brisbane and Gold Coast, 2026 (estimate).", F_MONEY)

section("7. Other costs")
for key, label, vals, unit, typ, src in [
    ("build_y", "Platform build and contract engineering, by year", [320000, 90000, 90000, 60000, 60000], "A$ a year", "Company", "Year 1 is the enterprise product build in the use of funds."),
    ("cloud_fix", "Cloud, AI models and tools, fixed part, by year", [9600, 24000, 60000, 120000, 180000], "A$ a year", "Estimate", "Hosting, monitoring, development tools; grows with the team."),
    ("sec_y", "Security audit, penetration testing and certification, by year", [30000, 35000, 60000, 80000, 100000], "A$ a year", "Estimate", "An independent security audit and penetration test in Year 1; certification when a lender's procurement requires it."),
    ("ins_y", "Insurance (professional indemnity and cyber), by year", [10000, 45000, 150000, 300000, 500000], "A$ a year", "Estimate", "Lender reliance raises professional indemnity cover as facilities under the condition grow."),
    ("sm_y", "Sales and marketing, other than salaries, by year", [20000, 120000, 400000, 1000000, 1600000], "A$ a year", "Estimate", "Events, travel, content, lender and broker channel."),
    ("lg_y", "Legal, accounting and intellectual property, by year", [20000, 40000, 120000, 220000, 320000], "A$ a year", "Estimate", "Reliance terms, side-deed templates, mandate opinion, trademarks."),
    ("off_y", "Office and overheads, by year", [0, 12000, 90000, 300000, 480000], "A$ a year", "Estimate", "Remote in Years 1–2; Brisbane or Gold Coast office from Year 3."),
]:
    for yi, v in enumerate(vals, 1):
        vc = v if (yi <= 2 or key in ("build_y", "sec_y")) else round(v * 0.5, -3)
        inp(f"{key}{yi}", f"{label}: Year {yi}", v, v, vc, unit, typ, (src + " Conservative runs non-salary overheads at half from Year 3.") if yi == 1 else "", F_MONEY)
inp("cloud_var", "Cloud and AI model use per live job or loan", 250, 250, 300, "A$ a month", "Estimate", "Model inference, storage and connectors per live job.", F_MONEY)
inp("cont_y1", "Contingency, Year 1", 10000, 10000, 10000, "A$", "Company", "Use of funds contingency line.", F_MONEY)
inp("cont_pct", "Contingency, Years 2–5", 0.05, 0.05, 0.05, "% of costs", "Estimate", "", F_PCT)

section("8. Funding rounds")
inp("safe", "Pre-seed round (a SAFE), received in month 1", 750000, 750000, 750000, "A$", "Company decision", "$750K SAFE at a $4M post-money valuation cap.", F_MONEY, key_decision=True)
inp("seed", "Seed round", 3000000, 3000000, 3000000, "A$", "Company", "Seed in months 15–18, raised on a product in paid use.", F_MONEY)
inp("seed_m", "Month the seed round is received", 15, 15, 15, "month", "Company", "", F_INT)
inp("ser_a", "Series A round (optional; shown separately)", 8000000, 8000000, 0, "A$", "Company", "Optional: funds a faster lender rollout and national sales from Year 4. Cash is shown with and without it.", F_MONEY)
inp("ser_a_m", "Month the Series A is received", 36, 33, 999, "month", "Company", "", F_INT)

# The budget the pre-seed round is raised against. These seven lines do not drive the model: Year 1 costs come from
# sections 6 and 7. The Summary sheet sets the two side by side and bridges the round to cash at the end of Year 1.
section("9. How the pre-seed round will be spent (beside Year 1 costs on the Summary sheet; does not drive the model)")
for key, label, val, src in [
    ("uof_build", "Enterprise product build", 320000, "The production platform, built with an engineering partner."),
    ("uof_found", "Founder salaries, full-time, with super", 224000, "Two founders at $100,000 each plus 12% superannuation."),
    ("uof_sec", "Security audit, cloud and models", 46000, "Security audit $30,000; cloud, models and tools $16,000."),
    ("uof_sales", "Sales, marketing and customer success", 20000, "Events, travel and the first lender and builder conversations."),
    ("uof_legal", "Legal, accounting and IP", 20000, "The SAFE, customer contracts, accounts and trademarks."),
    ("uof_cont", "Contingency and insurance", 20000, "Contingency $10,000; professional indemnity and cyber insurance $10,000."),
    ("uof_res", "Runway reserve to the seed", 100000, "Held in cash to the seed round."),
]:
    inp(key, label, val, val, val, "A$", "Company decision", src, F_MONEY)

# ---------------------------------------------------------------- monthly sheets
C0 = 3
CLAST = C0 + MONTHS - 1
YCOL = {y: CLAST + 1 + y for y in range(1, YEARS + 1)}


def mcol(m):
    return CL(C0 + m - 1)


def I(key, col):
    return f"Inputs!${col}${REF[key]}"


ROWTEXT = {}  # the label of each monthly row, for the How it works sheet


def build_month_sheet(ws, col, title):
    setw(ws, {"A": 66, "B": 13})
    for m in range(1, MONTHS + 1):
        ws.column_dimensions[mcol(m)].width = 10.5
    ws.column_dimensions[CL(CLAST + 1)].width = 3
    for y in range(1, YEARS + 1):
        ws.column_dimensions[CL(YCOL[y])].width = 13
    ws["A1"] = title
    ws["A1"].font = font(bold=True, size=14)
    ws["A2"] = "The calculation month by month for 60 months, with yearly figures at the right. Every cell is a formula using the Inputs sheet; the How it works sheet explains each row in words. Money is in A$."
    ws["A2"].font = font(GREY, italic=True)
    ws.freeze_panes = "C5"
    R = {}

    def label(r, text, bold=False, unit=""):
        ws.cell(row=r, column=1, value=text).font = font(bold=bold)
        if unit:
            ws.cell(row=r, column=2, value=unit).font = font(GREY)

    label(3, "Month", True)
    label(4, "Year", True)
    for m in range(1, MONTHS + 1):
        c = ws.cell(row=3, column=C0 + m - 1, value=(1 if m == 1 else f"={mcol(m-1)}3+1"))
        c.font = font(bold=True)
        c.border = BOTTOMLINE
        c.alignment = Alignment(horizontal="right")
        y = ws.cell(row=4, column=C0 + m - 1, value=f"=ROUNDUP({mcol(m)}3/12,0)")
        y.font = font(GREY)
        y.alignment = Alignment(horizontal="right")
    for yy in range(1, YEARS + 1):
        c = ws.cell(row=3, column=YCOL[yy], value=f"Year {yy}")
        c.font = font(bold=True)
        c.border = BOTTOMLINE
        c.alignment = Alignment(horizontal="right")
        ws.cell(row=4, column=YCOL[yy], value="year total, or count at year end").font = font(GREY, italic=True)

    r = 6
    rows = []

    def row_def(key, text, unit, fn, fmt, kind="flow", bold=False, topline=False):
        nonlocal r
        R[key] = r
        ROWTEXT[key] = text
        rows.append((key, r, text, unit, fn, fmt, kind, bold, topline))
        r += 1

    def blank(title=None):
        nonlocal r
        if title:
            rows.append(("_sec", r, title, "", None, None, "section", True, False))
        r += 1

    lf, ll = REF["lenders"]
    lst = f"Inputs!${col}${lf}:${col}${ll}"
    bf, bl = REF["builders"]
    bst = f"Inputs!${col}${bf}:${col}${bl}"
    hf, hl = REF["hires"]
    hst = f"Inputs!${col}${hf}:${col}${hl}"
    sf, sl = REF["sal"]
    sal = f"Inputs!${col}${sf}:${col}${sl}"

    def yv(key, m):
        return "CHOOSE(" + f"{m}$4," + ",".join(I(f"{key}{yi}", col) for yi in range(1, YEARS + 1)) + ")"

    blank("IRIS for Lenders")
    row_def("lenders", "Lenders requiring IRIS on their loans", "lenders", lambda m, p: f"=COUNTIF({lst},\"<=\"&{m}$3)", F_CNT, "stock")
    row_def("lend_act", "Lenders still adding new loans", "lenders",
            lambda m, p: f"=COUNTIFS({lst},\"<=\"&{m}$3,{lst},\">\"&({m}$3-{I('lend_life',col)}))", F_CNT, "stock")
    row_def("newf", "New loans put on IRIS this month", "loans", lambda m, p: f"={m}{R['lend_act']}*{I('per_lender',col)}", F_CNT1)
    row_def("rollf", "Existing loans brought onto IRIS this month", "loans",
            lambda m, p: f"=SUMPRODUCT(ISNUMBER({lst})*({lst}<{m}$3)*({lst}+{I('book_m',col)}>={m}$3))*{I('book_fac',col)}/{I('book_m',col)}", F_CNT1)
    row_def("endf", "Loans finishing this month (build complete)", "loans",
            lambda m, p: f"=IF({m}$3>{I('fac_term',col)},INDEX(${mcol(1)}${R['newf']}:${mcol(MONTHS)}${R['newf']},1,{m}$3-{I('fac_term',col)})+INDEX(${mcol(1)}${R['rollf']}:${mcol(MONTHS)}${R['rollf']},1,{m}$3-{I('fac_term',col)}),0)", F_CNT1)
    row_def("livef", "Loans using IRIS, end of month", "loans",
            lambda m, p: f"={(p + str(R['livef']) + '+') if p else ''}{m}{R['newf']}+{m}{R['rollf']}-{m}{R['endf']}", F_CNT1, "stock")
    row_def("fee_f", "Fee per loan", "A$ a month",
            lambda m, p: f"=MAX({I('fac_avg',col)}*1000000*{I('bps',col)}/10000/12,{I('fee_floor',col)})", F_MONEY, "stock")
    row_def("rev_f", "IRIS for Lenders revenue (paid by developers)", "A$", lambda m, p: f"={m}{R['livef']}*{m}{R['fee_f']}", F_MONEY)
    blank()
    blank("IRIS for Builders")
    row_def("rd", "Trial jobs with the research partner (unpaid)", "jobs",
            lambda m, p: f"=IF(AND({m}$3>={I('rd_start',col)},{m}$3<{I('paid_start',col)}),{I('rd_n',col)},0)", F_CNT1, "stock")
    row_def("builders", "Paying builders", "builders", lambda m, p: f"=COUNTIF({bst},\"<=\"&{m}$3)", F_CNT, "stock")
    row_def("paid", "Paid builder jobs, end of month", "jobs",
            lambda m, p: (f"=SUMPRODUCT(ISNUMBER({bst})*({bst}<={m}$3)*((({I('jobs_start',col)}+{I('jobs_ramp',col)}*({m}$3-{bst}))>{I('jobs_cap',col)})*{I('jobs_cap',col)}"
                          f"+(({I('jobs_start',col)}+{I('jobs_ramp',col)}*({m}$3-{bst}))<={I('jobs_cap',col)})*({I('jobs_start',col)}+{I('jobs_ramp',col)}*({m}$3-{bst}))))"), F_CNT1, "stock")
    row_def("rev_b", "IRIS for Builders revenue", "A$", lambda m, p: f"={m}{R['paid']}*{I('price_b',col)}", F_MONEY)
    blank()
    blank("Distressed-project assessments")
    row_def("ass_on", "Assessments on loans using IRIS", "assessments",
            lambda m, p: f"=IF({m}$3>={I('assess_start',col)},{m}{R['livef']}*{I('distress',col)}/12*{I('assess_on',col)},0)", F_CNT1)
    row_def("ass_off", "Assessments on other troubled projects", "assessments",
            lambda m, p: f"=IF({m}$3>={I('assess_start',col)},{I('assess_off',col)}/12*MIN(1,({m}$3-{I('assess_start',col)}+1)/({MONTHS}-{I('assess_start',col)}+1)),0)", F_CNT1)
    row_def("rev_a", "Assessment revenue", "A$", lambda m, p: f"=({m}{R['ass_on']}+{m}{R['ass_off']})*{I('assess_fee',col)}", F_MONEY)
    blank()
    row_def("rev", "Total revenue", "A$", lambda m, p: f"={m}{R['rev_f']}+{m}{R['rev_b']}+{m}{R['rev_a']}", F_MONEY, bold=True, topline=True)
    row_def("arr", "Annual revenue rate (this month's revenue × 12)", "A$", lambda m, p: f"={m}{R['rev']}*12", F_MONEY, "stock")
    blank()
    blank("Team and costs")
    # Analysts are hired at the ratio, up to the places the team cap leaves once every other role is at its most:
    # cap - directors - the fixed roles hired in this case - most lender success managers - most engineers.
    # The limit is the same every month, so analysts are never let go to make room for a later hire.
    row_def("n_an", "Deployment analysts (number)", "people", lambda m, p: (
        f"=IF({m}$3<16,0,MAX(0,MIN(ROUNDUP(({m}{R['livef']}+{m}{R['paid']})/({I('an_ratio',col)}+({I('an_ratio_end',col)}-{I('an_ratio',col)})*MAX(0,MIN(1,({m}$3-24)/36))),0),"
        f"{I('team_cap',col)}-{I('n_found',col)}-COUNT({hst})-{I('ls_max',col)}-{I('eng_max',col)})))"), F_CNT, "stock")
    row_def("n_ls", "Lender success managers (number)", "people", lambda m, p: f"=IF({m}$3<16,0,MIN({I('ls_max',col)},ROUNDUP({m}{R['lenders']}/{I('ls_ratio',col)},0)))", F_CNT, "stock")
    row_def("n_eng", "Engineers (number)", "people", lambda m, p: f"=IF({m}$3<16,0,MIN({I('eng_max',col)},{I('eng_base',col)}+ROUNDUP({m}{R['lenders']}/{I('eng_ratio',col)},0)))", F_CNT, "stock")
    row_def("c_found", "Directors' pay", "A$", lambda m, p: f"={I('n_found',col)}*IF({m}$4<=2,{I('sal_found',col)},{I('sal_found2',col)})/12*(1+{I('oncost',col)})*(1+{I('sal_raise',col)})^MAX(0,{m}$4-3)", F_MONEY)
    row_def("c_hire", "Other staff pay (the hire table)", "A$", lambda m, p: f"=SUMPRODUCT(ISNUMBER({hst})*({hst}<={m}$3)*{sal})/12*(1+{I('oncost',col)})*(1+{I('sal_raise',col)})^MAX(0,{m}$4-2)", F_MONEY)
    row_def("c_an", "Deployment analysts' pay", "A$", lambda m, p: f"={m}{R['n_an']}*{I('an_sal',col)}/12*(1+{I('oncost',col)})*(1+{I('sal_raise',col)})^MAX(0,{m}$4-2)", F_MONEY)
    row_def("c_ls", "Lender success managers' pay", "A$", lambda m, p: f"={m}{R['n_ls']}*{I('ls_sal',col)}/12*(1+{I('oncost',col)})*(1+{I('sal_raise',col)})^MAX(0,{m}$4-2)", F_MONEY)
    row_def("c_eng", "Engineers' pay", "A$", lambda m, p: f"={m}{R['n_eng']}*{I('eng_sal',col)}/12*(1+{I('oncost',col)})*(1+{I('sal_raise',col)})^MAX(0,{m}$4-2)", F_MONEY)
    row_def("c_comm", "Sales commissions", "A$", lambda m, p: f"=({m}{R['newf']}+{m}{R['rollf']})*{m}{R['fee_f']}*12*{I('comm',col)}", F_MONEY)
    row_def("c_onb", "Cost to connect new loans", "A$", lambda m, p: f"=({m}{R['newf']}+{m}{R['rollf']})*{I('onb_cost',col)}", F_MONEY)
    row_def("c_build", "Platform build and contract engineering", "A$", lambda m, p: f"={yv('build_y', m)}/12", F_MONEY)
    row_def("c_cloud", "Cloud, AI models and tools", "A$", lambda m, p: f"={yv('cloud_fix', m)}/12+({m}{R['rd']}+{m}{R['paid']}+{m}{R['livef']})*{I('cloud_var',col)}", F_MONEY)
    row_def("c_sec", "Security audit and certification", "A$", lambda m, p: f"={yv('sec_y', m)}/12", F_MONEY)
    row_def("c_ins", "Insurance", "A$", lambda m, p: f"={yv('ins_y', m)}/12", F_MONEY)
    row_def("c_sm", "Sales and marketing", "A$", lambda m, p: f"={yv('sm_y', m)}/12", F_MONEY)
    row_def("c_lg", "Legal, accounting and intellectual property", "A$", lambda m, p: f"={yv('lg_y', m)}/12", F_MONEY)
    row_def("c_off", "Office and overheads", "A$", lambda m, p: f"={yv('off_y', m)}/12", F_MONEY)
    row_def("c_cont", "Contingency", "A$", lambda m, p: f"=IF({m}$4=1,{I('cont_y1',col)}/12,{I('cont_pct',col)}*SUM({m}{R['c_found']}:{m}{R['c_off']}))", F_MONEY)
    row_def("cost", "Total costs", "A$", lambda m, p: f"=SUM({m}{R['c_found']}:{m}{R['c_cont']})", F_MONEY, bold=True, topline=True)
    row_def("head", "Team, end of month", "people", lambda m, p: f"={I('n_found',col)}+COUNTIF({hst},\"<=\"&{m}$3)+{m}{R['n_an']}+{m}{R['n_ls']}+{m}{R['n_eng']}", F_CNT, "stock")
    blank()
    row_def("op", "Operating profit (EBITDA)", "A$", lambda m, p: f"={m}{R['rev']}-{m}{R['cost']}", F_MONEY, bold=True)
    blank()
    blank("Money raised and cash")
    row_def("in_safe", "Pre-seed round received", "A$", lambda m, p: f"=IF({m}$3=1,{I('safe',col)},0)", F_MONEY)
    row_def("in_seed", "Seed round received", "A$", lambda m, p: f"=IF({m}$3={I('seed_m',col)},{I('seed',col)},0)", F_MONEY)
    row_def("in_a", "Series A received", "A$", lambda m, p: f"=IF(AND(ISNUMBER({I('ser_a_m',col)}),{m}$3={I('ser_a_m',col)}),{I('ser_a',col)},0)", F_MONEY)
    row_def("cash0", "Cash with the pre-seed alone, end of month", "A$", lambda m, p: f"={(p + str(R['cash0']) + '+') if p else ''}{m}{R['op']}+{m}{R['in_safe']}", F_MONEY, "stock")
    row_def("cash1", "Cash with the seed, end of month", "A$", lambda m, p: f"={(p + str(R['cash1']) + '+') if p else ''}{m}{R['op']}+{m}{R['in_safe']}+{m}{R['in_seed']}", F_MONEY, "stock", bold=True)
    row_def("cash2", "Cash with the seed and Series A, end of month", "A$", lambda m, p: f"={(p + str(R['cash2']) + '+') if p else ''}{m}{R['op']}+{m}{R['in_safe']}+{m}{R['in_seed']}+{m}{R['in_a']}", F_MONEY, "stock")
    row_def("neg1", "Working row: month number if cash with the seed is below zero", "month", lambda m, p: f"=IF({m}{R['cash1']}<0,{m}$3,99)", F_INT, "helper")
    row_def("cumcost", "Working row: total costs so far", "A$", lambda m, p: f"={(p + str(R['cumcost']) + '+') if p else ''}{m}{R['cost']}", F_MONEY, "helper")

    for key, rr, text, unit, fn, fmt, kind, bold, topline in rows:
        if kind == "section":
            c = ws.cell(row=rr, column=1, value=text)
            c.font = font(bold=True)
            for cc in range(1, YCOL[YEARS] + 1):
                ws.cell(row=rr, column=cc).fill = FILL_SEC
            continue
        label(rr, text, bold, unit)
        if kind == "helper":
            ws.cell(row=rr, column=1).font = font(GREY, italic=True)
        for m in range(1, MONTHS + 1):
            c = ws.cell(row=rr, column=C0 + m - 1, value=fn(mcol(m), mcol(m - 1) if m > 1 else None))
            c.number_format = fmt
            c.font = font(bold=bold, color=(GREY if kind == "helper" else BLACK))
            if topline:
                c.border = TOPLINE
        for yy in range(1, YEARS + 1):
            if kind == "helper":
                continue
            if kind == "stock":
                f = f"=INDEX(${mcol(1)}{rr}:${mcol(MONTHS)}{rr},1,{12*yy})"
            else:
                f = f"=SUMIF(${mcol(1)}$4:${mcol(MONTHS)}$4,{yy},${mcol(1)}{rr}:${mcol(MONTHS)}{rr})"
            c = ws.cell(row=rr, column=YCOL[yy], value=f)
            c.number_format = fmt
            c.font = font(bold=bold)
            c.fill = FILL_OUT
            if topline:
                c.border = TOPLINE
    return R


SHEETS = {}
for case, col, name in CASES:
    ws_ = wb.create_sheet(name)
    SHEETS[case] = (name, build_month_sheet(ws_, col, f"{name} case: month by month"))

# ---------------------------------------------------------------- Market
wm = wb.create_sheet("Market", 1)
setw(wm, {"A": 78, "B": 16, "C": 14, "D": 110})
wm["A1"] = "Market size: total, serviceable and obtainable"
wm["A1"].font = font(bold=True, size=14)
wm["A2"] = "How big the market is, built up from IBISWorld's figures for building work in Australia, on the base-case inputs. Every figure is a formula using the Inputs sheet."
wm["A2"].font = font(GREY, italic=True)
for i, h in enumerate(["Line", "Value", "Unit", "How it is worked out"], 1):
    c = wm.cell(row=4, column=i, value=h)
    c.font = font(bold=True)
    c.border = BOTTOMLINE
    if i == 2:
        c.alignment = Alignment(horizontal="right")
    elif i == 3:
        c.alignment = Alignment(indent=1)
mr = 5
M = {}


def msec(title):
    global mr
    mr += 1
    c = wm.cell(row=mr, column=1, value=title)
    c.font = font(bold=True)
    for col in range(1, 5):
        wm.cell(row=mr, column=col).fill = FILL_SEC
    mr += 1


def mline(key, text, formula, unit, how, fmt, link=False, bold=False, out=False):
    global mr
    wm.cell(row=mr, column=1, value=text).font = font(bold=bold)
    c = wm.cell(row=mr, column=2, value=formula)
    c.number_format = fmt
    c.font = font(GREEN if link else BLACK, bold=bold)
    if out:
        c.fill = FILL_OUT
    mu = wm.cell(row=mr, column=3, value=unit)
    mu.font = font(GREY)
    mu.alignment = Alignment(indent=1)
    h = wm.cell(row=mr, column=4, value=how)
    h.font = font(GREY)
    h.alignment = Alignment(wrap_text=True, vertical="top")
    M[key] = mr
    mr += 1


def IB(key):
    return f"Inputs!$B${REF[key]}"


def mref(key):
    return f"$B${M[key]}"


msec("A. Building work a year on jobs of $10M or more")
mline("mu_in", "Apartment building work a year (medium- and high-rise)", f"={IB('mu_med')}+{IB('mu_high')}", "A$bn", "IBISWorld report E3019 (apartments), 2025-26: medium-rise plus high-rise.", F_BN, link=True)
mline("ci_in", "Commercial and industrial work a year on jobs of $10M or more", f"={IB('ci_tot')}*{IB('ci_big')}", "A$bn", "IBISWorld report E3021 (commercial and industrial) × the share on jobs of $10M or more (65%).", F_BN, link=True)
msec("B. Work under construction at any one time, and the number of live jobs")
mline("mu_live", "Apartment work under construction at any one time", f"={mref('mu_in')}*{IB('build_mu')}/12", "A$bn", "Work a year × years to build (29 months ÷ 12).", F_BN)
mline("ci_live", "Commercial and industrial work under construction at any one time", f"={mref('ci_in')}*{IB('build_ci')}/12", "A$bn", "Work a year × years to build (24 months ÷ 12).", F_BN)
mline("live_val", "All work under construction, Australia", f"={mref('mu_live')}+{mref('ci_live')}", "A$bn", "The two lines above added.", F_BN, bold=True)
mline("dev_live", "Work under construction with a construction loan", f"={mref('mu_live')}*{IB('mu_dev')}+{mref('ci_live')}*{IB('ci_dev')}", "A$bn", "The part paid for by developers, who borrow to build. This is where a lender can make IRIS a condition of its loan.", F_BN)
mline("live_n", "Live jobs of $10M or more, Australia", f"={mref('live_val')}*1000/{IB('mkt_job')}", "jobs", "All work under construction ÷ the $40M average build contract.", F_CNT, bold=True)
mline("live_dev", "of which carry a construction loan (would pay the loan fee)", f"={mref('dev_live')}*1000/{IB('mkt_job')}", "jobs", "Work with a construction loan ÷ $40M.", F_CNT)
mline("live_oth", "of which have no construction loan (would pay the builder subscription)", f"={mref('live_n')}-{mref('live_dev')}", "jobs", "All live jobs less those with a construction loan.", F_CNT)
msec("C. What each job would pay in a year")
mline("fee_fac", "Loan fee a year on an average market loan", f"=MAX({IB('mkt_fac')}*1000000*{IB('bps')}/10000,{IB('fee_floor')}*12)", "A$ a year", "The market's average loan ($40M job × 1.2 = $48M) × 0.15%, and not less than $3,500 a month.", F_MONEY)
mline("fee_b", "Builder subscription a year, per job", f"={IB('price_b')}*12", "A$ a year", "$3,500 a month × 12.", F_MONEY)
mline("fee_a", "Assessment fees a year, Australia", f"={mref('live_dev')}*{IB('distress')}*{IB('assess_fee')}/1000000", "A$M a year", "Jobs with a construction loan × the 4% that stall in a year × $35,000 per assessment.", F_MONEY_M)
msec("D. The market, A$ millions a year")
mline("tam_f", "Loan fees on every job with a construction loan", f"={mref('live_dev')}*{mref('fee_fac')}/1000000", "A$M a year", "Jobs with a construction loan × the loan fee a year.", F_MONEY_M)
mline("tam_b", "Builder subscriptions on every other job", f"={mref('live_oth')}*{mref('fee_b')}/1000000", "A$M a year", "Jobs without a construction loan × the builder subscription a year.", F_MONEY_M)
mline("tam", "Total market (TAM): every live job, Australia", f"={mref('tam_f')}+{mref('tam_b')}+{mref('fee_a')}", "A$M a year", "Every live job of $10M or more, counted once: the loan fee if it has a construction loan, the builder subscription if it does not, plus assessment fees.", F_MONEY_M, bold=True, out=True)
mline("sam", "Serviceable market (SAM): jobs with a construction loan, Australia", f"={mref('tam_f')}+{mref('fee_a')}", "A$M a year", "The jobs with a construction loan, where a lender can make IRIS a condition: loan fees plus assessment fees. Leaves out jobs with no construction loan.", F_MONEY_M, bold=True, out=True)
mline("q_dev", "Queensland work under construction with a construction loan", f"={mref('mu_live')}*{IB('q_mu')}*{IB('mu_dev')}+{mref('ci_live')}*{IB('q_ci')}*{IB('ci_dev')}", "A$bn", "Queensland's share of each type of work, with a construction loan.", F_BN)
mline("q_oth", "Queensland work under construction without a construction loan", f"={mref('mu_live')}*{IB('q_mu')}*(1-{IB('mu_dev')})+{mref('ci_live')}*{IB('q_ci')}*(1-{IB('ci_dev')})", "A$bn", "The rest of Queensland's work.", F_BN)
mline("q_live", "Live jobs of $10M or more, Queensland", f"=({mref('q_dev')}+{mref('q_oth')})*1000/{IB('mkt_job')}", "jobs", "Queensland work under construction ÷ $40M.", F_CNT)
mline("q_mkt", "First market: Queensland, counted the same way as the total market", f"=({mref('q_dev')}*1000/{IB('mkt_job')}*{mref('fee_fac')}+{mref('q_oth')}*1000/{IB('mkt_job')}*{mref('fee_b')})/1000000+{mref('q_dev')}*1000/{IB('mkt_job')}*{IB('distress')}*{IB('assess_fee')}/1000000", "A$M a year", "Queensland is where the first builders are. South East Queensland is about 79% of the state's building pipeline (Construction Skills Queensland).", F_MONEY_M)
for case, col, name in CASES:
    nm, R = SHEETS[case]
    mline(f"som_{case}", f"Obtainable market (SOM): annual revenue rate at month 60, {name}", f"={nm}!${mcol(MONTHS)}${R['arr']}/1000000", "A$M a year", "Month 60 revenue × 12, from the monthly sheet. Counted the same way as the total market: what is live at one moment × its price for a year." if case == "base" else "", F_MONEY_M, link=True, bold=(case == "base"), out=(case == "base"))
    mline(f"som36_{case}", f"Annual revenue rate at month 36, {name}", f"={nm}!${mcol(36)}${R['arr']}/1000000", "A$M a year", "", F_MONEY_M, link=True)
nm, R = SHEETS["base"]
mline("som_sam", "Obtainable market (base, month 60) as a share of the serviceable market", f"={mref('som_base')}/{mref('sam')}", "%", "", F_PCT)
mline("som_sh", "Obtainable market (base, month 60) as a share of the total market", f"={mref('som_base')}/{mref('tam')}", "%", "", F_PCT)
msec("E. Checks on the obtainable market (base case, month 60)")
mline("som_jobs", "Jobs using IRIS: loans plus paid builder jobs", f"=Base!${mcol(MONTHS)}${R['livef']}+Base!${mcol(MONTHS)}${R['paid']}", "jobs", "Loans using IRIS plus paid builder jobs at month 60. Each job pays once: the loan fee, or the builder subscription.", F_CNT, link=True)
mline("som_jobs_sh", "as a share of all live jobs of $10M or more", f"={mref('som_jobs')}/{mref('live_n')}", "%", "", F_PCT)
mline("fac_val", "Value of all construction loans, Australia", f"={mref('dev_live')}*{IB('fac_ratio')}", "A$bn", "Work under construction with a construction loan × 1.2 (loan size compared with the build contract).", F_BN)
mline("som_fac", "Value of loans using IRIS", f"=Base!${mcol(MONTHS)}${R['livef']}*{IB('fac_avg')}/1000", "A$bn", "Loans using IRIS at month 60 × their average size ($80M).", F_BN, link=True)
mline("som_fac_sh", "as a share of all construction loans", f"={mref('som_fac')}/{mref('fac_val')}", "%", "A test of the plan: the share of all construction lending that would need to use IRIS.", F_PCT)

# ---------------------------------------------------------------- Summary
ws = wb.create_sheet("Summary", 1)
setw(ws, {"A": 74})
for i in range(2, 2 + 3 * (YEARS + 1)):
    ws.column_dimensions[CL(i)].width = 12
ws["A1"] = "IRIS: five-year summary"
ws["A1"].font = font(bold=True, size=14)
ws["A2"] = "Five years for each case. A$ unless stated. Year 1 starts in the month the pre-seed round closes. Every figure links to the monthly sheets (Base, Upside, Conservative)."
ws["A2"].font = font(GREY, italic=True)
colstart = {}
cc = 2
for case, col, name in CASES:
    colstart[case] = cc
    c = ws.cell(row=4, column=cc, value=name)
    c.font = font(bold=True)
    for yy in range(1, YEARS + 1):
        h = ws.cell(row=5, column=cc + yy - 1, value=f"Year {yy}")
        h.font = font(bold=True)
        h.border = BOTTOMLINE
        h.alignment = Alignment(horizontal="right")
    cc += YEARS + 1
sr = 6
S = {}


def ssec(title):
    global sr
    sr += 1
    c = ws.cell(row=sr, column=1, value=title)
    c.font = font(bold=True)
    for col in range(1, cc):
        ws.cell(row=sr, column=col).fill = FILL_SEC
    sr += 1


def sline(key, text, src_key, fmt, bold=False, topline=False, combine=None):
    global sr
    ws.cell(row=sr, column=1, value=text).font = font(bold=bold)
    for case, col, name in CASES:
        nm, R = SHEETS[case]
        for yy in range(1, YEARS + 1):
            ycol = CL(YCOL[yy])
            f = ("=" + "+".join(f"{nm}!${ycol}${R[k]}" for k in combine)) if combine else f"={nm}!${ycol}${R[src_key]}"
            c = ws.cell(row=sr, column=colstart[case] + yy - 1, value=f)
            c.number_format = fmt
            c.font = font(GREEN, bold=bold)
            if topline:
                c.border = TOPLINE
    S[key] = sr
    sr += 1


ssec("Revenue")
sline("rev_f", "IRIS for Lenders (paid by developers)", "rev_f", F_MONEY)
sline("rev_b", "IRIS for Builders", "rev_b", F_MONEY)
sline("rev_a", "Distressed-project assessments", "rev_a", F_MONEY)
sline("rev", "Total revenue", "rev", F_MONEY, bold=True, topline=True)
ssec("Costs")
sline("c_people", "Salaries, with super", None, F_MONEY, combine=["c_found", "c_hire", "c_an", "c_ls", "c_eng"])
sline("c_plat", "Platform build, cloud and security", None, F_MONEY, combine=["c_build", "c_cloud", "c_sec"])
sline("c_go", "Sales, commissions, connecting loans, legal, insurance, office", None, F_MONEY, combine=["c_sm", "c_comm", "c_onb", "c_lg", "c_ins", "c_off"])
sline("c_cont", "Contingency", "c_cont", F_MONEY)
sline("cost", "Total costs", "cost", F_MONEY, bold=True, topline=True)
ssec("Profit and cash")
sline("op", "Operating profit (EBITDA)", "op", F_MONEY, bold=True)
sline("cash1", "Cash at year end, with the seed", "cash1", F_MONEY)
sline("cash2", "Cash at year end, with the seed and Series A", "cash2", F_MONEY)
ssec("Counts at year end")
sline("lenders", "Lenders requiring IRIS", "lenders", F_CNT)
sline("livef", "Loans using IRIS", "livef", F_CNT)
sline("builders", "Paying builders", "builders", F_CNT)
sline("paid", "Paid builder jobs", "paid", F_CNT)
sline("ass", "Assessments in the year", None, F_CNT1, combine=["ass_on", "ass_off"])
sline("head", "Team", "head", F_CNT)
sline("arr", "Annual revenue rate at year end (that month × 12)", "arr", F_MONEY, bold=True)

sr += 1
ssec("One loan, one lender, and checks (base case)")
ue_row = sr - 1
nm, R = SHEETS["base"]
nmc, Rc = SHEETS["cons"]
Y5 = CL(YCOL[5])
FEE = f"MAX(Inputs!$B${REF['fac_avg']}*1000000*Inputs!$B${REF['bps']}/10000,Inputs!$B${REF['fee_floor']}*12)"
UE = [
    ("fpl", "Fees a year from one lender's loans at month 60", f"=IF({nm}!${mcol(60)}${R['lenders']}=0,0,{nm}!${mcol(60)}${R['rev_f']}*12/{nm}!${mcol(60)}${R['lenders']})", F_MONEY),
    ("fpl_n", "Loans per lender at month 60", f"=IF({nm}!${mcol(60)}${R['lenders']}=0,0,{nm}!${mcol(60)}${R['livef']}/{nm}!${mcol(60)}${R['lenders']})", F_CNT1),
    ("fee_af", "Fee a year on one loan", f"={nm}!${mcol(60)}${R['fee_f']}*12", F_MONEY),
    ("fee_ab", "Revenue a year from one paid builder job", f"=Inputs!$B${REF['price_b']}*12", F_MONEY),
    ("per_bp", "Year 5 lender revenue for each basis point (0.01%) of fee", f"={nm}!${Y5}${R['rev_f']}/Inputs!$B${REF['bps']}", F_MONEY),
    ("rpe", "Revenue per team member, Year 5", f"=IF({nm}!${Y5}${R['head']}=0,0,{nm}!${Y5}${R['rev']}/{nm}!${Y5}${R['head']})", F_MONEY),
    ("maxteam", "Largest team in any month (capped at 20)", f"=MAX({nm}!${mcol(1)}${R['head']}:${mcol(MONTHS)}${R['head']})", F_CNT),
    ("jpa", "Jobs and loans per deployment analyst at month 60", f"=IF({nm}!${mcol(60)}${R['n_an']}=0,0,({nm}!${mcol(60)}${R['livef']}+{nm}!${mcol(60)}${R['paid']})/{nm}!${mcol(60)}${R['n_an']})", F_CNT1),
    ("low_b", "Lowest cash balance with the seed (base)", f"=MIN({nm}!${mcol(1)}${R['cash1']}:${mcol(MONTHS)}${R['cash1']})", F_MONEY),
    ("neg_b", "First month cash with the seed falls below zero (base)", f"=MIN({nm}!${mcol(1)}${R['neg1']}:${mcol(MONTHS)}${R['neg1']})", F_NONE),
    ("low_c", "Lowest cash balance with the seed (conservative)", f"=MIN({nmc}!${mcol(1)}${Rc['cash1']}:${mcol(MONTHS)}${Rc['cash1']})", F_MONEY),
    ("neg_c", "First month cash with the seed falls below zero (conservative)", f"=MIN({nmc}!${mcol(1)}${Rc['neg1']}:${mcol(MONTHS)}${Rc['neg1']})", F_NONE),
    ("runway0", "Months the $750K round covers costs if there were no revenue", f"=MATCH(Inputs!$B${REF['safe']},{nm}!${mcol(1)}${R['cumcost']}:${mcol(MONTHS)}${R['cumcost']},1)", F_INT),
    ("rev5", "Year 5 revenue: months 49 to 60 added up", f"={nm}!${Y5}${R['rev']}", F_MONEY),
    ("arr49", "Annual revenue rate at month 49 (that month's revenue × 12)", f"={nm}!${mcol(49)}${R['arr']}", F_MONEY),
    ("arr60", "Annual revenue rate at month 60: the obtainable market (SOM)", f"={nm}!${mcol(60)}${R['arr']}", F_MONEY),
    ("u_fee", "One loan for one year: the fee (base)", f"={FEE}", F_MONEY),
    ("u_an", "less the deployment analyst's time on that loan (month 60 workload)", "=-Inputs!$B$" + str(REF['an_sal']) + "*(1+Inputs!$B$" + str(REF['oncost']) + ")*(1+Inputs!$B$" + str(REF['sal_raise']) + ")^3/IF(B{jpa}=0,1,B{jpa})", F_MONEY),
    ("u_cl", "less cloud and AI model use for that loan", f"=-Inputs!$B${REF['cloud_var']}*12", F_MONEY),
    ("u_acq", "less sales commission and connection cost, over the loan's life", f"=-(Inputs!$B${REF['comm']}*{FEE}+Inputs!$B${REF['onb_cost']})/(Inputs!$B${REF['fac_term']}/12)", F_MONEY),
    ("u_con", "Profit from one loan a year after its own costs (contribution)", "=SUM(B{u_fee}:B{u_acq})", F_MONEY),
    ("u_pct", "That profit as a share of the fee (contribution margin)", "=IF(B{u_fee}=0,0,B{u_con}/B{u_fee})", F_PCT),
    ("c_job", "Year 5 costs that grow with jobs (analysts, cloud, sales costs)", f"={nm}!${Y5}${R['c_an']}+{nm}!${Y5}${R['c_comm']}+{nm}!${Y5}${R['c_onb']}+{nm}!${Y5}${R['c_cloud']}-Inputs!$B${REF['cloud_fix5']}", F_MONEY),
    ("c_len", "Year 5 costs that grow with lenders (lender success, engineers)", f"={nm}!${Y5}${R['c_ls']}+{nm}!${Y5}${R['c_eng']}", F_MONEY),
    ("c_fix", "Year 5 fixed costs (directors, other staff, overheads, contingency)", f"={nm}!${Y5}${R['cost']}-B{{c_job}}-B{{c_len}}", F_MONEY),
    ("m5", "Year 5 operating profit as a share of revenue (EBITDA margin)", f"=IF({nm}!${Y5}${R['rev']}=0,0,{nm}!${Y5}${R['op']}/{nm}!${Y5}${R['rev']})", F_PCT),
]
UER = {k: sr + i for i, (k, *_ ) in enumerate(UE)}
for k, text, fn, fmt in UE:
    ws.cell(row=UER[k], column=1, value=text).font = font()
    c = ws.cell(row=UER[k], column=2, value=fn.format(**UER) if "{" in fn else fn)
    c.number_format = fmt
    c.font = font(GREEN)
sr += len(UE)
sr += 1
ssec("Market (from the Market sheet)")
mk_row = sr - 1
for text, key, fmt in (("Total market (TAM), Australia, A$M a year", "tam", F_MONEY_M), ("Serviceable market (SAM): jobs with a loan, A$M a year", "sam", F_MONEY_M),
                       ("Obtainable market (SOM): month 60 revenue × 12, base, A$M", "som_base", F_MONEY_M), ("Obtainable market as a share of the serviceable market", "som_sam", F_PCT),
                       ("Obtainable market as a share of the total market", "som_sh", F_PCT), ("First market: Queensland, A$M a year", "q_mkt", F_MONEY_M),
                       ("Annual revenue rate at month 36, base, A$M", "som36_base", F_MONEY_M), ("Live jobs of $10M or more, Australia", "live_n", F_CNT), ("Live jobs of $10M or more, Queensland", "q_live", F_CNT),
                       ("Value of loans using IRIS at month 60, base, A$bn", "som_fac", F_BN), ("as a share of all construction loans", "som_fac_sh", F_PCT)):
    ws.cell(row=sr, column=1, value=text).font = font()
    c = ws.cell(row=sr, column=2, value=f"=Market!$B${M[key]}")
    c.number_format = fmt
    c.font = font(GREEN)
    sr += 1

# The round, set to the right of the two base-case blocks above and on the same bands: the use of funds beside the
# model's Year 1 costs, then the bridge from the round to cash at the end of Year 1.
nm, R = SHEETS["base"]
Y1 = CL(YCOL[1])
LAB, V1, V2 = 8, 12, 13  # labels in column H, values in columns L and M
ws.cell(row=ue_row, column=LAB, value="The round: use of funds and Year 1 costs (base case)").font = font(bold=True)
rr = ue_row + 1
for col, h in ((V1, "Use of funds"), (V2, "Year 1 costs")):
    c = ws.cell(row=rr, column=col, value=h)
    c.font = font(bold=True)
    c.border = BOTTOMLINE
    c.alignment = Alignment(horizontal="right")
rr += 1
uof_first = rr
for text, ukey, keys in (
    ("Enterprise product build", "uof_build", ("c_build",)),
    ("Founder salaries, full-time, with super", "uof_found", ("c_found", "c_hire", "c_an", "c_ls", "c_eng")),
    ("Security audit, cloud and models", "uof_sec", ("c_sec", "c_cloud")),
    ("Sales, marketing and customer success", "uof_sales", ("c_sm", "c_comm", "c_onb")),
    ("Legal, accounting and IP", "uof_legal", ("c_lg",)),
    ("Contingency and insurance", "uof_cont", ("c_cont", "c_ins", "c_off")),
    ("Runway reserve to the seed", "uof_res", None),
):
    ws.cell(row=rr, column=LAB, value=text).font = font()
    c = ws.cell(row=rr, column=V1, value=f"=Inputs!$B${REF[ukey]}")
    c.number_format = F_MONEY
    c.font = font(GREEN)
    if keys:
        c = ws.cell(row=rr, column=V2, value="=" + "+".join(f"{nm}!${Y1}${R[k]}" for k in keys))
        c.number_format = F_MONEY
        c.font = font(GREEN)
    rr += 1
uof_total = rr
ws.cell(row=rr, column=LAB, value="Total").font = font(bold=True)
for col in (V1, V2):
    c = ws.cell(row=rr, column=col, value=f"=SUM({CL(col)}{uof_first}:{CL(col)}{rr - 1})")
    c.number_format = F_MONEY
    c.font = font(bold=True)
    c.border = TOPLINE
assert rr < mk_row, "the use-of-funds block must end above the Market band"

ws.cell(row=mk_row, column=LAB, value="From the round to cash at the end of Year 1 (base case)").font = font(bold=True)
rr = mk_row + 1
bridge_first = rr
for text, fn, link in (
    ("Pre-seed round (SAFE)", f"=Inputs!$B${REF['safe']}", True),
    ("Revenue in Year 1", f"={nm}!${Y1}${R['rev']}", True),
    ("Costs in Year 1", f"=-${CL(V2)}${uof_total}", False),
):
    ws.cell(row=rr, column=LAB, value=text).font = font()
    c = ws.cell(row=rr, column=V1, value=fn)
    c.number_format = F_MONEY
    c.font = font(GREEN if link else BLACK)
    rr += 1
ws.cell(row=rr, column=LAB, value="Cash at the end of Year 1, before the seed").font = font(bold=True)
c = ws.cell(row=rr, column=V1, value=f"=SUM({CL(V1)}{bridge_first}:{CL(V1)}{rr - 1})")
c.number_format = F_MONEY
c.font = font(bold=True)
c.border = TOPLINE
rr += 1
for note in ("Year 1 costs include the cloud use, connection costs and commissions that come with the first paid jobs.",
             "Year 1 revenue covers them and the reserve stays in cash."):
    ws.cell(row=rr, column=LAB, value=note).font = font(GREY, italic=True)
    rr += 1
assert rr <= sr, "the round block must end within the rows of the Market block"

# ---------------------------------------------------------------- Sensitivities
if os.path.exists(SENS_FILE) and not os.environ.get("IRIS_NO_SENS") and not OVERRIDE:
    SD = json.load(open(SENS_FILE))
    wsn = wb.create_sheet("Sensitivities")
    setw(wsn, {"A": 58, "B": 56, "C": 16, "D": 16, "E": 22, "F": 16, "G": 20})
    wsn.cell(row=1, column=1, value="What changes the result: one input at a time, then the downside cases (base case)").font = font(bold=True, size=14)
    wsn.cell(row=2, column=1, value="Each row is a separate run of this model with the input named changed and every other input as it is on the Inputs sheet. "
             "The downside cases change two or three inputs together. The figures were saved when the workbook was built. To test a figure of your own, change it on the Inputs sheet and every sheet recalculates.").alignment = Alignment(wrap_text=True, vertical="top")
    wsn.merge_cells("A2:H2"); wsn.row_dimensions[2].height = 45
    hdr = ["Input changed", "Changed to", "Year 5 revenue", "Change from base", "Year 5 profit (EBITDA)", "Change from base", "Lowest cash, with seed", "Cash below zero in"]
    wsn.column_dimensions["H"].width = 20
    wsn.column_dimensions["G"].width = 22
    b = SD["base"]
    rr = 4

    def block(title, vals):
        global rr
        wsn.cell(row=rr, column=1, value=title).font = font(bold=True)
        rr += 1
        for k, h in enumerate(hdr, 1):
            c = wsn.cell(row=rr, column=k, value=h); c.font = font(bold=True); c.border = BOTTOMLINE
            if k > 2: c.alignment = Alignment(horizontal="right")
        rr += 1
        last = None
        for grp, chg, v, is_base in vals:
            wsn.cell(row=rr, column=1, value=grp if grp != last else None).font = font(bold=is_base)
            last = grp
            wsn.cell(row=rr, column=2, value=chg).font = font()
            for col, key, rel in ((3, "rev5", False), (4, "rev5", True), (5, "ebitda5", False), (6, "ebitda5", True), (7, "low_cash", False)):
                val = (v[key] - b[key]) if rel else v[key]
                c = wsn.cell(row=rr, column=col, value=(None if rel and is_base else round(val)))
                c.number_format = F_MONEY; c.font = font()
            neg = v.get("neg_month", 99)
            c = wsn.cell(row=rr, column=8, value=("None" if neg is None or neg >= 99 else f"Month {int(neg)}"))
            c.font = font(); c.alignment = Alignment(horizontal="right")
            rr += 1
        rr += 1

    base_row = [("Base case, as on the Inputs sheet", "", b, True)]
    block("One input changed at a time", base_row + [(v["group"], v["change"], v, False) for v in SD["variants"] if v.get("kind", "one") == "one"])
    block("Downside cases: lenders late, lenders stopping early, and the seed", base_row + [(v["group"], v["change"], v, False) for v in SD["variants"] if v.get("kind") == "down"])
    for t in ("How to read it: the lender inputs (loan size, fee, new loans per lender, start dates, existing loans re-signed, how long loans stay on IRIS) "
              "move Year 5 revenue the most. The builder price moves early cash more than Year 5. Director pay in Years 1 and 2 and the timing of the seed "
              "move the lowest cash balance, not Year 5. The stall rate drives assessments only, about 1% of revenue.",
              "Downside cases: costs follow the plan as written, so hiring for lenders goes ahead in each case. In practice, hiring after the seed would wait "
              "for lenders. That is why the month cash would fall below zero is shown: it is the month by which that hiring decision has to be made.",):
        c = wsn.cell(row=rr, column=1, value=t); c.alignment = Alignment(wrap_text=True, vertical="top")
        wsn.merge_cells(start_row=rr, start_column=1, end_row=rr, end_column=8); wsn.row_dimensions[rr].height = 45
        rr += 1

# ---------------------------------------------------------------- How it works
# A walk through the model in plain words: nine steps with the base-case figures (live formulas), what each row of
# the monthly sheets does, and the words used. The explanations quote the base-case inputs as built (VAL).
wh = wb.create_sheet("How it works")
setw(wh, {"A": 96, "B": 14, "C": 14, "D": 14, "E": 14, "F": 14, "G": 22})
nm, R = SHEETS["base"]
V = VAL
FEE_Y = max(V["fac_avg"] * 1e6 * V["bps"] / 10000, V["fee_floor"] * 12)
hr = 1


def htext(text, bold=False, size=11, grey=False):
    global hr
    c = wh.cell(row=hr, column=1, value=text)
    c.font = font(bold=bold, size=size)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    hr += 1


def hstep(title, years=True):
    global hr
    hr += 1
    c = wh.cell(row=hr, column=1, value=title)
    c.font = font(bold=True)
    if years:
        for yy in range(1, YEARS + 1):
            h = wh.cell(row=hr, column=1 + yy, value=f"Year {yy}")
            h.font = font(bold=True)
            h.alignment = Alignment(horizontal="right")
    for col in range(1, 8):
        wh.cell(row=hr, column=col).border = BOTTOMLINE
    hr += 1


def hyears(text, fn, fmt, unit):
    """A line with one figure for each year: fn(year) gives the formula."""
    global hr
    c = wh.cell(row=hr, column=1, value=text)
    c.font = font()
    c.alignment = Alignment(wrap_text=True, vertical="top")
    for yy in range(1, YEARS + 1):
        v = wh.cell(row=hr, column=1 + yy, value=fn(yy))
        v.number_format = fmt
        v.font = font()
    u = wh.cell(row=hr, column=7, value=unit)
    u.font = font()
    u.alignment = Alignment(indent=1)
    hr += 1


def hone(text, formula, fmt, unit):
    """A line with a single figure."""
    global hr
    c = wh.cell(row=hr, column=1, value=text)
    c.font = font()
    c.alignment = Alignment(wrap_text=True, vertical="top")
    v = wh.cell(row=hr, column=2, value=formula)
    v.number_format = fmt
    v.font = font()
    u = wh.cell(row=hr, column=7, value=unit)
    u.font = font()
    u.alignment = Alignment(indent=1)
    hr += 1


def base_y(key):
    return lambda yy: f"={nm}!${CL(YCOL[yy])}${R[key]}"


def summ_y(key):
    return lambda yy: f"=Summary!${CL(colstart['base'] + yy - 1)}${S[key]}"


def inp_b(key):
    return f"=Inputs!$B${REF[key]}"


htext("How the model works, step by step", bold=True, size=14)
htext("The model runs month by month for five years (60 months). Month 1 is the month the $750K pre-seed round closes. "
      "This sheet follows the base case, the plan. The figures are live formulas, so they change if you change an input on the Inputs sheet.")

hstep("1. What IRIS charges", years=False)
hone("IRIS for Lenders: the developer pays a yearly fee on its construction loan, as a share of the loan",
     f"=Inputs!$B${REF['bps']}/10000", "0.00%", "of the loan, a year")
hone(f"So on the average loan using IRIS (${V['fac_avg']:,.0f}M in the base case), the developer pays",
     f"=MAX(Inputs!$B${REF['fac_avg']}*1000000*Inputs!$B${REF['bps']}/10000,Inputs!$B${REF['fee_floor']}*12)", F_MONEY, "a year")
hone("IRIS for Builders: the builder pays a subscription for each live job on IRIS", inp_b("price_b"), F_MONEY, "a month, per job")
hone("Distressed-project assessment: a fixed fee to assess a troubled project's records", inp_b("assess_fee"), F_MONEY, "each")

hstep("2. How many lenders and loans use IRIS")
hyears("Lenders requiring IRIS at the end of each year. Each lender starts in the month set in the lender table on the Inputs sheet.",
       base_y("lenders"), F_CNT, "lenders")
hone(f"Once started, each lender puts new loans on IRIS every month (about {round(V['per_lender'] * 12):.0f} a year)",
     inp_b("per_lender"), "0.0", "loans a month")
hone(f"When a lender starts, some of its existing loans also come onto IRIS as they are extended or refinanced, spread over {V['book_m']} months",
     inp_b("book_fac"), F_CNT, "loans per lender")
hone("Each loan stays on IRIS while the project is built, then drops off", inp_b("fac_term"), F_CNT, "months")
hyears("Loans using IRIS at the end of each year", base_y("livef"), F_CNT, "loans")

hstep("3. Lender revenue")
hyears(f"Each month: loans using IRIS × the fee for one month (${FEE_Y / 12:,.0f} a loan). Added up for the year.", base_y("rev_f"), F_MONEY, "A$ a year")

hstep("4. How many builders and jobs use IRIS")
hyears("Builders paying at the end of each year. Each builder starts in the month set in the builder table on the Inputs sheet.",
       base_y("builders"), F_CNT, "builders")
hone(f"Each builder starts with {V['jobs_start']} jobs and adds about one every {1 / V['jobs_ramp']:.0f} months, up to this many at once",
     inp_b("jobs_cap"), F_CNT, "jobs")
hyears("Paid builder jobs at the end of each year", base_y("paid"), F_CNT, "jobs")

hstep("5. Builder revenue")
hyears(f"Each month: paid builder jobs × ${V['price_b']:,.0f}. Added up for the year.", base_y("rev_b"), F_MONEY, "A$ a year")

hstep("6. Assessment revenue")
hyears(f"From month {V['assess_start']}: {V['distress']:.0%} of the loans using IRIS stall in a year, and {V['assess_on']:.0%} of their lenders buy an assessment. "
       f"Assessments on other troubled projects rise to {V['assess_off']} a year by month 60. Each one is charged at ${V['assess_fee']:,.0f}.",
       base_y("rev_a"), F_MONEY, "A$ a year")

hstep("7. Total revenue")
hyears("The three revenue lines added together.", base_y("rev"), F_MONEY, "A$ a year")
hyears("For comparison, the annual revenue rate at each year end: that month's revenue × 12", base_y("arr"), F_MONEY, "A$ a year")

hstep("8. Costs")
hyears(f"Salaries, with {V['oncost']:.0%} superannuation: the two directors, {len(HIRES)} other hires on their start dates, and three roles that grow "
       f"with the business (deployment analysts, lender success managers and engineers). The team is capped at {V['team_cap']} people; once it is full, "
       "the software does the routine monthly checking and the analysts handle the exceptions.", summ_y("c_people"), F_MONEY, "A$ a year")
hyears("Team at the end of each year", base_y("head"), F_CNT, "people")
hyears("Platform build, cloud and security", summ_y("c_plat"), F_MONEY, "A$ a year")
hyears("Sales, commissions, connecting new loans, legal, insurance and office", summ_y("c_go"), F_MONEY, "A$ a year")
hyears(f"Contingency: ${V['cont_y1']:,.0f} in Year 1, then {V['cont_pct']:.0%} of all other costs", summ_y("c_cont"), F_MONEY, "A$ a year")
hyears("Total costs", summ_y("cost"), F_MONEY, "A$ a year")

hstep("9. Profit and cash")
hyears("Operating profit (EBITDA): total revenue less total costs. A negative figure is a loss.", base_y("op"), F_MONEY, "A$ a year")
hyears(f"Money raised: the ${V['safe'] / 1000:,.0f}K pre-seed round in month 1 and the ${V['seed'] / 1e6:,.0f}M seed round in month {V['seed_m']}",
       lambda yy: f"={nm}!${CL(YCOL[yy])}${R['in_safe']}+{nm}!${CL(YCOL[yy])}${R['in_seed']}", F_MONEY, "A$")
hyears("Cash at the end of each year, with the seed: the cash at the start, plus operating profit, plus money raised",
       base_y("cash1"), F_MONEY, "A$")
hone("Lowest cash balance in any month, with the seed", f"=Summary!$B${UER['low_b']}", F_MONEY, "A$")
hone("Lowest cash balance in any month with the pre-seed alone, if there were no seed",
     f"=MIN({nm}!${mcol(1)}${R['cash0']}:${mcol(MONTHS)}${R['cash0']})", F_MONEY, "A$")
hone("Months the $750K would cover the plan's costs if there were no revenue at all", f"=Summary!$B${UER['runway0']}", F_INT, "months")

hr += 1
htext("What each row of the monthly sheets does", bold=True)
htext("The Base, Upside and Conservative sheets have the same rows. Each one works month by month from its own column of the Inputs sheet "
      "(B for Base, C for Upside, D for Conservative). The numbers below are the base-case inputs. At the right of each sheet, "
      "money rows show the total for the year, and counts and cash show the figure at the end of the year.")
EXPL = [
    ("lenders", "counts the lenders whose start month (Inputs, lender table) has been reached."),
    ("lend_act", f"of the lenders above, those that started less than {V['lend_life']} months ago. In the base case, all of them."),
    ("newf", f"lenders still adding new loans × new loans per lender a month ({V['per_lender']})."),
    ("rollf", f"for the {V['book_m']} months after each lender starts, its {V['book_fac']} existing loans come onto IRIS evenly: {V['book_fac']} ÷ {V['book_m']} a month for each such lender."),
    ("endf", f"the loans that came onto IRIS {V['fac_term']} months earlier (new and existing), whose builds are now complete."),
    ("livef", "last month's figure, plus new loans and existing loans brought on, less loans finishing."),
    ("fee_f", f"average loan size (${V['fac_avg']:,.0f}M) × the fee ({V['bps']:g} basis points, {V['bps'] / 100:.2f}%) ÷ 12, or ${V['fee_floor']:,.0f} if that is higher."),
    ("rev_f", "loans using IRIS × the fee per loan."),
    ("rd", f"{V['rd_n']} trial jobs from month {V['rd_start']} until builders start paying in month {V['paid_start']}. They earn nothing but use cloud services."),
    ("builders", "counts the builders whose start month (Inputs, builder table) has been reached."),
    ("paid", f"for each paying builder, {V['jobs_start']} jobs at signing plus {V['jobs_ramp']:g} a month since it started, up to {V['jobs_cap']}; added up across builders."),
    ("rev_b", f"paid builder jobs × ${V['price_b']:,.0f}."),
    ("ass_on", f"from month {V['assess_start']}: loans using IRIS × the {V['distress']:.0%} that stall in a year ÷ 12 × the {V['assess_on']:.0%} whose lender buys an assessment."),
    ("ass_off", f"from month {V['assess_start']}: rises in a straight line to {V['assess_off']} a year by month 60."),
    ("rev_a", f"assessments (both rows above) × ${V['assess_fee']:,.0f}."),
    ("rev", "IRIS for Lenders revenue + IRIS for Builders revenue + assessment revenue."),
    ("arr", "at month 60 this is the obtainable market (SOM) used on the Market sheet."),
    ("n_an", f"from month 16: (loans using IRIS + paid builder jobs) ÷ the number one analyst looks after ({V['an_ratio']} to month 24, rising evenly to {V['an_ratio_end']} by month 60), rounded up. "
             f"But no more than the places the {V['team_cap']}-person cap leaves once the directors, the other hires and the most lender success managers and engineers are counted. "
             "Once the team is full, the software carries the extra checking, so each analyst covers more jobs (the Summary shows how many at month 60)."),
    ("n_ls", f"from month 16: lenders requiring IRIS ÷ {V['ls_ratio']}, rounded up, and no more than {V['ls_max']}."),
    ("n_eng", f"from month 16: {V['eng_base']} engineers, plus one for every {V['eng_ratio']:g} lenders (rounded up), and no more than {V['eng_max']}."),
    ("c_found", f"{V['n_found']} directors × salary ÷ 12 × {1 + V['oncost']:.2f} for superannuation. ${V['sal_found']:,.0f} each in Years 1 and 2, ${V['sal_found2']:,.0f} from Year 3, rising {V['sal_raise']:.0%} a year from Year 4."),
    ("c_hire", f"the salaries of the hires in the Inputs hire table that have started, ÷ 12 × {1 + V['oncost']:.2f}, rising {V['sal_raise']:.0%} a year from Year 3."),
    ("c_an", f"deployment analysts × ${V['an_sal']:,.0f} ÷ 12 × {1 + V['oncost']:.2f}, rising {V['sal_raise']:.0%} a year from Year 3."),
    ("c_ls", f"lender success managers × ${V['ls_sal']:,.0f} ÷ 12 × {1 + V['oncost']:.2f}, rising {V['sal_raise']:.0%} a year from Year 3."),
    ("c_eng", f"engineers × ${V['eng_sal']:,.0f} ÷ 12 × {1 + V['oncost']:.2f}, rising {V['sal_raise']:.0%} a year from Year 3."),
    ("c_comm", f"loans put on IRIS this month (new and existing) × the fee for a year × {V['comm']:.0%}."),
    ("c_onb", f"loans put on IRIS this month (new and existing) × ${V['onb_cost']:,.0f}."),
    ("c_build", "that year's amount on the Inputs sheet (section 7) ÷ 12."),
    ("c_cloud", f"that year's fixed amount ÷ 12, plus (trial jobs + paid builder jobs + loans using IRIS) × ${V['cloud_var']:,.0f}."),
    ("c_sec", "that year's amount on the Inputs sheet ÷ 12."),
    ("c_ins", "that year's amount on the Inputs sheet ÷ 12."),
    ("c_sm", "that year's amount on the Inputs sheet ÷ 12."),
    ("c_lg", "that year's amount on the Inputs sheet ÷ 12."),
    ("c_off", "that year's amount on the Inputs sheet ÷ 12."),
    ("c_cont", f"in Year 1, ${V['cont_y1']:,.0f} ÷ 12; from Year 2, {V['cont_pct']:.0%} of all the cost rows above."),
    ("cost", "all the cost rows added together."),
    ("head", "directors + hires that have started + deployment analysts + lender success managers + engineers."),
    ("op", "total revenue less total costs."),
    ("in_safe", f"${V['safe']:,.0f} in month 1."),
    ("in_seed", f"${V['seed']:,.0f} in month {V['seed_m']}."),
    ("in_a", f"${V['ser_a']:,.0f} in month {V['ser_a_m']}. Optional and shown separately: cash stays positive without it."),
    ("cash0", "last month's cash + operating profit + the pre-seed round. No seed or Series A."),
    ("cash1", "last month's cash + operating profit + the pre-seed round + the seed round."),
    ("cash2", "as the row above, plus the Series A."),
    ("neg1", "99 when cash is not below zero. The Summary takes the smallest number in this row to find the first month cash falls below zero."),
    ("cumcost", "the running total of costs. The Summary uses it to find how many months the pre-seed round would last with no revenue."),
]
assert set(k for k, _ in EXPL) == set(ROWTEXT), set(ROWTEXT) ^ set(k for k, _ in EXPL)
for key, how in EXPL:
    htext(f"Row {R[key]}. {ROWTEXT[key]}: {how}")

hr += 1
htext("Words used in this model", bold=True)
for term in (
    "Loan: the construction loan a lender makes to a developer to build a project. Lenders call it a facility. The fee is charged on the whole "
    "project loan: the main loan (senior debt) and any second loan that ranks behind it (mezzanine debt).",
    "Developer: the company that owns the project and borrows to build it. The developer pays the IRIS for Lenders fee.",
    "Lender: a bank or private credit fund that lends to developers.",
    "Builder: the construction company that builds the project under a contract with the developer.",
    "Requiring IRIS: the lender writes IRIS into the loan as a condition, usually of releasing each payment of loan money as the build goes on.",
    "Basis point: one hundredth of one per cent. 15 basis points is 0.15%.",
    "Quantity surveyor (QS): the cost consultant a lender pays to check the builder's progress claims each month. IRIS works beside the QS and does not replace them.",
    "Deployment analyst: an IRIS staff member who checks each job's figures against its source records every month.",
    "Lender success manager: an IRIS staff member who looks after lenders: the reviews their credit committees need, and the relationship.",
    "Annual revenue rate: one month's revenue × 12. It shows the size of the business at that point. It is different from the revenue earned "
    "across a year, which adds up twelve months.",
    "Total market (TAM): what IRIS would earn in a year if every live job of $10M or more in Australia used it.",
    "Serviceable market (SAM): the part of the total market on jobs with a construction loan, where a lender can require IRIS.",
    "Obtainable market (SOM): the annual revenue rate the plan reaches at month 60.",
    "Operating profit (EBITDA): revenue less operating costs, before interest, tax, depreciation and amortisation. A negative figure is a loss.",
    "Contribution: what one loan earns after the costs it causes directly (analyst time, cloud use, sales commission and connection cost), "
    "before shared costs such as the directors and overheads.",
    "SAFE (simple agreement for future equity): the investor's money turns into shares at the next priced funding round. The valuation cap "
    "sets the highest company value used for that conversion.",
    "Post-money valuation cap: the cap measured after this round's money is counted. $750K at a $4M post-money cap means the investors would "
    "hold 18.75% before the next round.",
    "Base, Upside and Conservative: three versions of the plan. Base is the plan. Upside has lenders and builders starting sooner, more loans "
    "per lender and larger loans. Conservative has fewer lenders starting later, smaller loans, a lower fee and lower overheads.",
):
    htext(term)

# ---------------------------------------------------------------- One page
# The base case on a single sheet, year by year: what comes in, what goes out, what is left, and the numbers that
# drive it. Every figure is a link to the monthly sheets, the Summary or the Inputs, so nothing here is typed in.
wo = wb.create_sheet("One page")
setw(wo, {"A": 84, "B": 14, "C": 14, "D": 14, "E": 14, "F": 14})
nm, R = SHEETS["base"]
orow = 1
F_AVG = '[<1]0.000;[<10]0.00;#,##0.0'
YEAR_HEADS = [f"Year {yy}" for yy in range(1, YEARS + 1)]


def otext(text, bold=False, size=11, italic=False):
    global orow
    c = wo.cell(row=orow, column=1, value=text)
    c.font = font(bold=bold, italic=italic, size=size)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    orow += 1


def ohead(title, cols):
    """A section heading with its column headings, ruled underneath."""
    global orow
    orow += 1
    c = wo.cell(row=orow, column=1, value=title)
    c.font = font(bold=True)
    for i, name in enumerate(cols):
        h = wo.cell(row=orow, column=2 + i, value=name)
        h.font = font(bold=True)
        h.alignment = Alignment(horizontal="right")
    for col in range(1, 7):
        wo.cell(row=orow, column=col).border = BOTTOMLINE
    orow += 1


def oline(text, fn, fmt, bold=False, topline=False, n=YEARS):
    """A line with one figure in each column: fn(i) gives the formula for column i (0 is the first)."""
    global orow
    c = wo.cell(row=orow, column=1, value=text)
    c.font = font(bold=bold)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    for i in range(n):
        v = wo.cell(row=orow, column=2 + i, value=fn(i))
        v.number_format = fmt
        v.font = font(bold=bold)
        if topline:
            v.border = TOPLINE
    orow += 1


def o_base(key):  # the yearly figure on the Base sheet
    return lambda i: f"={nm}!${CL(YCOL[i + 1])}${R[key]}"


def o_avg(key):  # the average of the twelve months of the year on the Base sheet
    return lambda i: f"=AVERAGE({nm}!${mcol(12 * i + 1)}${R[key]}:${mcol(12 * i + 12)}${R[key]})"


def o_summ(key):  # the base-case yearly figure on the Summary
    return lambda i: f"=Summary!${CL(colstart['base'] + i)}${S[key]}"


def o_case_y5(key):  # the Year 5 figure on the Summary for each case
    return lambda i: f"=Summary!${CL(colstart[CASES[i][0]] + YEARS - 1)}${S[key]}"


def o_case_inp(key, div=""):  # an input for each case
    return lambda i: f"=Inputs!${CASES[i][1]}${REF[key]}{div}"


otext("IRIS financial model on one page", bold=True, size=14)
otext("The base case, which is the plan. Australian dollars. Year 1 starts in the month the pre-seed round closes. Every figure is taken from the "
      "month-by-month calculation on the Base sheet, so it changes when an input on the Inputs sheet changes.", italic=True)

ohead("1. Money coming in", YEAR_HEADS)
otext("IRIS for Lenders: the developer pays a yearly fee on each loan that uses IRIS", bold=True)
oline("Lenders requiring IRIS, at the end of the year", o_base("lenders"), F_CNT)
oline("Loans using IRIS, at the end of the year", o_base("livef"), F_CNT)
oline("Loans using IRIS, on average through the year", o_avg("livef"), F_AVG)
oline(f"Fee for one loan for a year ({V['bps'] / 100:.2f}% of the average ${V['fac_avg']:,.0f}M loan)", lambda i: f"=Summary!$B${UER['fee_af']}", F_MONEY)
oline("Lender revenue: the average number of loans × the fee", o_base("rev_f"), F_MONEY, bold=True)
orow += 1
otext("IRIS for Builders: the builder pays a subscription for each job on IRIS", bold=True)
oline("Builders paying, at the end of the year", o_base("builders"), F_CNT)
oline("Builder jobs on IRIS, at the end of the year", o_base("paid"), F_CNT)
oline("Builder jobs on IRIS, on average through the year", o_avg("paid"), F_AVG)
oline(f"Subscription for one job for a year (${V['price_b']:,.0f} a month)", lambda i: f"=Summary!$B${UER['fee_ab']}", F_MONEY)
oline("Builder revenue: the average number of jobs × the subscription", o_base("rev_b"), F_MONEY, bold=True)
orow += 1
otext("Assessments: a fixed fee to assess a troubled project", bold=True)
oline("Assessments in the year", o_summ("ass"), F_CNT1)
oline("Fee for each assessment", lambda i: f"=Inputs!$B${REF['assess_fee']}", F_MONEY)
oline("Assessment revenue: the number of assessments × the fee", o_base("rev_a"), F_MONEY, bold=True)
orow += 1
oline("Total revenue", o_base("rev"), F_MONEY, bold=True, topline=True)

ohead("2. Money going out", YEAR_HEADS)
oline(f"People on the team, at the end of the year (capped at {V['team_cap']})", o_base("head"), F_CNT)
oline("Salaries, with superannuation", o_summ("c_people"), F_MONEY)
oline("Everything else (platform, sales costs, legal, insurance, office, contingency)",
      lambda i: "=" + "+".join(f"Summary!${CL(colstart['base'] + i)}${S[k]}" for k in ("c_plat", "c_go", "c_cont")), F_MONEY)
oline("Total costs", o_summ("cost"), F_MONEY, bold=True, topline=True)

ohead("3. What is left", YEAR_HEADS)
oline("Operating profit (EBITDA): revenue less costs. Brackets mean a loss.", o_base("op"), F_MONEY, bold=True)
oline(f"Money raised from investors (${V['safe'] / 1000:,.0f}K pre-seed, then an assumed ${V['seed'] / 1e6:,.0f}M seed in month {V['seed_m']})",
      lambda i: f"={nm}!${CL(YCOL[i + 1])}${R['in_safe']}+{nm}!${CL(YCOL[i + 1])}${R['in_seed']}", F_MONEY)
oline("Cash at the end of the year (last year's cash + operating profit + money raised)", o_base("cash1"), F_MONEY, bold=True)

ohead("4. The numbers that drive it, in each case", [name for _, _, name in CASES])
oline("Lenders requiring IRIS by the end of Year 5 (a company target)", o_case_y5("lenders"), F_CNT, n=3)
oline("New loans each lender puts on IRIS a month, once it has started", o_case_inp("per_lender"), "0.0", n=3)
oline("Existing loans each lender brings onto IRIS when it starts", o_case_inp("book_fac"), F_CNT, n=3)
oline("Average size of a loan using IRIS, in $ million", o_case_inp("fac_avg"), F_CNT, n=3)
oline("Fee on each loan, as a share of the loan a year", o_case_inp("bps", "/10000"), "0.000%", n=3)
oline("Builder subscription for each job, a month", o_case_inp("price_b"), F_MONEY, n=3)
oline("Most people on the team at any time", o_case_inp("team_cap"), F_CNT, n=3)
orow += 1
oline("Result in Year 5: loans using IRIS at the end of the year", o_case_y5("livef"), F_CNT, n=3)
oline("Result in Year 5: total revenue", o_case_y5("rev"), F_MONEY, bold=True, n=3)
oline("Result in Year 5: operating profit (EBITDA)", o_case_y5("op"), F_MONEY, bold=True, n=3)
orow += 1
otext("The number of lenders is a company target and the largest single assumption in the plan. To test any number, change it on the Inputs sheet "
      "(column B is the base case, C the upside, D the conservative) and every figure on this page updates. The How it works sheet explains each step "
      "in words, and the Base sheet shows the same calculation month by month.", italic=True)

# ---------------------------------------------------------------- Read me
wr = wb.create_sheet("Read me", 0)
setw(wr, {"A": 120})
lines = [
    ("IRIS five-year financial model", font(bold=True, size=14)),
    ("IRIS Intelligence Pty Ltd (ACN 700 449 618). Version of 29 November 2026. The model behind the market, financials and round slides (11 and 13) of the IRIS Investor Pitch Deck.", font(GREY, italic=True)),
    ("", None),
    ("What the business does", font(bold=True)),
    ("IRIS reads a construction project's own systems and shows where time, cost and quality are at risk. It earns money in three ways. "
     "Lenders make IRIS a condition of their construction loans, and the developer (the borrower) pays 0.15% of the loan a year. "
     "Builders pay $3,500 a month for each live job. And lenders, receivers or administrators pay a fixed $35,000 fee to have a troubled project assessed.", font()),
    ("", None),
    ("How to read this workbook", font(bold=True)),
    ("1. Start with One page. It shows the plan on a single sheet, year by year: what comes in, what goes out, what is left, and the handful of numbers that drive it.", font()),
    ("2. How it works walks through the same model in nine steps with the base-case figures, says in words what each row of the monthly calculation does, and explains the terms used.", font()),
    ("3. Summary shows five years for each case: revenue, costs, profit, cash and the main counts, plus what one loan earns and the market size.", font()),
    ("4. Inputs holds every assumption. Columns B, C and D are the three cases; column G says where each number comes from. Every other number in the workbook is a formula, so changing an input updates every sheet.", font()),
    ("5. Base, Upside and Conservative are the month-by-month calculation, 60 months each, with yearly figures at the right.", font()),
    ("6. Market works out the size of the total, serviceable and obtainable market (explained on How it works).", font()),
    ("7. Sensitivities shows what happens to Year 5 revenue, profit and cash when one input changes, and in the downside cases.", font()),
    ("", None),
    ("Types of number (Inputs sheet, column F)", font(bold=True)),
    ("Reported: from a named published source. Measured: a published statistic. Estimate: the company's estimate, with its reasoning. "
     "Company target: a plan to achieve, not evidence. Company decision: a price, salary or funding term the company sets. Calculated: worked out from other inputs.", font()),
    ("", None),
    ("The assumptions that matter most", font(bold=True)),
    ("Lender start dates: 1, 3, 8, 14 and 20 lenders by the end of Years 1 to 5. A company target, and the largest single assumption in the plan.", font()),
    ("New loans per lender: 0.8 a month, about ten a year. At $80M each, that is a lender with about $1.5bn of construction loans.", font()),
    ("Average size of the loans using IRIS: $80M in the base case, $102M upside, $48M conservative. Larger than the market's $48M average loan, because the first lenders fund the larger jobs.", font()),
    ("Fee on each loan: 0.15% a year (15 basis points), paid by the developer. A company decision; no lender has agreed it yet.", font()),
    ("Existing loans each lender brings onto IRIS: 10, as loans are extended or refinanced. This lifts revenue early.", font()),
    ("The team is capped at 20 people. Once it is full, the software does the routine monthly checking and a few deployment analysts handle the exceptions, so each analyst covers far more jobs by month 60 (shown on the Summary). This is the claim the cost line rests on.", font()),
    ("Share of commercial work on jobs of $10M or more: 65%. It affects the market size only, and there is no outside source for it.", font()),
    ("Lenders keep adding loans for the full five years. The Sensitivities sheet shows what happens if each lender stops after three years.", font()),
    ("", None),
    ("The round", font(bold=True)),
    ("$750K pre-seed on a SAFE at a $4M post-money valuation cap, received in month 1. A $3M seed round is assumed in month 15. A Series A is optional and shown separately.", font()),
    ("", None),
    ("What is left out", font(bold=True)),
    ("R&D tax refunds, interest income and any revenue from insurers or sureties. Costs are paid in the month they occur. Money is in Australian dollars, excluding GST.", font()),
]
for i, (text, fnt) in enumerate(lines, 1):
    c = wr.cell(row=i, column=1, value=text)
    if fnt:
        c.font = fnt
    c.alignment = Alignment(wrap_text=True, vertical="top")

from openpyxl.worksheet.properties import PageSetupProperties
for sheet in wb.worksheets:
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
    sheet.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
wo.page_setup.fitToHeight = 1  # the One page sheet prints on a single page
# Reading order: One page, Read me, How it works, Summary, Sensitivities, Market, Inputs, then the three monthly sheets.
ORDER = ["One page", "Read me", "How it works", "Summary", "Sensitivities", "Market", "Inputs", "Base", "Upside", "Conservative"]
wb._sheets = [wb[n] for n in ORDER if n in wb.sheetnames] + [s for s in wb.worksheets if s.title not in ORDER]
wb.active = 0
wb.properties.title = "IRIS five-year model"
wb.properties.subject = "Market, revenue, cost and cash model: five years, three cases"
wb.properties.creator = "IRIS Intelligence Pty Ltd"
wb.properties.lastModifiedBy = "IRIS Intelligence Pty Ltd"
wb.save(OUT)
print("saved", OUT)
