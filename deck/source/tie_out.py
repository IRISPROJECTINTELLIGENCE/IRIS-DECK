"""Tie every model-derived figure on slides 11 and 13, and on A5, A6 and A11 (downside cases), to the workbook.
Usage: python3 -I tie_out.py <workbook.xlsx> <slides dir>"""
import sys, re, html, openpyxl
from decimal import Decimal, ROUND_HALF_UP
wbp, sd = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(wbp, data_only=True)
S, M, I, U, SN = wb["Summary"], wb["Market"], wb["Inputs"], wb["Unit economics"], wb["Sensitivities"]
def rnd(x, nd=0):
    return Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
def srow(label, sheet=S, col=1):
    for r in range(1, sheet.max_row + 1):
        v = sheet.cell(row=r, column=col).value
        if isinstance(v, str) and v.startswith(label): return r
    raise KeyError(label)
def sv(label):  # five years of a Summary line (the workbook is saved on the base case)
    r = srow(label)
    return [S.cell(row=r, column=2 + i).value for i in range(5)]
def scen(metric, case):  # five years of a saved case line on the Sensitivities sheet
    r0 = srow(metric, SN, 1)
    for r in range(r0, r0 + 3):
        if SN.cell(row=r, column=2).value == case: return [SN.cell(row=r, column=3 + i).value for i in range(5)]
    raise KeyError((metric, case))
def cash_case(case):  # lowest cash and the month it falls below zero, for a saved case
    r0 = srow("With the seed", SN, 1)
    for r in range(r0, r0 + 3):
        if SN.cell(row=r, column=2).value == case: return SN.cell(row=r, column=3).value, SN.cell(row=r, column=4).value
    raise KeyError(case)
def uofv(label):  # a use-of-funds line in section 9 of the Inputs sheet (Base column)
    for r in range(srow("9. Use of funds", I), I.max_row + 1):
        v = I.cell(row=r, column=1).value
        if isinstance(v, str) and v.startswith(label): return I.cell(row=r, column=3).value
    raise KeyError(label)
def mv(label): return M.cell(row=srow(label, M), column=2).value
def iv(label, col=3): return I.cell(row=srow(label, I), column=col).value  # column 3 is Base
def ue(label): return U.cell(row=srow(label, U), column=2).value
def text(name):
    s = open(f"{sd}/{name}.html").read(); body, _, aside = s.partition("<aside>")
    f = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
    return f(body), f(aside)
def k(x): return f"{int(rnd(x/1000)):,}"
def sgn(x): return ("+" if x > 0 else "−") + f"{abs(int(rnd(x/1000))):,}"
def m1(x): return f"${rnd(x/1e6,1)}M"
def m2(x):
    v = rnd(x/1e6, 2 if abs(x) < 1e6 else 1); return ("−" if x < 0 else "") + f"${abs(v)}M"
checks = []; figs = 0
def chk(where, label, shown, hay):
    global figs
    ok = shown in hay; checks.append((ok, where, label, shown)); figs += len(re.findall(r"\d[\d,.]*", shown))
ec, ecn = text("economics"); ra, ran = text("raise"); a5, a5n = text("apx-sizing"); a6, a6n = text("apx-model")
rev_f, rev_b, rev_a, rev = sv("IRIS for Lenders"), sv("IRIS for Builders"), sv("Assessments"), sv("Revenue")
ppl, plat, go, cont, cost, op = sv("People"), sv("Platform, cloud and security"), sv("Sales, legal"), sv("Contingency"), sv("Total costs"), sv("EBITDA")
len_, fac, bld, jobs, team = sv("Lenders"), sv("Loans on IRIS"), sv("Paying builders"), sv("Paid builder jobs"), sv("Headcount")
# slide 11 table
chk("11", "lenders row", " ".join(k(x) for x in rev_f), ec)
chk("11", "builders row", " ".join(k(x) for x in rev_b), ec)
chk("11", "assessments row", "– – " + " ".join(k(x) for x in rev_a[2:]), ec)
chk("11", "revenue row", "Revenue " + " ".join(k(x) for x in rev), ec)
chk("11", "people row", "People " + " ".join(k(x) for x in ppl), ec)
chk("11", "platform row", " ".join(k(x) for x in plat), ec)
chk("11", "sales row", " ".join(k(x) for x in go), ec)
chk("11", "total costs row", "with contingency " + " ".join(k(x) for x in cost), ec)
chk("11", "EBITDA row", " ".join(sgn(x) for x in op), ec)
for y in range(5):
    assert abs(ppl[y] + plat[y] + go[y] + cont[y] - cost[y]) < 1, "cost rows do not sum"
    assert abs(rev_f[y] + rev_b[y] + rev_a[y] - rev[y]) < 1 and abs(rev[y] - cost[y] - op[y]) < 1
checks.append((True, "11", "cost rows + contingency = total; revenue lines = revenue; revenue − costs = EBITDA (5 years)", "arithmetic")); figs += 0
# slide 11 tiles and footer (D-54: SAM is the jobs with a construction facility; tiers nest)
tam, sam, som = mv("Total market (TAM)"), mv("Serviceable market (SAM)"), mv("Obtainable market (SOM)")
qm, live_n, live_dev, live_oth = mv("First market: Queensland"), mv("Live jobs of $10M or more, Australia"), mv("of which carry a construction loan"), mv("of which have no construction loan")
chk("11", "TAM", f"TAM: {int(round(live_n,-1)):,} live jobs over $10M ${int(rnd(tam))}M", ec)
chk("11", "SAM", f"SAM: {int(round(live_dev)):,} with a lender facility ${int(rnd(sam))}M", ec)
chk("11", "SOM", f"SOM: month-60 run rate, {int(rnd(som/sam*100))}% of SAM ${rnd(som,1)}M", ec); assert sam < tam and som < sam
chk("11", "Queensland first market", f"Queensland, the first market ${int(rnd(qm))}M", ec)
fa = [iv("Average size of the loans using IRIS", c) for c in (3, 4, 5)]
chk("11", "lender price", f"Lenders: 15 bps of an ${int(rnd(fa[0]))}M loan ${int(ue('Fee per loan')/1000)}K a year", ec)
chk("11", "builder price", f"Builders: per live job ${int(iv('IRIS for Builders: subscription per live job')):,} a month", ec)
chk("11", "assessment price", f"Assessments: per engagement ${int(iv('Assessment fee')/1000)}K", ec)
chk("11", "new loans per lender", f"New loans per lender {iv('New loans per lender, a month')} a month", ec)
chk("11", "book re-signed", f"Existing loans re-signed {int(iv('Existing loans re-signed per lender'))} per lender", ec)
chk("11", "term", f"Loan term {int(iv('Loan term on IRIS'))} months", ec)
cap = int(iv('Team cap'))
chk("11", "team cap", f"Team size {cap}", ec)
assert ue("Largest team in any month") <= cap and max(team) <= cap, "the team must stay within its cap"
chk("11", "lenders at year end", "Lenders (a company target) " + " ".join(str(int(rnd(x))) for x in len_), ec)
chk("11", "loans at year end", "Loans under IRIS " + " ".join(str(int(rnd(x))) for x in fac), ec)
chk("11", "builder jobs at year end", "Builder jobs " + " ".join(str(int(rnd(x))) for x in jobs), ec)
chk("11", "team at year end", "Team " + " ".join(str(int(rnd(x))) for x in team), ec)
chk("11", "upside and conservative", f"Upside ${int(rnd(scen('Revenue','Upside')[4]/1e6))}M and conservative ${rnd(scen('Revenue','Conservative')[4]/1e6,1)}M in Year 5", ec)
assert min(min(scen("Closing cash", c)) for c in ("Base", "Upside", "Conservative")) > 0 and scen("Revenue", "Base") == [round(x) for x in rev]
assert ue("First month cash is below zero") == 99 and cash_case("Conservative")[1] == "None" and cash_case("Base")[1] == "None"
checks.append((True, "11", "cash positive with the seed in all three cases (year ends; base and conservative month by month)", "check"))
# slide 11 notes
arr49, arr60 = ue("ARR at month 49"), ue("ARR at month 60")
chk("11 notes", "Year 1 costs", f"Year 1 costs (${k(cost[0])}K)", ecn)
chk("11 notes", "facility basis", f"average ${int(rnd(fa[0]))}M across the whole debt stack (senior alone or senior with mezzanine), entered directly by case", ecn)
chk("11 notes", "fee per facility", f"${int(ue('Fee per loan')):,} a year at 15 bps", ecn)
chk("11 notes", "tiers", f"TAM ${rnd(tam,1)}M: {int(round(live_dev)):,} jobs", ecn); chk("11 notes", "SAM", f"SAM ${rnd(sam,1)}M", ecn)
chk("11 notes", "SOM shares", f"{int(rnd(som/sam*100))}% of SAM and {int(rnd(som/tam*100))}% of TAM", ecn)
chk("11 notes", "facility value", f"${rnd(mv('Value of loans using IRIS'),1)}bn, {int(rnd(mv('Value of loans using IRIS')/mv('Value of all construction loans')*100))}% of the ${int(rnd(mv('Value of all construction loans')))}bn", ecn)
chk("11 notes", "Queensland", f"first market at ${rnd(qm,1)}M", ecn)
chk("11 notes", "run rate bridge", f"run rate is {m1(arr49)} at month 49 and {m1(arr60)} at month 60", ecn)
chk("11 notes", "margins", f"Contribution per facility is {int(rnd(ue('Contribution margin')*100))}% and Year 5 EBITDA {int(rnd(ue('Year 5 EBITDA margin')*100))}%", ecn)
# slide 13 notes and runway
chk("13 notes", "Year 1 costs and revenue", f"${k(cost[0])}K against $650K of spend lines here; Year 1 revenue of ${k(rev[0])}K", ran)
uof = [("Enterprise product build", "$320K"), ("Founder salaries", "$224K"), ("Security audit, cloud and models", "$46K"), ("Sales, marketing and customer success", "$20K"), ("Legal, accounting and IP", "$20K"), ("Contingency and insurance", "$20K"), ("Runway reserve to the seed", "$100K")]
for lab, shown in uof:
    v = uofv(lab)
    chk("13", f"use of funds: {lab}", f"{lab if lab!='Founder salaries' else 'Founder salaries, full-time, with super'} {shown}", ra); assert f"${int(v/1000)}K" == shown
RW = int(ue("Months the pre-seed covers"))
low = ue("Lowest cash balance")
def sens(change):
    r = srow(change, SN, 2)
    neg = SN.cell(row=r, column=8).value
    return dict(rev5=SN.cell(row=r, column=3).value, e5=SN.cell(row=r, column=5).value, low=SN.cell(row=r, column=7).value, neg=neg)
s21 = sens("At month 21")
comb0 = sens("Lenders twelve months later and a $1.5M seed")
need_by = int(comb0["neg"].split()[1]) - 1  # D-59: on plan the round alone stays positive; the seed date comes from the lenders-late case
nos0 = sens("No seed")
assert nos0["neg"].lower() == "none", "on plan cash should stay positive without the seed"
chk("13", "runway line", f"The round covers {RW} months of costs before any revenue. On plan, cash stays positive without the seed; if lenders are a year late, the seed must land by month {need_by} (A11).", ra)
chk("13 notes", "runway notes", f"covers {RW} months of the plan’s costs; with the plan’s revenue cash stays above ${int(rnd(low/1000))}K", ran)
# A5
a5r = lambda key: mv(key)
chk("A5", "apartment work", f"${rnd(mv('Apartment work a year'),1)}bn", a5)
chk("A5", "commercial work", f"${rnd(mv('Commercial and industrial work a year'),1)}bn", a5)
chk("A5", "value under construction", f"${int(rnd(mv('All work under construction, Australia')))}bn", a5)
chk("A5", "with a facility", f"${int(rnd(mv('Work under construction with a construction loan')))}bn", a5)
chk("A5", "live jobs", f"{int(round(live_n)):,} {int(round(live_dev)):,} with a facility; {int(round(live_oth))} without", a5)
chk("A5", "TAM formula", f"{int(round(live_dev)):,} × ${int(mv('Loan fee a year on an average market loan')/1000)}K + {int(round(live_oth))} × ${int(mv('Builder subscription a year, per job')/1000)}K + ${rnd(mv('Assessment fees a year, Australia'),1)}M", a5)
chk("A5", "tiers", f"${int(rnd(tam))}M", a5); chk("A5", "SAM", f"${int(rnd(sam))}M", a5); chk("A5", "SOM", f"${rnd(som,1)}M", a5)
chk("A5", "SOM build", f"{int(rnd(fac[4]))} × ${int(ue('Fee per loan')/1000)}K + {int(rnd(jobs[4]))} × $42K", a5)
chk("A5", "three sizes", f"The average facility is ${int(rnd(iv('Average construction loan, market')))}M (1.2 times); IRIS targets ${int(rnd(fa[0]))}M facilities", a5)
chk("A5 notes", "TAM", f"TAM = {int(round(live_dev)):,} × $72,000 + {int(round(live_oth))} × $42,000 + $4.9M = ${rnd(tam,1)}M", a5n)
chk("A5 notes", "SAM", f"= ${rnd(sam,1)}M (D-54)", a5n)
chk("A5 notes", "Queensland", f"{int(round(mv('Live jobs of $10M or more, Queensland')))} live jobs and ${rnd(qm,1)}M", a5n)
chk("A5 notes", "SOM shares", f"${rnd(som,1)}M, {int(rnd(som/sam*100))}% of SAM and {int(rnd(som/tam*100))}% of TAM", a5n)
chk("A5 notes", "checks", f"the {int(round(mv('Jobs using IRIS')))} jobs under IRIS at month 60 are {int(rnd(mv('as a share of all live jobs')*100))}% of live jobs", a5n)
# A6
chk("A6", "lenders Y1/Y3/Y5", " · ".join(str(int(rnd(len_[i]))) for i in (0, 2, 4)), a6)
chk("A6", "fee", f"${int(ue('Fee per loan')/1000)}K 15 bps on ${int(rnd(fa[0]))}M", a6)
chk("A6", "contribution", f"{int(rnd(ue('Contribution margin')*100))}% Fee less analyst", a6)
cj, cl, cf = ue("Costs that scale with jobs"), ue("Costs that scale with lenders"), ue("Fixed costs")
chk("A6", "EBITDA margin", f"{int(rnd(ue('Year 5 EBITDA margin')*100))}% Job costs {m1(cj)}; lender staff {m1(cl)}; fixed {m1(cf)}", a6)
chk("A6", "revenue and run rate", f"{m2(rev[4])} Months 49 to 60. Month 60 × 12 is the {m1(arr60)} run rate", a6)
chk("A6", "each $10M of facility", f"Each $10M of facility is about ${rnd(rev_f[4]/fa[0]*10/1e6,1)}M of Year 5 revenue", a6)
chk("A6 notes", "fees per mature lender", f"ach mature lender is about ${rnd(ue('Fees a year per lender')/1e6,1)}M a year of fees (about {int(rnd(ue('Loans per lender')))} facilities)", a6n)
chk("A6 notes", "unit economics", f"costs about ${int(rnd(-ue('less deployment analyst')/100))*100:,} a job", a6n)
chk("A6 notes", "contribution", f"contribution ${int(rnd(ue('Contribution per loan')/100))*100:,}, {int(rnd(ue('Contribution margin')*100))}%", a6n)
chk("A6 notes", "run rate", f"from {m1(rev[4]*0+ue('ARR at month 49')/12)} in month 49 to {m1(arr60/12)} in month 60", a6n)
chk("A6 notes", "run rates", f"{m1(arr49)} at month 49 and {m1(arr60)} at month 60", a6n)
chk("A6 notes", "revenue list", "revenue " + " / ".join(m2(x) for x in rev), a6n)
chk("A6 notes", "EBITDA list", "EBITDA " + " / ".join(m2(x) for x in op), a6n)
chk("A6 notes", "upside and conservative", f"upside ${int(rnd(scen('Revenue','Upside')[4]/1e6))}M and conservative ${rnd(scen('Revenue','Conservative')[4]/1e6,1)}M in Year 5", a6n)
def sens_in(group, change):
    r0 = srow(group, SN, 1)
    for r in range(r0, r0 + 3):
        if SN.cell(row=r, column=2).value == change:
            return dict(rev5=SN.cell(row=r, column=3).value, e5=SN.cell(row=r, column=5).value, low=SN.cell(row=r, column=7).value, neg=SN.cell(row=r, column=8).value)
    raise KeyError((group, change))
cap30 = sens_in("Team cap (base 20 people)", "30 people")
chk("A6 notes", "team cap lever", f"a team of 30 takes Year 5 EBITDA to {m1(cap30['e5'])}", a6n)
chk("A6 notes", "jobs per analyst", f"about {int(rnd(ue('Jobs and loans per deployment analyst')))} live jobs and loans each by month 60", a6n)
ret = sens("Each lender stops adding new loans after three years")
chk("A6 notes", "retention", f"Year 5 revenue would fall by {m1(rev[4]-ret['rev5'])}", a6n)
# A11 downside cases (Sensitivities sheet; page id apx-downside)
a15, a15n = text("apx-downside")
late, none_, nos, s15, comb = sens("Every lender twelve months later"), sens("No lender in five years"), sens("No seed"), sens("$1.5M"), sens("Lenders twelve months later and a $1.5M seed")
def m1s(x): return ("−" if x < 0 else "") + f"${abs(rnd(x/1e6,1))}M"
chk("A11", "base", f"Base case {m1(rev[4])} {m1(op[4])} Lowest ${int(rnd(low/1000))}K", a15)
chk("A11", "lenders late", f"Lenders twelve months later {m1s(late['rev5'])} {m1s(late['e5'])} Lowest ${int(rnd(late['low']/1000))}K", a15)
chk("A11", "no lender", f"No lender in five years {m1s(none_['rev5'])} {m1s(none_['e5'])} Hiring for lenders stops by {none_['neg'].lower()}", a15)
chk("A11", "retention", f"Each lender stops after three years {m1s(ret['rev5'])} {m1s(ret['e5'])} Lowest ${int(rnd(ret['low']/1000))}K", a15)
chk("A11", "seed at 21", f"Seed at month 21 {m1(rev[4])} {m1(op[4])} Lowest ${int(rnd(s21['low']/1000))}K", a15)
chk("A11", "seed 1.5", f"Seed of $1.5M {m1(rev[4])} {m1(op[4])} Lowest ${int(rnd(s15['low']/1000))}K", a15)
chk("A11", "no seed", f"No seed {m1(rev[4])} {m1(op[4])} Lowest ${int(rnd(nos['low']/1000))}K", a15)
chk("A11", "combined", f"{m1s(comb['rev5'])} {m1s(comb['e5'])} Below zero from {comb['neg'].lower()}", a15)
chk("A11", "seed needed by", f"If lenders are a year late, the seed needs to land by month {need_by}", a15)
bad = [c for c in checks if not c[0]]
for ok, where, label, shown in checks:
    print(("ok  " if ok else "FAIL"), f"{where:9s}", label, "|", shown[:110])
print(f"\n{len(checks)} checks, {figs} figures, {len(bad)} failed")
sys.exit(1 if bad else 0)
