"""Tests for CoopSave."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from checker import (  # noqa: E402
    CONTRIBUTION_AMOUNT,
    DEMO_LEDGER,
    DEMO_MEMBERS,
    DEMO_ROTATION,
    GROUP_NAME,
    LedgerEntry,
    Member,
    audit_ledger,
    cycle_status,
    cycles_completed,
    format_naira,
    group_summary,
    member_names,
    member_statement,
    pot_size,
    rotation_schedule,
)

HERE = Path(__file__).parent.parent

EXPECTED_NAMES = [
    "Adaeze Okafor (DEMO)",
    "Musa Abdullahi (DEMO)",
    "Funke Adeyemi (DEMO)",
    "Chidi Nwosu (DEMO)",
    "Emeka Okonkwo (DEMO)",
    "Amina Bello (DEMO)",
    "Tunde Balogun (DEMO)",
    "Ngozi Eze (DEMO)",
    "Ibrahim Sani (DEMO)",
]


def clean_ledger():
    """A small two-member, two-cycle ledger with no discrepancies."""
    members = [Member("Test One (DEMO)"), Member("Test Two (DEMO)")]
    entries = [
        LedgerEntry("X1-1", 1, "2026-01-05 09:00", "contribution",
                    "Test One (DEMO)", 10_000),
        LedgerEntry("X1-2", 1, "2026-01-05 09:01", "contribution",
                    "Test Two (DEMO)", 10_000),
        LedgerEntry("X1-3", 1, "2026-01-10 11:00", "payout",
                    "Test One (DEMO)", 20_000),
        LedgerEntry("X2-1", 2, "2026-02-05 09:00", "contribution",
                    "Test One (DEMO)", 10_000),
        LedgerEntry("X2-2", 2, "2026-02-05 09:01", "contribution",
                    "Test Two (DEMO)", 10_000),
        LedgerEntry("X2-3", 2, "2026-02-10 11:00", "payout",
                    "Test Two (DEMO)", 20_000),
    ]
    return members, entries


class TestDemoData(unittest.TestCase):
    def test_group_has_nine_members(self):
        self.assertEqual(len(DEMO_MEMBERS), 9)
        self.assertEqual(member_names(), EXPECTED_NAMES)

    def test_every_demo_member_is_labelled_demo(self):
        for member in DEMO_MEMBERS:
            with self.subTest(name=member.name):
                self.assertIn("(DEMO)", member.name)

    def test_group_name_is_labelled_demo(self):
        self.assertIn("(DEMO)", GROUP_NAME)

    def test_contribution_is_ten_thousand_naira(self):
        self.assertEqual(CONTRIBUTION_AMOUNT, 10_000)
        self.assertTrue(all(m.contribution == 10_000
                            for m in DEMO_MEMBERS))

    def test_pot_is_ninety_thousand_naira(self):
        self.assertEqual(pot_size(), 90_000)
        self.assertEqual(pot_size(9), 90_000)
        self.assertEqual(pot_size(2), 20_000)

    def test_ledger_has_forty_one_entries(self):
        self.assertEqual(len(DEMO_LEDGER), 41)

    def test_ledger_entries_are_timestamped(self):
        for entry in DEMO_LEDGER:
            with self.subTest(entry=entry.entry_id):
                self.assertTrue(entry.timestamp)
                self.assertIn(entry.kind, ("contribution", "payout"))
                self.assertGreater(entry.amount, 0)

    def test_ledger_covers_four_cycles(self):
        self.assertEqual(cycles_completed(), [1, 2, 3, 4])

    def test_format_naira(self):
        self.assertEqual(format_naira(90_000), "₦90,000")
        self.assertEqual(format_naira(10_000), "₦10,000")
        self.assertEqual(format_naira(0), "₦0")
        self.assertEqual(format_naira(-80_000), "-₦80,000")


class TestRotation(unittest.TestCase):
    def test_rotation_has_one_slot_per_member(self):
        slots = rotation_schedule()
        self.assertEqual(len(slots), 9)
        self.assertEqual(len(DEMO_ROTATION), 9)

    def test_each_member_gets_the_pot_exactly_once(self):
        recipients = [s.recipient for s in rotation_schedule()]
        self.assertEqual(sorted(recipients), sorted(EXPECTED_NAMES))

    def test_rotation_order_and_pot(self):
        slots = rotation_schedule()
        self.assertEqual(slots[0].recipient, "Adaeze Okafor (DEMO)")
        self.assertEqual(slots[0].cycle, 1)
        self.assertEqual(slots[3].recipient, "Chidi Nwosu (DEMO)")
        self.assertEqual(slots[4].recipient, "Emeka Okonkwo (DEMO)")
        self.assertTrue(all(s.pot == 90_000 for s in slots))

    def test_first_four_cycles_completed_rest_upcoming(self):
        slots = rotation_schedule()
        self.assertEqual([s.status for s in slots[:4]],
                         ["COMPLETED"] * 4)
        self.assertEqual([s.status for s in slots[4:]],
                         ["UPCOMING"] * 5)


class TestCycleStatus(unittest.TestCase):
    def test_cycle_1_collected_includes_the_duplicate(self):
        status = cycle_status(1)
        self.assertEqual(status.collected, 100_000)
        self.assertEqual(status.expected, 90_000)
        self.assertEqual(status.paid_out, 90_000)
        self.assertEqual(status.recipients, ["Adaeze Okafor (DEMO)"])
        self.assertEqual(status.owing, [])

    def test_cycle_2_emeka_owes(self):
        status = cycle_status(2)
        self.assertEqual(status.collected, 80_000)
        self.assertEqual(status.paid_out, 90_000)
        self.assertEqual(status.owing, ["Emeka Okonkwo (DEMO)"])
        self.assertEqual(status.recipients, ["Musa Abdullahi (DEMO)"])

    def test_cycle_3_paid_out_short(self):
        status = cycle_status(3)
        self.assertEqual(status.collected, 90_000)
        self.assertEqual(status.paid_out, 80_000)
        self.assertEqual(status.recipients, ["Funke Adeyemi (DEMO)"])

    def test_cycle_4_two_recipients(self):
        status = cycle_status(4)
        self.assertEqual(status.collected, 90_000)
        self.assertEqual(status.paid_out, 180_000)
        self.assertEqual(status.recipients,
                         ["Chidi Nwosu (DEMO)", "Musa Abdullahi (DEMO)"])

    def test_unknown_cycle_raises(self):
        with self.assertRaises(ValueError):
            cycle_status(99)


class TestMemberStatement(unittest.TestCase):
    def test_adaeze_duplicate_inflates_recorded_contributions(self):
        statement = member_statement("Adaeze Okafor")
        self.assertEqual(statement.contributed, 50_000)
        self.assertEqual(statement.received, 90_000)
        self.assertEqual(statement.balance, -40_000)
        self.assertEqual(statement.cycles_paid, [1, 2, 3, 4])
        self.assertEqual(statement.cycles_owing, [])
        self.assertEqual(statement.payout_cycles, [1])
        self.assertEqual(statement.status, "PAID UP")

    def test_musa_received_the_pot_twice(self):
        statement = member_statement("Musa Abdullahi (DEMO)")
        self.assertEqual(statement.contributed, 40_000)
        self.assertEqual(statement.received, 180_000)
        self.assertEqual(statement.balance, -140_000)
        self.assertEqual(statement.payout_cycles, [2, 4])

    def test_funke_received_short_pot(self):
        statement = member_statement("Funke Adeyemi")
        self.assertEqual(statement.contributed, 40_000)
        self.assertEqual(statement.received, 80_000)
        self.assertEqual(statement.balance, -40_000)

    def test_emeka_owes_cycle_2(self):
        statement = member_statement("Emeka Okonkwo")
        self.assertEqual(statement.contributed, 30_000)
        self.assertEqual(statement.received, 0)
        self.assertEqual(statement.balance, 30_000)
        self.assertEqual(statement.cycles_owing, [2])
        self.assertEqual(statement.status, "OWING")

    def test_member_who_never_received_has_positive_balance(self):
        statement = member_statement("Amina Bello")
        self.assertEqual(statement.contributed, 40_000)
        self.assertEqual(statement.received, 0)
        self.assertEqual(statement.balance, 40_000)
        self.assertEqual(statement.payout_cycles, [])
        self.assertEqual(statement.flags, [])

    def test_name_matching_is_case_insensitive_and_demo_optional(self):
        self.assertEqual(member_statement("adaeze okafor").member,
                         "Adaeze Okafor (DEMO)")
        self.assertEqual(member_statement("NGOZI EZE (DEMO)").member,
                         "Ngozi Eze (DEMO)")

    def test_unknown_member_raises(self):
        with self.assertRaises(ValueError):
            member_statement("Nobody Here")


class TestAudit(unittest.TestCase):
    def test_demo_audit_finds_five_flags(self):
        report = audit_ledger()
        self.assertEqual(len(report.flags), 5)
        self.assertFalse(report.clean)
        self.assertEqual(report.entries_checked, 41)
        self.assertEqual(report.cycles_checked, 4)
        self.assertEqual(report.total_contributed, 360_000)
        self.assertEqual(report.total_paid_out, 440_000)
        self.assertEqual(report.pot_per_cycle, 90_000)

    def test_demo_audit_finds_each_discrepancy_type(self):
        report = audit_ledger()
        types = [f.flag_type for f in report.flags]
        self.assertEqual(types.count("MISSING_CONTRIBUTION"), 1)
        self.assertEqual(types.count("DUPLICATE_ENTRY"), 1)
        self.assertEqual(types.count("PAYOUT_MISMATCH"), 2)
        self.assertEqual(types.count("DOUBLE_PAYOUT"), 1)

    def test_missing_contribution_flag_names_emeka_cycle_2(self):
        report = audit_ledger()
        flag = report.flags_of_type("MISSING_CONTRIBUTION")[0]
        self.assertEqual(flag.cycle, 2)
        self.assertEqual(flag.member, "Emeka Okonkwo (DEMO)")
        self.assertIn("₦10,000", flag.detail)

    def test_duplicate_flag_names_adaeze_cycle_1(self):
        report = audit_ledger()
        flag = report.flags_of_type("DUPLICATE_ENTRY")[0]
        self.assertEqual(flag.cycle, 1)
        self.assertEqual(flag.member, "Adaeze Okafor (DEMO)")

    def test_payout_mismatch_flags_cover_cycles_3_and_4(self):
        report = audit_ledger()
        flags = {f.cycle: f for f in
                 report.flags_of_type("PAYOUT_MISMATCH")}
        self.assertEqual(set(flags), {3, 4})
        self.assertIn("short", flags[3].detail)
        self.assertIn("₦10,000", flags[3].detail)
        self.assertIn("over", flags[4].detail)
        self.assertIn("₦90,000", flags[4].detail)

    def test_double_payout_flag_names_musa(self):
        report = audit_ledger()
        flag = report.flags_of_type("DOUBLE_PAYOUT")[0]
        self.assertEqual(flag.member, "Musa Abdullahi (DEMO)")
        self.assertIn("2", flag.detail)
        self.assertIn("4", flag.detail)

    def test_clean_ledger_has_no_flags(self):
        members, entries = clean_ledger()
        report = audit_ledger(entries, members)
        self.assertTrue(report.clean)
        self.assertEqual(report.flags, [])
        self.assertEqual(report.total_contributed, 40_000)
        self.assertEqual(report.total_paid_out, 40_000)

    def test_duplicate_detection_on_synthetic_ledger(self):
        members, entries = clean_ledger()
        entries.append(LedgerEntry("X1-9", 1, "2026-01-05 15:00",
                                   "contribution", "Test One (DEMO)",
                                   10_000))
        report = audit_ledger(entries, members)
        self.assertEqual(len(report.flags_of_type("DUPLICATE_ENTRY")), 1)

    def test_missing_detection_on_synthetic_ledger(self):
        members, entries = clean_ledger()
        entries = [e for e in entries
                   if not (e.cycle == 2 and e.member == "Test Two (DEMO)"
                           and e.kind == "contribution")]
        report = audit_ledger(entries, members)
        missing = report.flags_of_type("MISSING_CONTRIBUTION")
        self.assertEqual(len(missing), 1)
        self.assertEqual(missing[0].member, "Test Two (DEMO)")
        self.assertEqual(missing[0].cycle, 2)

    def test_double_payout_inside_one_cycle_is_flagged(self):
        members, entries = clean_ledger()
        entries.append(LedgerEntry("X1-9", 1, "2026-01-10 12:00",
                                   "payout", "Test One (DEMO)", 20_000))
        report = audit_ledger(entries, members)
        double = report.flags_of_type("DOUBLE_PAYOUT")
        self.assertEqual(len(double), 1)
        self.assertEqual(double[0].member, "Test One (DEMO)")


class TestGroupSummary(unittest.TestCase):
    def test_summary_totals(self):
        summary = group_summary()
        self.assertEqual(summary.group_name, GROUP_NAME)
        self.assertEqual(summary.member_count, 9)
        self.assertEqual(summary.contribution_per_member, 10_000)
        self.assertEqual(summary.pot_per_cycle, 90_000)
        self.assertEqual(summary.cycles_completed, 4)
        self.assertEqual(summary.total_contributed, 360_000)
        self.assertEqual(summary.total_paid_out, 440_000)
        self.assertEqual(summary.net, -80_000)
        self.assertEqual(summary.missing_contributions, 1)
        self.assertEqual(summary.missing_amount, 10_000)
        self.assertEqual(summary.flag_count, 5)


class TestCliSmoke(unittest.TestCase):
    def test_cli_example_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Unity Savers Cooperative (DEMO)", result.stdout)
        self.assertIn("DOUBLE_PAYOUT", result.stdout)
        self.assertIn("MISSING_CONTRIBUTION", result.stdout)
        self.assertIn("DEMO data", result.stdout)

    def test_cli_example_json_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example", "--json"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertTrue(data["demo"])
        self.assertEqual(data["group"], GROUP_NAME)
        self.assertEqual(data["flag_count"], 5)
        self.assertEqual(data["total_contributed"], 360_000)
        self.assertEqual(data["total_paid_out"], 440_000)
        self.assertEqual(len(data["flags"]), 5)
        self.assertTrue(all(f["demo"] for f in data["flags"]))

    def test_cli_member_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--member", "Musa Abdullahi"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Musa Abdullahi (DEMO)", result.stdout)
        self.assertIn("₦180,000", result.stdout)
        self.assertIn("DOUBLE_PAYOUT", result.stdout)

    def test_cli_audit_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--audit"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("5 discrepancy flag(s)", result.stdout)

    def test_cli_rotation_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--rotation"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Emeka Okonkwo (DEMO)", result.stdout)
        self.assertIn("UPCOMING", result.stdout)

    def test_cli_unknown_member_fails(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--member", "Nobody Here"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Error", result.stdout)


if __name__ == "__main__":
    unittest.main()
