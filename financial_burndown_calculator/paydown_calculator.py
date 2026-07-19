import csv
import dataclasses
from typing import List, Tuple, Dict, Any


@dataclasses.dataclass
class Debt:
    account_name: str
    monthly_payment: float
    balance: float
    apr_percentage: float


def load_debts(file_path: str) -> List[Debt]:
    with open(file_path, newline="") as csvfile:
        return [
            Debt(
                account_name=row["account_name"],
                monthly_payment=float(row["monthly_payment"]),
                balance=float(row["balance"]),
                apr_percentage=float(row["apr_percentage"]),
            )
            for row in csv.DictReader(csvfile)
        ]


def optimize_payoff(
    debts: List[Debt], extra_cash: float, output_csv: str = "burndown.csv"
) -> Tuple[int, List[Tuple[str, int]]]:
    # Initialize Avalanche parameters
    debts.sort(key=lambda x: x.apr_percentage, reverse=True)

    # L1 Mitigation: Static reference for CSV column integrity
    account_names = [debt.account_name for debt in debts]
    history: List[Dict[str, Any]] = []
    paid_off_debts = []
    months = 0

    def record_state() -> None:
        """Serializes current memory state into a static dictionary for CSV rows."""
        state = {"Month": months}
        total = 0.0
        active_balances = {d.account_name: d.balance for d in debts}

        for name in account_names:
            bal = active_balances.get(name, 0.0)
            state[name] = int(round(bal, 2))
            total += bal

        state["Total_Debt"] = int(round(total, 2))
        history.append(state)

    # Capture Month 0 baseline before execution
    record_state()

    while debts:
        months += 1

        # Phase 1: Accrue monthly interest
        for debt in debts:
            debt.balance += debt.balance * (debt.apr_percentage / 1200.0)

        available_cash = extra_cash

        # Phase 2: Satisfy baseline monthly minimums across all accounts
        for debt in debts:
            payment = min(debt.monthly_payment, debt.balance)
            debt.balance -= payment

        # Phase 3: Allocate excess liquidity to highest APR (Avalanche)
        for debt in debts:
            if available_cash <= 0:
                break
            if debt.balance > 0:
                overpayment = min(available_cash, debt.balance)
                debt.balance -= overpayment
                available_cash -= overpayment

        # Phase 4: State management and cleanup
        remaining_debts = []
        for debt in debts:
            if debt.balance <= 0.01:  # Accounting for floating-point artifacts
                extra_cash += debt.monthly_payment
                paid_off_debts.append((debt.account_name, months))
            else:
                remaining_debts.append(debt)

        debts = remaining_debts

        # Capture End-of-Month state
        record_state()

    # I/O Execution: Write strictly mapped history to CSV
    with open(output_csv, "w", newline="") as f:
        fieldnames = ["Month"] + account_names + ["Total_Debt"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(history)

    return months, paid_off_debts


if __name__ == "__main__":
    # Example execution
    # Ensure 'debts.csv' exists in the runtime directory
    try:
        debts = load_debts("debts.csv")
        total_months, schedule = optimize_payoff(
            debts, 4000.0, output_csv="burndown.csv"
        )
        print(f"Total months to payoff: {total_months}")
        print("Payoff schedule:")
        for account, month in schedule:
            print(f"  {account}: {month} months")
        print("Exported burn down data to 'burndown.csv'.")
    except FileNotFoundError:
        print("System error: 'debts.csv' not found. Terminating.")
