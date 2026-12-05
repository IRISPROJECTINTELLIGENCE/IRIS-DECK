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
29 November 2026, later (owner): the workbook is cut back to a clean institutional model. The Read me and How it works
sheets are removed, the paragraphs and long notes are removed, and each input carries a short source (sources.py).
The full reasoning for each input stays in basis.py. No input or formula changed.
29 November 2026, later again (owner: build it as an experienced VC analyst would): one live case chosen by a
scenario switch on the Inputs sheet, one monthly sheet (Model) in place of three, a one-page Summary in A$000 that
mirrors the table on slide 11, a Unit economics sheet, and the three cases compared as saved values on the
Sensitivities sheet (scenarios.py writes scenarios.json). Inputs and formulas are unchanged; a start month outside
the five years is read as 999 by the Live column.
"""
import sys
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as CL

OUT = sys.argv[1]
import os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from basis import BASIS, YEAR_BASIS, TABLE_BASIS
from sources import SRC
# Sensitivity runs pass input changes as JSON: {"key": [base, upside, conservative]} or {"table:lenders_shift": months}.
OVERRIDE = json.loads(os.environ.get("IRIS_OVERRIDE", "{}"))
SENS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sensitivities.json")
SCEN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scenarios.json")
SCEN = int(os.environ.get("IRIS_SCENARIO", "1"))  # 1 Base, 2 Upside, 3 Conservative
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
VAL = {}  # base-case value of each input


def setw(ws, widths):
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


setw(wi, {"A": 58, "B": 13, "C": 13, "D": 13, "E": 14, "F": 26, "G": 66})
SEL = "$B$2"  # the scenario switch
wi["A1"] = "Inputs"
wi["A1"].font = font(bold=True, size=14)
wi["A2"] = "Scenario: 1 Base, 2 Upside, 3 Conservative"
wi["A2"].font = font(bold=True)
wi["B2"] = SCEN
wi["B2"].font = font(bold=True)
wi["B2"].number_format = F_INT
wi["B2"].border = Border(top=Side(style="thin"), bottom=Side(style="thin"), left=Side(style="thin"), right=Side(style="thin"))
from openpyxl.worksheet.datavalidation import DataValidation
_dv = DataValidation(type="whole", operator="between", formula1="1", formula2="3", allow_blank=False, showErrorMessage=True,
                     errorTitle="Scenario", error="Enter 1 (Base), 2 (Upside) or 3 (Conservative).")
wi.add_data_validation(_dv)
_dv.add("B2")
wi["A3"] = "A$, excluding GST. Month 1 is the month the pre-seed round closes. A dash is a start month outside the five years."
for i, h in enumerate(["Input", "Live", "Base", "Upside", "Conservative", "Unit", "Basis"], 1):
    c = wi.cell(row=4, column=i, value=h)
    c.font = font(bold=True)
    c.border = BOTTOMLINE
    if 2 <= i <= 5:
        c.alignment = Alignment(horizontal="right")
    elif i == 6:
        c.alignment = Alignment(indent=1)
wi.freeze_panes = "A5"
row = 5


TABLE_TYPE = {"lenders": "Company target", "builders": "Company target", "hires": "Company decision", "sal": "Estimate"}


def basis(typ, source):
    """The Basis column: the type of number, then a short source where there is one."""
    return typ if not source else (f"{typ}: {source}" if typ else source)


def live(r, fmt, blank_ok=False):
    """The Live column: the value of the selected scenario. A blank start month reads as 999 (never)."""
    c = wi.cell(row=r, column=2)
    rng = f"$C{r}:$E{r}"
    if blank_ok:
        c.value = f'=IF(INDEX({rng},{SEL})="",999,INDEX({rng},{SEL}))'
        c.number_format = '[=999]"-";' + fmt
    else:
        c.value = f"=INDEX({rng},{SEL})"
        c.number_format = fmt
    c.font = font()


def section(title):
    global row
    row += 1
    c = wi.cell(row=row, column=1, value=title)
    c.font = font(bold=True)
    row += 1


def inp(key, label, base, up, cons, unit, typ, source, fmt, key_decision=False):
    global row
    if key in BASIS:
        typ = BASIS[key][0]
        source = SRC.get(key, "")
    elif key[:-1] in YEAR_BASIS:
        typ = YEAR_BASIS[key[:-1]][0]
        source = SRC.get(key[:-1], "") if key.endswith("1") else ""
    else:
        source = SRC.get(key, "")
    if key in OVERRIDE:
        base, up, cons = OVERRIDE[key]
    VAL[key] = base
    wi.cell(row=row, column=1, value=label).font = font()
    for col, val in ((3, base), (4, up), (5, cons)):
        c = wi.cell(row=row, column=col, value=(None if val == 999 else val))
        c.font = font(BLUE)
        c.number_format = fmt
    live(row, fmt, blank_ok=(999 in (base, up, cons)))
    u = wi.cell(row=row, column=6, value=unit)
    u.font = font(GREY)
    u.alignment = Alignment(indent=1)  # a gap between the right-aligned figures and their unit
    wi.cell(row=row, column=7, value=basis(typ, source)).font = font(GREY)
    REF[key] = row
    row += 1


def derived(key, label, fn, unit, source, fmt):
    """A row on the Inputs sheet worked out from other inputs: one formula for the live column and each case."""
    global row
    wi.cell(row=row, column=1, value=label).font = font()
    for col, letter in ((2, "B"), (3, "C"), (4, "D"), (5, "E")):
        c = wi.cell(row=row, column=col, value=fn(letter))
        c.font = font()
        c.number_format = fmt
    u = wi.cell(row=row, column=6, value=unit)
    u.font = font(GREY)
    u.alignment = Alignment(indent=1)
    wi.cell(row=row, column=7, value=basis("Calculated", SRC.get(key, ""))).font = font(GREY)
    REF[key] = row
    row += 1


def table(key, title, rows_, header, source, fmt=F_INT):
    global row
    shift = OVERRIDE.get(f"table:{key}_shift")
    if shift:
        rows_ = [(r[0], (999 if r[1] == 999 or r[1] + shift > 60 else r[1] + shift), r[2], r[3]) for r in rows_]
    wi.cell(row=row, column=1, value=title).font = font(bold=True)
    wi.cell(row=row, column=7, value=basis(TABLE_TYPE.get(key, ""), SRC.get("table:" + key, ""))).font = font(GREY)
    row += 1
    for i, h in enumerate([header[0], "Live", "Base", "Upside", "Conservative"], 1):
        c = wi.cell(row=row, column=i, value=h)
        c.font = font(bold=True)
        c.border = BOTTOMLINE
        if i > 1:
            c.alignment = Alignment(horizontal="right")
    row += 1
    first = row
    for r in rows_:
        wi.cell(row=row, column=1, value=r[0]).font = font()
        for col, val in zip((3, 4, 5), r[1:4]):
            c = wi.cell(row=row, column=col, value=(None if val == 999 else val))
            c.font = font(BLUE)
            c.number_format = fmt
        live(row, fmt, blank_ok=(key != "sal"))
        row += 1
    REF[key] = (first, row - 1)
    row += 1


IB19 = "IBISWorld E3019 Multi-Unit Apartment and Townhouse Construction in Australia (2026)"
IB21 = "IBISWorld E3021 Commercial and Industrial Building Construction in Australia (2026)"

section("1. Market")
for key, label, val, src in [
    ("mu_med", "Apartment work a year: medium-rise (4 to 8 storeys)", 18.9, IB19 + ", 2025-26: $18.9bn."),
    ("mu_high", "Apartment work a year: high-rise (9 storeys and up)", 14.6, IB19 + ", 2025-26: $14.6bn."),
    ("ci_tot", "Commercial and industrial work a year, all job sizes", 70.9, IB21 + ", 2026-27: $70.9bn."),
]:
    inp(key, label, val, val, val, "A$bn a year", "Reported", src, F_BN)
inp("ci_big", "Commercial and industrial: share on jobs of $10M or more", 0.65, 0.65, 0.65, "% of value", "Estimate",
    "IBISWorld does not split by job size. Cross-check: the top 50 builders started 722 projects worth $43.9bn in 2025, about $61M each (Hubexo, April 2026).", F_PCT)
inp("mu_dev", "Apartments: developer-funded share", 0.88, 0.88, 0.88, "% of value", "Reported", IB19 + ", major markets: developers and REITs 48.8% plus owners and small developers 39.2%.", F_PCT)
inp("ci_dev", "Commercial and industrial: developer-funded share", 0.731, 0.731, 0.731, "% of value", "Reported", IB21 + ", major markets: commercial 59.8% plus industrial 13.3% property developers.", F_PCT)
inp("q_mu", "Apartments: Queensland share", 0.196, 0.196, 0.196, "% of value", "Reported", IB19 + ", geographic breakdown, 2024-25.", F_PCT)
inp("q_ci", "Commercial and industrial: Queensland share", 0.182, 0.182, 0.182, "% of value", "Reported (proxy)", IB21 + ", share of establishments; used as the proxy for work done.", F_PCT)
inp("build_mu", "Build time: apartments", 29, 29, 29, "months", "Measured", "ABS average completion time, FY2025-26: 9.54 quarters (10.03 in Queensland).", F_INT)
inp("build_ci", "Build time: commercial and industrial, $10M or more", 24, 24, 24, "months", "Estimate", "Cross-check: ABS non-residential work yet to be done $76.4bn at March 2026 against about $70bn of work a year.", F_INT)
inp("mkt_job", "Average build contract, jobs of $10M or more", 40, 40, 40, "A$M", "Estimate", "Counts the live jobs in the market. Cross-checks: SEQ apartment jobs on hold average about $48M (PRD, Sep 2026); a listed lender's senior construction loans about $39M (Jun 2026); the top 50 builders' 2025 starts averaged about $61M (Hubexo, April 2026). Kept apart from the facilities under IRIS below (D-52), so targeting larger jobs does not shrink the count of jobs in the market.", F_NUM)
inp("fac_ratio", "Loan-to-contract multiple", 1.2, 1.2, 1.2, "times", "Estimate",
    "The fee is charged on the whole debt facility, senior alone or senior plus mezzanine. Lenders fund 60–80% of total development cost (banks 60–70%, non-banks 75–80%: Feasly, Vertex Capital 2026) and the build is about two-thirds of that cost. Senior plus mezzanine at 80% of cost is 1.2 times the build contract. Used to turn the market's average job into an average facility.", '0.00')
inp("distress", "Funded jobs that stall or default, a year", 0.04, 0.05, 0.03, "% a year", "Estimate",
    "Construction was 24.5% of FY2025-26 insolvencies (3,472 of 14,153, ASIC) and 37% in July–August 2026 with Bathla. There is no public series for funded $10M-plus projects; 4% is the company's estimate.", F_PCT)

section("2. Prices")
inp("price_b", "IRIS for Builders: subscription per live job", 3500, 3500, 3500, "A$ a month", "Company", "Follows the builder across its jobs.", F_MONEY)
inp("bps", "IRIS for Lenders: fee on each loan, a year", 15, 15, 12.5, "basis points (15 = 0.15%)", "Company", "On the full project debt stack, paid by the developer as a condition of the facility, as it pays the QS. Cross-check: QS progress monitoring on a job of this size is in the same range (Pekaj Group 2026; Feasly 2026).", '0.0')
inp("fee_floor", "Minimum fee per loan", 3500, 3500, 3500, "A$ a month", "Company", "No facility pays less than a builder subscription.", F_MONEY)
inp("fac_avg", "Average size of the loans using IRIS", 80, 102, 48, "A$M", "Company decision", "The size of the facilities IRIS is written into, senior debt alone or senior with mezzanine. Set by the owner on 26 November 2026: the lenders that adopt first write the larger mid- and high-rise jobs. Base $80M is $120,000 a year at 15 bps; no cap (D-51). Drives the lender line only; the market is sized on the market average job above.", F_NUM)
derived("mkt_fac", "Average construction loan, market", lambda L: f"={L}{REF['mkt_job']}*{L}{REF['fac_ratio']}", "A$M", "Market average job × debt multiple; prices the facility fee in the Market sheet ($48M, $72,000 a year at 15 bps).", F_NUM)
inp("assess_fee", "Assessment fee", 35000, 45000, 25000, "A$", "Estimate (benchmarked)",
    "Benchmark: a QS initial financier's report on a commercial job is $8,000–20,000, non-bank lenders at the upper end; a final account review $2,000–5,000 (Pekaj Group, 2026); full QS cost management runs 0.5–2% of build value (Feasly, 2026). An assessment on a stalled $40M job sits between an initial report and a cost-management engagement.", F_MONEY)

section("3. IRIS for Lenders")
inp("per_lender", "New loans per lender, a month", 0.8, 1.0, 0.5, "loans a month", "Estimate",
    "About ten facilities a year of $80M, roughly $770M of originations: a construction book of about $1.5bn turning over on 24-month terms. Larger lenders write more; the average across twenty includes smaller funds.", "0.00")
inp("book_fac", "Existing loans re-signed per lender", 10, 14, 6, "loans", "Estimate",
    "A lender's live book re-papers at extensions and refinances; about half of a 20-facility book is assumed to come under the condition in the 18 months after adoption. The rest completes before it re-papers.", F_INT)
inp("book_m", "Re-signing period", 18, 15, 24, "months", "Estimate", "Extensions and refinances fall across the book's remaining terms.", F_INT)
inp("fac_term", "Loan term on IRIS", 24, 24, 24, "months", "Estimate", "Facilities leave the count at completion.", F_INT)
inp("lend_life", "Months a lender keeps adding new loans", 60, 60, 60, "months", "Estimate", "Retention. 60 means no lender stops within the five years.", F_INT)
table("lenders", "Lender start months",
      [(f"Lender {i}", b, u, c) for i, (b, u, c) in enumerate([
          (12, 12, 12), (18, 17, 21), (22, 20, 27), (26, 23, 33), (29, 26, 40), (32, 28, 48), (34, 30, 56), (36, 32, 999),
          (39, 34, 999), (41, 36, 999), (43, 38, 999), (45, 40, 999), (47, 42, 999), (48, 44, 999), (50, 46, 999), (52, 48, 999),
          (54, 50, 999), (56, 52, 999), (58, 54, 999), (60, 56, 999)], 1)],
      ["Lender", "Base", "Upside", "Conservative"],
      "Company target: 1 / 3 / 8 / 14 / 20 lenders by the end of Years 1–5. The design partner is lender 1 (month 12). Lenders 2 onwards follow a live result at lender 1.")

section("4. IRIS for Builders")
inp("rd_start", "R&D partner jobs: start month", 3, 3, 3, "month", "Company", "Two live jobs connected through the R&D partnership by month 3.", F_INT)
inp("rd_n", "R&D partner jobs (unpaid)", 2, 2, 2, "jobs", "Company", "", F_INT)
inp("paid_start", "First paying builders: start month", 6, 6, 7, "month", "Company", "After the position reconciles to the builder's own cost reports.", F_INT)
inp("jobs_start", "Jobs per builder at signing", 2, 2, 2, "jobs", "Company", "", F_INT)
inp("jobs_ramp", "Jobs added per builder, a month", 0.5, 0.5, 0.33, "jobs a month", "Estimate", "A new job about once in two months.", "0.00")
inp("jobs_cap", "Maximum jobs per builder", 6, 7, 5, "jobs", "Estimate", "A SEQ Tier 2 builder runs about three to eight jobs of $10M or more at a time (founder observation).", F_INT)
table("builders", "Builder start months",
      [(f"Builder {i}", b, u, c) for i, (b, u, c) in enumerate([
          (6, 6, 7), (6, 6, 7), (12, 11, 15), (20, 17, 24), (28, 22, 33), (33, 26, 42), (37, 30, 51), (40, 33, 60), (43, 36, 999), (46, 39, 999),
          (48, 42, 999), (50, 44, 999), (52, 46, 999), (54, 48, 999), (56, 50, 999), (58, 52, 999), (60, 54, 999), (999, 56, 999), (999, 58, 999), (999, 60, 999)], 1)],
      ["Builder", "Base", "Upside", "Conservative"],
      "Company target: five builders at about six jobs each by month 36, and a sixth from month 33. From Year 4 builders under a lender condition bring their other jobs and the count rises with lender adoption.")


section("5. Distressed-project assessments")
inp("assess_start", "Assessments: start month", 30, 27, 36, "month", "Company", "After the platform is proven on live jobs.", F_INT)
inp("assess_off", "Assessments a year on projects not on IRIS, by Year 5", 8, 12, 3, "assessments a year", "Estimate",
    "Lenders, receivers and administrators on projects not under the condition. Ramps linearly from the start month. About 140 funded $10M-plus projects a year stall nationally at a 4% rate; 8 is about 6% of them.", F_INT)
inp("assess_on", "Stalled loans on IRIS that take an assessment", 0.6, 0.75, 0.4, "%", "Estimate", "A lender already on IRIS usually needs the assessment when a facility stalls.", F_PCT)

section("6. Team")
inp("n_found", "Directors, full-time from month 1", 2, 2, 2, "people", "Company", "", F_INT)
inp("sal_found", "Director salary each, Years 1 and 2", 100000, 100000, 100000, "A$ a year", "Company decision", "", F_MONEY, key_decision=True)
inp("oncost", "Superannuation", 0.12, 0.12, 0.12, "% of salary", "Reported", "Superannuation guarantee 12% from 1 July 2025.", F_PCT)
inp("sal_raise", "Salary growth from Year 3", 0.03, 0.03, 0.03, "% a year", "Estimate", "", F_PCT)
inp("sal_found2", "Director salary each, from Year 3", 180000, 180000, 150000, "A$ a year", "Company", "Market rate once the seed is in and lenders are live.", F_MONEY)
inp("an_ratio", "Jobs and loans per deployment analyst, to month 24", 8, 10, 10, "per analyst", "Estimate", "An analyst keeps each position checked against its source records monthly; about eight live jobs each at launch. Analysts are hired by formula as the count grows.", F_INT)
inp("an_ratio_end", "Jobs and loans per deployment analyst, by month 60", 15, 15, 15, "per analyst", "Estimate", "The software takes on more of the monthly checking as it matures: the ratio rises evenly from month 25 to month 60 (D-59).", F_INT)
inp("an_sal", "Deployment analyst salary", 110000, 110000, 110000, "A$ a year", "Estimate", "", F_MONEY)
inp("ls_ratio", "Lenders per lender success manager", 4, 4, 4, "per manager", "Estimate", "Runs credit-committee reviews and holds the relationship; the lender onboarding lead (a fixed role) sets up each book (D-59).", F_INT)
inp("ls_sal", "Lender success manager salary", 140000, 140000, 140000, "A$ a year", "Estimate", "", F_MONEY)
inp("eng_base", "Engineers from month 16, base", 2, 2, 1, "people", "Company", "Connectors, platform, reliability.", F_INT)
inp("eng_ratio", "Lenders per additional engineer", 4, 4, 4, "per engineer", "Estimate", "The lender view is shared across lenders: each new lender adds set-up work (facility structures, reporting formats, security review), not a new product (D-59).", "0.0")
inp("eng_sal", "Engineer salary", 170000, 170000, 170000, "A$ a year", "Estimate", "", F_MONEY)
inp("team_cap", "Team cap", 20, 20, 20, "people", "Company decision", "", F_INT, key_decision=True)
inp("ls_max", "Lender success managers, maximum", 2, 2, 2, "people", "Company decision", "", F_INT)
inp("eng_max", "Engineers, maximum", 4, 4, 4, "people", "Company decision", "", F_INT)
inp("onb_cost", "Connection cost per new loan", 4000, 4000, 5000, "A$", "Estimate", "Connector setup, record mapping and the first reconciliation, mostly contractor and analyst time.", F_MONEY)
inp("comm", "Sales commission", 0.08, 0.08, 0.08, "% of first-year fee", "Estimate", "Paid on each new facility's first-year fee.", F_PCT)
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
table("hires", "Other hires: start months",
      [(r[0], r[2], r[3], r[4]) for r in HIRES], ["Role", "Base", "Upside", "Conservative"],
      "Fixed roles. Deployment analysts, lender success managers and engineers are hired by formula as facilities and lenders grow (inputs above). Salaries in the next table.")
table("sal", "Other hires: salaries, A$ a year",
      [(r[0], r[1], r[1], r[1]) for r in HIRES], ["Role", "Base", "Upside", "Conservative"], "Market rates for Brisbane and Gold Coast, 2026 (estimate).", F_MONEY)

section("7. Other costs")
for key, label, vals, unit, typ, src in [
    ("build_y", "Platform build and contract engineering", [320000, 90000, 90000, 60000, 60000], "A$ a year", "Company", "Year 1 is the enterprise product build in the use of funds."),
    ("cloud_fix", "Cloud, AI models and tools, fixed", [9600, 24000, 60000, 120000, 180000], "A$ a year", "Estimate", "Hosting, monitoring, development tools; grows with the team."),
    ("sec_y", "Security audit and certification", [30000, 35000, 60000, 80000, 100000], "A$ a year", "Estimate", "An independent security audit and penetration test in Year 1; certification when a lender's procurement requires it."),
    ("ins_y", "Insurance (professional indemnity and cyber)", [10000, 45000, 150000, 300000, 500000], "A$ a year", "Estimate", "Lender reliance raises professional indemnity cover as facilities under the condition grow."),
    ("sm_y", "Sales and marketing, non-salary", [20000, 120000, 400000, 1000000, 1600000], "A$ a year", "Estimate", "Events, travel, content, lender and broker channel."),
    ("lg_y", "Legal, accounting and IP", [20000, 40000, 120000, 220000, 320000], "A$ a year", "Estimate", "Reliance terms, side-deed templates, mandate opinion, trademarks."),
    ("off_y", "Office and overheads", [0, 12000, 90000, 300000, 480000], "A$ a year", "Estimate", "Remote in Years 1–2; Brisbane or Gold Coast office from Year 3."),
]:
    for yi, v in enumerate(vals, 1):
        vc = v if (yi <= 2 or key in ("build_y", "sec_y")) else round(v * 0.5, -3)
        inp(f"{key}{yi}", f"{label}: Year {yi}", v, v, vc, unit, typ, (src + " Conservative runs non-salary overheads at half from Year 3.") if yi == 1 else "", F_MONEY)
inp("cloud_var", "Cloud and AI model use per live job or loan", 250, 250, 300, "A$ a month", "Estimate", "Model inference, storage and connectors per live job.", F_MONEY)
inp("cont_y1", "Contingency, Year 1", 10000, 10000, 10000, "A$", "Company", "Use of funds contingency line.", F_MONEY)
inp("cont_pct", "Contingency, Years 2–5", 0.05, 0.05, 0.05, "% of costs", "Estimate", "", F_PCT)

section("8. Funding rounds")
inp("safe", "Pre-seed round (SAFE), month 1", 750000, 750000, 750000, "A$", "Company decision", "$750K SAFE at a $4M post-money valuation cap.", F_MONEY, key_decision=True)
inp("seed", "Seed round", 3000000, 3000000, 3000000, "A$", "Company", "Seed in months 15–18, raised on a product in paid use.", F_MONEY)
inp("seed_m", "Seed round: month received", 15, 15, 15, "month", "Company", "", F_INT)
inp("ser_a", "Series A round (optional)", 8000000, 8000000, 0, "A$", "Company", "Optional: funds a faster lender rollout and national sales from Year 4. Cash is shown with and without it.", F_MONEY)
inp("ser_a_m", "Series A: month received", 36, 33, 999, "month", "Company", "", F_INT)

# The budget the pre-seed round is raised against. These seven lines do not drive the model: Year 1 costs come from
# sections 6 and 7. The Summary sheet sets the two side by side and bridges the round to cash at the end of Year 1.
section("9. Use of funds (pre-seed round; does not drive the model)")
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


ROWTEXT = {}  # the label of each monthly row


def build_month_sheet(ws, col, title):
    setw(ws, {"A": 66, "B": 13})
    for m in range(1, MONTHS + 1):
        ws.column_dimensions[mcol(m)].width = 10.5
    ws.column_dimensions[CL(CLAST + 1)].width = 3
    for y in range(1, YEARS + 1):
        ws.column_dimensions[CL(YCOL[y])].width = 13
    ws["A1"] = title
    ws["A1"].font = font(bold=True, size=14)
    ws["A2"] = '=INDEX(Inputs!$C$4:$E$4,Inputs!' + SEL + ')&" case. A$. 60 months, with annual figures at the right."'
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
        ws.cell(row=4, column=YCOL[yy], value="total or year end").font = font(GREY, italic=True)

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
    row_def("rd", "R&D partner jobs (unpaid)", "jobs",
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
    row_def("arr", "Annual revenue rate (month × 12)", "A$", lambda m, p: f"={m}{R['rev']}*12", F_MONEY, "stock")
    blank()
    blank("Team and costs")
    # Analysts are hired at the ratio, up to the places the team cap leaves once every other role is at its most:
    # cap - directors - the fixed roles hired in this case - most lender success managers - most engineers.
    # The limit is the same every month, so analysts are never let go to make room for a later hire.
    row_def("n_an", "Deployment analysts (number)", "people", lambda m, p: (
        f"=IF({m}$3<16,0,MAX(0,MIN(ROUNDUP(({m}{R['livef']}+{m}{R['paid']})/({I('an_ratio',col)}+({I('an_ratio_end',col)}-{I('an_ratio',col)})*MAX(0,MIN(1,({m}$3-24)/36))),0),"
        f"{I('team_cap',col)}-{I('n_found',col)}-COUNTIF({hst},\"<={MONTHS}\")-{I('ls_max',col)}-{I('eng_max',col)})))"), F_CNT, "stock")
    row_def("n_ls", "Lender success managers (number)", "people", lambda m, p: f"=IF({m}$3<16,0,MIN({I('ls_max',col)},ROUNDUP({m}{R['lenders']}/{I('ls_ratio',col)},0)))", F_CNT, "stock")
    row_def("n_eng", "Engineers (number)", "people", lambda m, p: f"=IF({m}$3<16,0,MIN({I('eng_max',col)},{I('eng_base',col)}+ROUNDUP({m}{R['lenders']}/{I('eng_ratio',col)},0)))", F_CNT, "stock")
    row_def("c_found", "Directors' pay", "A$", lambda m, p: f"={I('n_found',col)}*IF({m}$4<=2,{I('sal_found',col)},{I('sal_found2',col)})/12*(1+{I('oncost',col)})*(1+{I('sal_raise',col)})^MAX(0,{m}$4-3)", F_MONEY)
    row_def("c_hire", "Other staff pay", "A$", lambda m, p: f"=SUMPRODUCT(ISNUMBER({hst})*({hst}<={m}$3)*{sal})/12*(1+{I('oncost',col)})*(1+{I('sal_raise',col)})^MAX(0,{m}$4-2)", F_MONEY)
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
    row_def("c_lg", "Legal, accounting and IP", "A$", lambda m, p: f"={yv('lg_y', m)}/12", F_MONEY)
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
    row_def("neg1", "Check: month if cash with the seed is below zero", "month", lambda m, p: f"=IF({m}{R['cash1']}<0,{m}$3,99)", F_INT, "helper")
    row_def("cumcost", "Check: cumulative costs", "A$", lambda m, p: f"={(p + str(R['cumcost']) + '+') if p else ''}{m}{R['cost']}", F_MONEY, "helper")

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


MODEL = ("Model", build_month_sheet(wb.create_sheet("Model"), "B", "Monthly model"))  # reads the Live column

# ---------------------------------------------------------------- Market
wm = wb.create_sheet("Market", 1)
setw(wm, {"A": 74, "B": 16, "C": 14, "D": 46})
wm["A1"] = "Market size: TAM, SAM and SOM"
wm["A1"].font = font(bold=True, size=14)
wm["A2"] = "TAM and SAM use the base-case inputs. SOM follows the scenario selected on the Inputs sheet. A$."
wm["A2"].font = font(GREY, italic=True)
for i, h in enumerate(["Line", "Value", "Unit", "Basis"], 1):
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
    h = wm.cell(row=mr, column=4, value=how or None)
    h.font = font(GREY)
    M[key] = mr
    mr += 1


def IB(key):
    return f"Inputs!$C${REF[key]}"  # the Base column


def mref(key):
    return f"$B${M[key]}"


msec("A. Building work a year, jobs of $10M or more")
mline("mu_in", "Apartment work a year", f"={IB('mu_med')}+{IB('mu_high')}", "A$bn", "IBISWorld E3019: medium-rise + high-rise", F_BN, link=True)
mline("ci_in", "Commercial and industrial work a year on jobs of $10M or more", f"={IB('ci_tot')}*{IB('ci_big')}", "A$bn", "IBISWorld E3021 × share on $10M+ jobs", F_BN, link=True)
msec("B. Work under construction and live jobs")
mline("mu_live", "Apartment work under construction", f"={mref('mu_in')}*{IB('build_mu')}/12", "A$bn", "Work a year × build time", F_BN)
mline("ci_live", "Commercial and industrial work under construction", f"={mref('ci_in')}*{IB('build_ci')}/12", "A$bn", "Work a year × build time", F_BN)
mline("live_val", "All work under construction, Australia", f"={mref('mu_live')}+{mref('ci_live')}", "A$bn", "", F_BN, bold=True)
mline("dev_live", "Work under construction with a construction loan", f"={mref('mu_live')}*{IB('mu_dev')}+{mref('ci_live')}*{IB('ci_dev')}", "A$bn", "Developer-funded share", F_BN)
mline("live_n", "Live jobs of $10M or more, Australia", f"={mref('live_val')}*1000/{IB('mkt_job')}", "jobs", "Value ÷ average contract", F_CNT, bold=True)
mline("live_dev", "of which carry a construction loan (would pay the loan fee)", f"={mref('dev_live')}*1000/{IB('mkt_job')}", "jobs", "", F_CNT)
mline("live_oth", "of which have no construction loan (would pay the builder subscription)", f"={mref('live_n')}-{mref('live_dev')}", "jobs", "", F_CNT)
msec("C. Annual price per job")
mline("fee_fac", "Loan fee a year on an average market loan", f"=MAX({IB('mkt_fac')}*1000000*{IB('bps')}/10000,{IB('fee_floor')}*12)", "A$ a year", "Average market loan × fee, not below the floor", F_MONEY)
mline("fee_b", "Builder subscription a year, per job", f"={IB('price_b')}*12", "A$ a year", "Monthly subscription × 12", F_MONEY)
mline("fee_a", "Assessment fees a year, Australia", f"={mref('live_dev')}*{IB('distress')}*{IB('assess_fee')}/1000000", "A$M a year", "Funded jobs × stall rate × fee", F_MONEY_M)
msec("D. Market, A$M a year")
mline("tam_f", "Loan fees on every job with a construction loan", f"={mref('live_dev')}*{mref('fee_fac')}/1000000", "A$M a year", "Funded jobs × loan fee", F_MONEY_M)
mline("tam_b", "Builder subscriptions on every other job", f"={mref('live_oth')}*{mref('fee_b')}/1000000", "A$M a year", "Other jobs × subscription", F_MONEY_M)
mline("tam", "Total market (TAM): every live job, Australia", f"={mref('tam_f')}+{mref('tam_b')}+{mref('fee_a')}", "A$M a year", "Loan fees + subscriptions + assessments", F_MONEY_M, bold=True, out=True)
mline("sam", "Serviceable market (SAM): jobs with a construction loan, Australia", f"={mref('tam_f')}+{mref('fee_a')}", "A$M a year", "Loan fees + assessments", F_MONEY_M, bold=True, out=True)
mline("q_dev", "Queensland work under construction with a construction loan", f"={mref('mu_live')}*{IB('q_mu')}*{IB('mu_dev')}+{mref('ci_live')}*{IB('q_ci')}*{IB('ci_dev')}", "A$bn", "Queensland share", F_BN)
mline("q_oth", "Queensland work under construction without a construction loan", f"={mref('mu_live')}*{IB('q_mu')}*(1-{IB('mu_dev')})+{mref('ci_live')}*{IB('q_ci')}*(1-{IB('ci_dev')})", "A$bn", "", F_BN)
mline("q_live", "Live jobs of $10M or more, Queensland", f"=({mref('q_dev')}+{mref('q_oth')})*1000/{IB('mkt_job')}", "jobs", "", F_CNT)
mline("q_mkt", "First market: Queensland", f"=({mref('q_dev')}*1000/{IB('mkt_job')}*{mref('fee_fac')}+{mref('q_oth')}*1000/{IB('mkt_job')}*{mref('fee_b')})/1000000+{mref('q_dev')}*1000/{IB('mkt_job')}*{IB('distress')}*{IB('assess_fee')}/1000000", "A$M a year", "Same method as TAM", F_MONEY_M)
nm, R = MODEL
mline("som", "Obtainable market (SOM): annual revenue rate at month 60", f"={nm}!${mcol(MONTHS)}${R['arr']}/1000000", "A$M a year", "Month 60 revenue × 12", F_MONEY_M, link=True, bold=True, out=True)
mline("som36", "Annual revenue rate at month 36", f"={nm}!${mcol(36)}${R['arr']}/1000000", "A$M a year", "", F_MONEY_M, link=True)
mline("som_sam", "SOM as a share of SAM", f"={mref('som')}/{mref('sam')}", "", "", F_PCT)
mline("som_sh", "SOM as a share of TAM", f"={mref('som')}/{mref('tam')}", "", "", F_PCT)
msec("E. Checks on SOM (month 60)")
mline("som_jobs", "Jobs using IRIS: loans plus paid builder jobs", f"={nm}!${mcol(MONTHS)}${R['livef']}+{nm}!${mcol(MONTHS)}${R['paid']}", "jobs", "", F_CNT, link=True)
mline("som_jobs_sh", "as a share of all live jobs of $10M or more", f"={mref('som_jobs')}/{mref('live_n')}", "", "", F_PCT)
mline("fac_val", "Value of all construction loans, Australia", f"={mref('dev_live')}*{IB('fac_ratio')}", "A$bn", "Funded work × loan-to-contract multiple", F_BN)
mline("som_fac", "Value of loans using IRIS", f"={nm}!${mcol(MONTHS)}${R['livef']}*Inputs!$B${REF['fac_avg']}/1000", "A$bn", "Loans × average size", F_BN, link=True)
mline("som_fac_sh", "as a share of all construction loans", f"={mref('som_fac')}/{mref('fac_val')}", "", "", F_PCT)

# ---------------------------------------------------------------- Summary
# One page for the selected scenario, laid out as slide 11's table: P&L, cash, year-end counts, then Year 5 by case.
nm, R = MODEL
F_K = '#,##0,;(#,##0,);"-"'  # shown in A$000
F_PCT0 = '#,##0%;(#,##0%);"-"'
SCEN_NAME = f"INDEX(Inputs!$C$4:$E$4,Inputs!{SEL})"
YEAR_HEADS = [f"Year {yy}" for yy in range(1, YEARS + 1)]
SC = json.load(open(SCEN_FILE)) if os.path.exists(SCEN_FILE) and not os.environ.get("IRIS_NO_SENS") and not OVERRIDE else None

ws = wb.create_sheet("Summary", 0)
setw(ws, {"A": 40, "B": 13, "C": 13, "D": 13, "E": 13, "F": 13})
ws["A1"] = "IRIS five-year model"
ws["A1"].font = font(bold=True, size=14)
ws["A2"] = f'={SCEN_NAME}&" case. A$000 unless stated. Year 1 starts in the month the pre-seed round closes."'
sr = 3
S = {}


def shead(title, cols=YEAR_HEADS):
    global sr
    sr += 1
    ws.cell(row=sr, column=1, value=title).font = font(bold=True)
    for i, name in enumerate(cols):
        h = ws.cell(row=sr, column=2 + i, value=name)
        h.font = font(bold=True)
        h.alignment = Alignment(horizontal="right")
    for col in range(1, 7):
        ws.cell(row=sr, column=col).border = BOTTOMLINE
    sr += 1


def sline(key, text, fn, fmt, bold=False, topline=False, n=YEARS):
    """One line: fn(i) gives the formula or value for column i (0 is the first); None leaves the cell empty."""
    global sr
    ws.cell(row=sr, column=1, value=text).font = font(bold=bold)
    for i in range(n):
        v = fn(i)
        if v is None:
            continue
        c = ws.cell(row=sr, column=2 + i, value=v)
        c.number_format = fmt
        c.font = font(bold=bold)
        if topline:
            c.border = TOPLINE
    S[key] = sr
    sr += 1


def my(*keys):  # the yearly figure on the Model sheet (several keys are added)
    return lambda i: "=" + "+".join(f"{nm}!${CL(YCOL[i + 1])}${R[k]}" for k in keys)


def sc(key, i):
    return f"${CL(2 + i)}${S[key]}"


shead("Profit and loss")
sline("rev_f", "IRIS for Lenders", my("rev_f"), F_K)
sline("rev_b", "IRIS for Builders", my("rev_b"), F_K)
sline("rev_a", "Assessments", my("rev_a"), F_K)
sline("rev", "Revenue", my("rev"), F_K, bold=True, topline=True)
sline("growth", "Growth", lambda i: None if i == 0 else f'=IF({sc("rev", i - 1)}=0,"",{sc("rev", i)}/{sc("rev", i - 1)}-1)', F_PCT0)
sline("c_people", "People", my("c_found", "c_hire", "c_an", "c_ls", "c_eng"), F_K)
sline("c_plat", "Platform, cloud and security", my("c_build", "c_cloud", "c_sec"), F_K)
sline("c_go", "Sales, legal, insurance and office", my("c_sm", "c_comm", "c_onb", "c_lg", "c_ins", "c_off"), F_K)
sline("c_cont", "Contingency", my("c_cont"), F_K)
sline("cost", "Total costs", my("cost"), F_K, bold=True, topline=True)
sline("op", "EBITDA", my("op"), F_K, bold=True)
sline("margin", "EBITDA margin", lambda i: f'=IF({sc("rev", i)}=0,"",{sc("op", i)}/{sc("rev", i)})', F_PCT0)

shead("Cash")
S["close"] = sr + 3
sline("open", "Opening cash", lambda i: 0 if i == 0 else f"={sc('close', i - 1)}", F_K)
sline("cf_op", "EBITDA", lambda i: f"={sc('op', i)}", F_K)
sline("raised", "Capital raised", my("in_safe", "in_seed"), F_K)
sline("close", "Closing cash", my("cash1"), F_K, bold=True, topline=True)

shead("Year end")
sline("arr", "ARR", my("arr"), F_K)
sline("lenders", "Lenders", my("lenders"), F_CNT)
sline("livef", "Loans on IRIS", my("livef"), F_CNT)
sline("builders", "Paying builders", my("builders"), F_CNT)
sline("paid", "Paid builder jobs", my("paid"), F_CNT)
sline("head", "Headcount", my("head"), F_CNT)

CASE_KEYS = [c for c, _, _ in CASES]
if SC:
    shead("Year 5 by case (saved at build)", [name for _, _, name in CASES])
    for text, key, fmt in (("Revenue", "rev", F_K), ("EBITDA", "ebitda", F_K), ("Closing cash", "cash", F_K), ("Lenders", "lenders", F_CNT), ("Loans on IRIS", "loans", F_CNT)):
        sline("y5_" + key, text, lambda i, key=key: SC[CASE_KEYS[i]][key][YEARS - 1], fmt, bold=(key in ("rev", "ebitda")), n=3)

# ---------------------------------------------------------------- Unit economics
wu = wb.create_sheet("Unit economics")
setw(wu, {"A": 56, "B": 16})
wu["A1"] = "Unit economics"
wu["A1"].font = font(bold=True, size=14)
wu["A2"] = f'={SCEN_NAME}&" case. A$."'
M60 = f"{nm}!${mcol(60)}$"
Y5 = f"{nm}!${CL(YCOL[5])}$"
IN = lambda k: f"Inputs!$B${REF[k]}"  # the Live column
FEE = f"MAX({IN('fac_avg')}*1000000*{IN('bps')}/10000,{IN('fee_floor')}*12)"
UE = [
    ("Per loan, a year", None),
    ("u_fee", "Fee per loan", f"={FEE}", F_MONEY),
    ("u_an", "less deployment analyst time", "=-" + IN('an_sal') + "*(1+" + IN('oncost') + ")*(1+" + IN('sal_raise') + ")^3/IF({jpa}=0,1,{jpa})", F_MONEY),
    ("u_cl", "less cloud and AI model use", f"=-{IN('cloud_var')}*12", F_MONEY),
    ("u_acq", "less commission and connection cost, spread over the term", f"=-({IN('comm')}*{FEE}+{IN('onb_cost')})/({IN('fac_term')}/12)", F_MONEY),
    ("u_con", "Contribution per loan", "=SUM({u_fee}:{u_acq})", F_MONEY),
    ("u_pct", "Contribution margin", "=IF({u_fee}=0,0,{u_con}/{u_fee})", F_PCT),
    ("Per lender, month 60", None),
    ("fpl", "Fees a year per lender", f"=IF({M60}{R['lenders']}=0,0,{M60}{R['rev_f']}*12/{M60}{R['lenders']})", F_MONEY),
    ("fpl_n", "Loans per lender", f"=IF({M60}{R['lenders']}=0,0,{M60}{R['livef']}/{M60}{R['lenders']})", F_CNT1),
    ("Team", None),
    ("jpa", "Jobs and loans per deployment analyst, month 60", f"=IF({M60}{R['n_an']}=0,0,({M60}{R['livef']}+{M60}{R['paid']})/{M60}{R['n_an']})", F_CNT1),
    ("rpe", "Revenue per head, Year 5", f"=IF({Y5}{R['head']}=0,0,{Y5}{R['rev']}/{Y5}{R['head']})", F_MONEY),
    ("maxteam", "Largest team in any month", f"=MAX({nm}!${mcol(1)}${R['head']}:${mcol(MONTHS)}${R['head']})", F_CNT),
    ("Year 5 cost structure", None),
    ("c_job", "Costs that scale with jobs", f"={Y5}{R['c_an']}+{Y5}{R['c_comm']}+{Y5}{R['c_onb']}+{Y5}{R['c_cloud']}-{IN('cloud_fix5')}", F_MONEY),
    ("c_len", "Costs that scale with lenders", f"={Y5}{R['c_ls']}+{Y5}{R['c_eng']}", F_MONEY),
    ("c_fix", "Fixed costs", "=" + f"{Y5}{R['cost']}" + "-{c_job}-{c_len}", F_MONEY),
    ("m5", "Year 5 EBITDA margin", f"=IF({Y5}{R['rev']}=0,0,{Y5}{R['op']}/{Y5}{R['rev']})", F_PCT),
    ("Run rate and cash", None),
    ("arr49", "ARR at month 49", f"={nm}!${mcol(49)}${R['arr']}", F_MONEY),
    ("arr60", "ARR at month 60", f"={nm}!${mcol(60)}${R['arr']}", F_MONEY),
    ("low", "Lowest cash balance, with the seed", f"=MIN({nm}!${mcol(1)}${R['cash1']}:${mcol(MONTHS)}${R['cash1']})", F_MONEY),
    ("neg", "First month cash is below zero", f"=MIN({nm}!${mcol(1)}${R['neg1']}:${mcol(MONTHS)}${R['neg1']})", F_NONE),
    ("runway0", "Months the pre-seed covers with no revenue", f"=MATCH({IN('safe')},{nm}!${mcol(1)}${R['cumcost']}:${mcol(MONTHS)}${R['cumcost']},1)", F_INT),
]
ur = 3
UER = {}
for item in UE:  # first pass: the row of each line
    if item[1] is None:
        ur += 2
    else:
        UER[item[0]] = ur
        ur += 1
ur = 3
for item in UE:
    if item[1] is None:
        ur += 1
        for col in (1, 2):
            wu.cell(row=ur, column=col).border = BOTTOMLINE
        wu.cell(row=ur, column=1, value=item[0]).font = font(bold=True)
        ur += 1
        continue
    key, text, fn, fmt = item
    bold = key in ("u_con",)
    wu.cell(row=ur, column=1, value=text).font = font(bold=bold)
    for k2, r2 in UER.items():
        fn = fn.replace("{" + k2 + "}", f"$B${r2}")
    c = wu.cell(row=ur, column=2, value=fn)
    c.number_format = fmt
    c.font = font(bold=bold)
    if key == "u_con":
        c.border = TOPLINE
    ur += 1

# ---------------------------------------------------------------- Sensitivities
# Saved values: the three cases by year (scenarios.json), then one input at a time and the downside cases on the
# base case (sensitivities.json). Money is stored in dollars and shown in A$000.
if SC and os.path.exists(SENS_FILE):
    SD = json.load(open(SENS_FILE))
    wsn = wb.create_sheet("Sensitivities")
    setw(wsn, {"A": 50, "B": 54, "C": 15, "D": 16, "E": 15, "F": 16, "G": 21, "H": 19})
    wsn.cell(row=1, column=1, value="Scenarios and sensitivities").font = font(bold=True, size=14)
    wsn.cell(row=2, column=1, value="Saved when the workbook was built. A$000 unless stated.").font = font()
    rr = 4

    def heads(names):
        global rr
        for k, h in enumerate(names, 1):
            c = wsn.cell(row=rr, column=k, value=h)
            c.font = font(bold=True)
            c.border = BOTTOMLINE
            if k > 2:
                c.alignment = Alignment(horizontal="right")
        rr += 1

    heads(["Cases by year", "Case"] + YEAR_HEADS)
    for text, key, fmt in (("Revenue", "rev", F_K), ("EBITDA", "ebitda", F_K), ("Closing cash", "cash", F_K), ("ARR", "arr", F_K), ("Lenders", "lenders", F_CNT), ("Loans on IRIS", "loans", F_CNT)):
        for j, (case, _, name) in enumerate(CASES):
            wsn.cell(row=rr, column=1, value=text if j == 0 else None).font = font()
            wsn.cell(row=rr, column=2, value=name).font = font()
            for yy in range(YEARS):
                v = SC[case][key][yy]
                c = wsn.cell(row=rr, column=3 + yy, value=(round(v) if fmt == F_K else v))
                c.number_format = fmt
                c.font = font()
            rr += 1
    rr += 1
    heads(["Cash by case", "Case", "Lowest cash", "Below zero in"])
    for j, (case, _, name) in enumerate(CASES):
        wsn.cell(row=rr, column=1, value="With the seed" if j == 0 else None).font = font()
        wsn.cell(row=rr, column=2, value=name).font = font()
        c = wsn.cell(row=rr, column=3, value=round(SC[case]["low_cash"]))
        c.number_format = F_K
        c.font = font()
        neg = SC[case].get("neg_month", 99)
        c = wsn.cell(row=rr, column=4, value=("None" if neg is None or neg >= 99 else f"Month {int(neg)}"))
        c.font = font()
        c.alignment = Alignment(horizontal="right")
        rr += 1
    rr += 1
    b = SD["base"]

    def block(title, vals):
        global rr
        heads([title, "Changed to", "Year 5 revenue", "Change from base", "Year 5 EBITDA", "Change from base", "Lowest cash, with seed", "Cash below zero in"])
        last = None
        for grp, chg, v, is_base in vals:
            wsn.cell(row=rr, column=1, value=grp if grp != last else None).font = font(bold=is_base)
            last = grp
            wsn.cell(row=rr, column=2, value=chg).font = font()
            for col, key, rel in ((3, "rev5", False), (4, "rev5", True), (5, "ebitda5", False), (6, "ebitda5", True), (7, "low_cash", False)):
                val = (v[key] - b[key]) if rel else v[key]
                c = wsn.cell(row=rr, column=col, value=(None if rel and is_base else round(val)))
                c.number_format = F_K
                c.font = font()
            neg = v.get("neg_month", 99)
            c = wsn.cell(row=rr, column=8, value=("None" if neg is None or neg >= 99 else f"Month {int(neg)}"))
            c.font = font()
            c.alignment = Alignment(horizontal="right")
            rr += 1
        rr += 1

    base_row = [("Base case", "", b, True)]
    block("One input changed (base case)", base_row + [(v["group"], v["change"], v, False) for v in SD["variants"] if v.get("kind", "one") == "one"])
    block("Downside cases (base case)", base_row + [(v["group"], v["change"], v, False) for v in SD["variants"] if v.get("kind") == "down"])

from openpyxl.worksheet.properties import PageSetupProperties
for sheet in wb.worksheets:
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
    sheet.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
ws.page_setup.fitToHeight = 1  # the Summary prints on a single page
wu.page_setup.fitToHeight = 1
ORDER = ["Summary", "Inputs", "Model", "Unit economics", "Market", "Sensitivities"]
wb._sheets = [wb[n] for n in ORDER if n in wb.sheetnames] + [s for s in wb.worksheets if s.title not in ORDER]
wb.active = 0
wb.properties.title = "IRIS five-year model"
wb.properties.subject = "Market, revenue, cost and cash model: five years, three cases"
wb.properties.creator = "IRIS Intelligence Pty Ltd"
wb.properties.lastModifiedBy = "IRIS Intelligence Pty Ltd"
wb.save(OUT)
print("saved", OUT)
