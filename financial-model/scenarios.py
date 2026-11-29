"""Run the model once for each scenario and save the results the workbook prints as values.

Run: python3 scenarios.py <recalc.py>   (writes scenarios.json beside this file)
build_model.py then prints the three cases on the Summary and Sensitivities sheets.
Re-run this, and sensitivities.py, whenever an input or formula changes.
"""
import json, os, subprocess, sys, tempfile
import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
RECALC = sys.argv[1]


def read(path):
    """The lines the workbook compares across cases, from a recalculated build."""
    wb = openpyxl.load_workbook(path, data_only=True)
    S, U = wb["Summary"], wb["Unit economics"]

    def row(ws, label):
        for i in range(1, ws.max_row + 1):
            v = ws.cell(row=i, column=1).value
            if isinstance(v, str) and v.startswith(label):
                return i
        raise KeyError(label)

    years = lambda label: [S.cell(row=row(S, label), column=c).value for c in range(2, 7)]
    one = lambda label: U.cell(row=row(U, label), column=2).value
    return {"rev": years("Revenue"), "ebitda": years("EBITDA"), "cash": years("Closing cash"), "arr": years("ARR"),
            "lenders": years("Lenders"), "loans": years("Loans on IRIS"),
            "low_cash": one("Lowest cash balance"), "neg_month": one("First month cash is below zero")}


def run(scenario, override=None):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "m.xlsx")
        env = dict(os.environ, IRIS_SCENARIO=str(scenario), IRIS_NO_SENS="1")
        if override:
            env["IRIS_OVERRIDE"] = json.dumps(override)
        subprocess.run([sys.executable, os.path.join(HERE, "build_model.py"), out], check=True, env=env, capture_output=True)
        r = subprocess.run([sys.executable, RECALC, out, "120"], capture_output=True, text=True)
        assert '"errors_found"' not in r.stdout and '"success"' in r.stdout, r.stdout
        return read(out)


if __name__ == "__main__":
    results = {case: run(n) for n, case in ((1, "base"), (2, "up"), (3, "cons"))}
    json.dump(results, open(os.path.join(HERE, "scenarios.json"), "w"), indent=1)
    for case, v in results.items():
        print(case, [round(x) for x in v["rev"]], round(v["low_cash"]), v["neg_month"])
