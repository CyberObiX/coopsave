"""Command-line interface for CoopSave.

Usage:
    python cli.py --example
    python cli.py --summary
    python cli.py --member "Adaeze Okafor"
    python cli.py --rotation
    python cli.py --audit
    python cli.py --ledger
    python cli.py --interactive
    python cli.py --example --json

Run without arguments to be prompted interactively.

All group data is fictional DEMO data. This tool is a local demo
ledger only: no real money, no bank integration, no legal standing.
"""

from __future__ import annotations

import argparse
import json
import sys

from checker import (
    GROUP_NAME,
    audit_ledger,
    cycle_status,
    cycles_completed,
    format_naira,
    group_summary,
    member_names,
    member_statement,
    rotation_schedule,
)


def _print_summary() -> None:
    summary = group_summary()
    print(f"\n{summary.group_name} — group summary (DEMO data)")
    print("=" * 64)
    print(f"Members: {summary.member_count} | Contribution per member "
          f"per cycle: {format_naira(summary.contribution_per_member)}")
    print(f"Pot per cycle: {format_naira(summary.pot_per_cycle)} | "
          f"Cycles completed: {summary.cycles_completed}")
    print(f"Total contributed (recorded): "
          f"{format_naira(summary.total_contributed)}")
    print(f"Total paid out (recorded): "
          f"{format_naira(summary.total_paid_out)}")
    print(f"Net (contributed - paid out): {format_naira(summary.net)}")
    if summary.net < 0:
        print("  The group has paid out more than it collected — "
              "see the audit report.")
    print(f"Missing contributions: {summary.missing_contributions} "
          f"({format_naira(summary.missing_amount)} never recorded)")
    print(f"Audit flags: {summary.flag_count}")
    print("\nMembers:")
    for name in member_names():
        statement = member_statement(name)
        print(f"  [{statement.status}] {name} — contributed "
              f"{format_naira(statement.contributed)}, received "
              f"{format_naira(statement.received)}, balance "
              f"{format_naira(statement.balance)}")


def _print_member(name: str) -> None:
    statement = member_statement(name)
    print(f"\nMember statement — {statement.member} (DEMO data)")
    print("=" * 64)
    print(f"Contributed (recorded): {format_naira(statement.contributed)}")
    print(f"Received (recorded): {format_naira(statement.received)}")
    print(f"Balance (contributed - received): "
          f"{format_naira(statement.balance)}")
    print(f"Status: {statement.status}")
    print(f"Cycles paid: {', '.join(str(c) for c in statement.cycles_paid)}")
    if statement.cycles_owing:
        print(f"Cycles owing: "
              f"{', '.join(str(c) for c in statement.cycles_owing)}")
    else:
        print("Cycles owing: none")
    if statement.payout_cycles:
        print(f"Received the pot in cycle(s): "
              f"{', '.join(str(c) for c in statement.payout_cycles)}")
    else:
        print("Received the pot in cycle(s): none yet — turn still to come")
    if statement.flags:
        print("\nFlags for this member:")
        for flag in statement.flags:
            print(f"  [{flag.flag_type}] {flag.detail}")
    else:
        print("\nNo audit flags for this member.")


def _print_rotation() -> None:
    print(f"\n{GROUP_NAME} — payout rotation (DEMO data)")
    print("=" * 64)
    print("One member takes the whole pot each cycle, in this order. "
          "Each member gets the pot exactly once.")
    for slot in rotation_schedule():
        print(f"  Cycle {slot.cycle}: {slot.recipient} — "
              f"{format_naira(slot.pot)} on {slot.payout_date} "
              f"[{slot.status}]")
    print("\nCycle-by-cycle record:")
    for cycle in cycles_completed():
        status = cycle_status(cycle)
        recipients = ", ".join(status.recipients) or "nobody"
        print(f"  Cycle {cycle}: collected "
              f"{format_naira(status.collected)} of "
              f"{format_naira(status.expected)} expected; paid out "
              f"{format_naira(status.paid_out)} to {recipients}; "
              f"owing: {', '.join(status.owing) or 'nobody'}")


def _print_audit() -> None:
    report = audit_ledger()
    print(f"\n{GROUP_NAME} — audit report (DEMO data)")
    print("=" * 64)
    print(f"Checked {report.entries_checked} ledger entries across "
          f"{report.cycles_checked} cycles. Pot per cycle: "
          f"{format_naira(report.pot_per_cycle)}.")
    print(f"Total contributed (recorded): "
          f"{format_naira(report.total_contributed)} | Total paid out "
          f"(recorded): {format_naira(report.total_paid_out)}")
    if report.clean:
        print("\nNo discrepancies found — the ledger balances.")
    else:
        print(f"\n{len(report.flags)} discrepancy flag(s):")
        for number, flag in enumerate(report.flags, 1):
            cycle = f"cycle {flag.cycle}" if flag.cycle else "no cycle"
            print(f"\n  {number}. [{flag.flag_type}] ({cycle})")
            print(f"     {flag.detail}")
    print("\nWhat to do:")
    print("  - A missing contribution should be paid, or the group "
          "should agree in writing how it is handled.")
    print("  - A duplicate entry should be struck from the ledger, "
          "with the correction itself recorded as a new entry.")
    print("  - A payout that does not match the pot, and a member "
          "paid twice, need the treasurer to explain the difference "
          "and the group to agree the fix — before the next cycle.")
    print("  - This is DEMO data: the flags above are fictional "
          "examples, not findings about any real group or person.")


def _print_ledger() -> None:
    from checker import DEMO_LEDGER

    print(f"\n{GROUP_NAME} — full ledger (DEMO data)")
    print("=" * 64)
    print("Every contribution and payout, timestamped, in entry order.")
    for entry in DEMO_LEDGER:
        print(f"  {entry.entry_id} | {entry.timestamp} | cycle "
              f"{entry.cycle} | {entry.kind:<12} | {entry.member} | "
              f"{format_naira(entry.amount)}"
              + (f" — {entry.note}" if entry.note else ""))


def _summary_json() -> dict:
    summary = group_summary()
    report = audit_ledger()
    return {
        "group": summary.group_name,
        "demo": True,
        "currency": "NGN",
        "member_count": summary.member_count,
        "contribution_per_member": summary.contribution_per_member,
        "pot_per_cycle": summary.pot_per_cycle,
        "cycles_completed": summary.cycles_completed,
        "total_contributed": summary.total_contributed,
        "total_paid_out": summary.total_paid_out,
        "net": summary.net,
        "missing_contributions": summary.missing_contributions,
        "missing_amount": summary.missing_amount,
        "flag_count": summary.flag_count,
        "members": [
            {
                "name": name,
                "contributed": member_statement(name).contributed,
                "received": member_statement(name).received,
                "balance": member_statement(name).balance,
                "status": member_statement(name).status,
                "cycles_paid": member_statement(name).cycles_paid,
                "cycles_owing": member_statement(name).cycles_owing,
                "payout_cycles": member_statement(name).payout_cycles,
                "demo": True,
            }
            for name in member_names()
        ],
        "rotation": [
            {
                "cycle": slot.cycle,
                "recipient": slot.recipient,
                "pot": slot.pot,
                "payout_date": slot.payout_date,
                "status": slot.status,
                "demo": True,
            }
            for slot in rotation_schedule()
        ],
        "flags": [
            {
                "type": flag.flag_type,
                "cycle": flag.cycle,
                "member": flag.member,
                "detail": flag.detail,
                "demo": True,
            }
            for flag in report.flags
        ],
    }


def _member_json(name: str) -> dict:
    statement = member_statement(name)
    return {
        "member": statement.member,
        "demo": True,
        "currency": "NGN",
        "contributed": statement.contributed,
        "received": statement.received,
        "balance": statement.balance,
        "status": statement.status,
        "cycles_paid": statement.cycles_paid,
        "cycles_owing": statement.cycles_owing,
        "payout_cycles": statement.payout_cycles,
        "flags": [
            {
                "type": flag.flag_type,
                "cycle": flag.cycle,
                "detail": flag.detail,
                "demo": True,
            }
            for flag in statement.flags
        ],
    }


def _ask(prompt: str) -> str:
    return input(prompt).strip()


def _interactive() -> None:
    print(f"{GROUP_NAME} (DEMO data — fictional group, demo naira "
          f"figures only)\n")
    while True:
        print("  1. Group summary")
        print("  2. Member statement")
        print("  3. Rotation calendar")
        print("  4. Audit report")
        print("  5. Full ledger")
        print("  0. Quit")
        choice = _ask("Choose 0–5: ")
        if choice == "0":
            print("Goodbye.")
            return
        if choice == "1":
            _print_summary()
        elif choice == "2":
            print("\nMembers:")
            for number, name in enumerate(member_names(), 1):
                print(f"  {number}. {name}")
            pick = _ask("Choose a member by number or name: ")
            try:
                index = int(pick)
                name = member_names()[index - 1]
            except (ValueError, IndexError):
                name = pick
            try:
                _print_member(name)
            except ValueError as exc:
                print(f"Error: {exc}")
        elif choice == "3":
            _print_rotation()
        elif choice == "4":
            _print_audit()
        elif choice == "5":
            _print_ledger()
        else:
            print(f"Unknown choice: {choice!r} — pick 0–5.")
        print()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="CoopSave — a transparent ledger for a cooperative "
                    "savings (ajo/esusu) group. Fictional DEMO data only."
    )
    parser.add_argument("--example", action="store_true",
                        help="Print the built-in DEMO group summary and "
                             "audit report")
    parser.add_argument("--summary", action="store_true",
                        help="Print the group summary")
    parser.add_argument("--member", metavar="NAME",
                        help="Print one member's statement (name with or "
                             "without the (DEMO) suffix)")
    parser.add_argument("--rotation", action="store_true",
                        help="Print the payout rotation calendar")
    parser.add_argument("--audit", action="store_true",
                        help="Print the audit report with discrepancy flags")
    parser.add_argument("--ledger", action="store_true",
                        help="Print the full timestamped ledger")
    parser.add_argument("--interactive", action="store_true",
                        help="Browse the group interactively")
    parser.add_argument("--json", action="store_true",
                        help="Print the result as JSON")
    args = parser.parse_args(argv)

    try:
        if args.example:
            if args.json:
                print(json.dumps(_summary_json(), indent=2))
            else:
                _print_summary()
                _print_audit()
        elif args.member:
            if args.json:
                print(json.dumps(_member_json(args.member), indent=2))
            else:
                _print_member(args.member)
        elif args.summary:
            if args.json:
                print(json.dumps(_summary_json(), indent=2))
            else:
                _print_summary()
        elif args.rotation:
            _print_rotation()
        elif args.audit:
            _print_audit()
        elif args.ledger:
            _print_ledger()
        elif args.interactive or len(sys.argv) == 1:
            _interactive()
        else:
            _print_summary()
    except ValueError as exc:
        print(f"Error: {exc}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
