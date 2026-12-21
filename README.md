# Stock Market Trading System

An offline, command-line paper-trading simulator written in Python for CO7095.
No real money, network or database.

## 1. Get the code

On GitHub choose **Code > Download ZIP** and extract it (Windows: right-click,
**Extract All**), or clone the repository. Open the folder that contains
`main.py`.

## 2. Import into PyCharm

1. **File > Open**, choose that folder and click **Trust Project**.
2. **Settings > Project > Python Interpreter**: add a virtual environment using
   Python 3.10 or later (tested with 3.12 and 3.13).
3. In the PyCharm terminal, install the testing tools (needs internet once):

   ```sh
   python -m pip install -r requirements.txt
   ```

Without PyCharm, create the environment in a terminal first:

| System | Commands |
|---|---|
| Windows | `py -m venv .venv` then `.venv\Scripts\activate` |
| macOS, Linux | `python3 -m venv .venv` then `source .venv/bin/activate` |

The application itself needs only the standard library.

## 3. Compile

```sh
python -m compileall -q main.py smts testing_support integration_tests mri5student Srd269051821 bss22student kirankumarlakku
```

No output means everything compiled.

## 4. Run

```sh
python main.py                    # interactive; saves to data/trading_state.json
python main.py --data demo.json   # a separate data file
python main.py --demo             # scripted example on a temporary file
```

Register, log in, then deposit virtual funds before trading. The market is open
Monday to Friday, 08:00-16:30 simulated time, starting Monday 09:00. Prices move
when you choose **14. Advance simulated time**. Fees are 0.10% with a £1 minimum.

## 5. Project layout

| Folder | Contents |
|---|---|
| `smts/` | The application |
| `mri5student/` | Mokshagna Reddy Inukollu: tests for `accounts.py`, `storage.py` |
| `Srd269051821/` | Sai Ram Devarasetty: tests for `market.py` |
| `bss22student/` | Bhanu Sai Salveru: tests for `orders.py` |
| `kirankumarlakku/` | Kiran Reddy Lakku: tests for `portfolio.py` |
| `integration_tests/` | Workflow and command-line tests |
| `testing_support/` | Shared test code: symbolic engine, condition and coverage measurement |

Each member package has `test/blackbox/` (equivalence partition, boundary value,
category partition, decision table, random) and `test/whitebox/` (statement,
branch, condition, basis path, symbolic execution, concolic testing).

## 6. Run all the tests

```sh
python -m pytest
```

## 7. Run each technique separately

Each command runs one technique for all four members. To run one member's
package, keep only that path.

### Black-box

**Equivalence partitioning**

```sh
python -m pytest -v mri5student/test/blackbox/equivalence_partition Srd269051821/test/blackbox/equivalence_partition bss22student/test/blackbox/equivalence_partition kirankumarlakku/test/blackbox/equivalence_partition
```

**Boundary value analysis**

```sh
python -m pytest -v mri5student/test/blackbox/boundary_value Srd269051821/test/blackbox/boundary_value bss22student/test/blackbox/boundary_value kirankumarlakku/test/blackbox/boundary_value
```

**Category partition**

```sh
python -m pytest -v mri5student/test/blackbox/category_partition Srd269051821/test/blackbox/category_partition bss22student/test/blackbox/category_partition kirankumarlakku/test/blackbox/category_partition
```

**Decision table**

```sh
python -m pytest -v mri5student/test/blackbox/decision_table Srd269051821/test/blackbox/decision_table bss22student/test/blackbox/decision_table kirankumarlakku/test/blackbox/decision_table
```

**Random-based**

```sh
python -m pytest -v mri5student/test/blackbox/random_based Srd269051821/test/blackbox/random_based bss22student/test/blackbox/random_based kirankumarlakku/test/blackbox/random_based
```

### White-box

**Statement coverage**

```sh
python -m pytest -v mri5student/test/whitebox/statement_coverage Srd269051821/test/whitebox/statement_coverage bss22student/test/whitebox/statement_coverage kirankumarlakku/test/whitebox/statement_coverage
```

**Branch coverage**

```sh
python -m pytest -v mri5student/test/whitebox/branch_coverage Srd269051821/test/whitebox/branch_coverage bss22student/test/whitebox/branch_coverage kirankumarlakku/test/whitebox/branch_coverage
```

**Condition coverage**

```sh
python -m pytest -v mri5student/test/whitebox/condition_coverage Srd269051821/test/whitebox/condition_coverage bss22student/test/whitebox/condition_coverage kirankumarlakku/test/whitebox/condition_coverage
```

**Basis path**

```sh
python -m pytest -v mri5student/test/whitebox/basis_path Srd269051821/test/whitebox/basis_path bss22student/test/whitebox/basis_path kirankumarlakku/test/whitebox/basis_path
```

**Symbolic execution**

```sh
python -m pytest -v mri5student/test/whitebox/symbolic_execution Srd269051821/test/whitebox/symbolic_execution bss22student/test/whitebox/symbolic_execution kirankumarlakku/test/whitebox/symbolic_execution
```

**Concolic testing**

```sh
python -m pytest -v mri5student/test/whitebox/concolic_testing Srd269051821/test/whitebox/concolic_testing bss22student/test/whitebox/concolic_testing kirankumarlakku/test/whitebox/concolic_testing
```

## 8. Coverage

```sh
python -m testing_support.run_coverage
```

This runs every technique of every member on its own and writes statement,
branch and condition coverage to `coverage_results/`. Open `summary.md` there.
