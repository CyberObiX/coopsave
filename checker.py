"""CoopSave — a transparent ledger for a cooperative savings group (DEMO data).

Ajo / esusu savings groups run on trust and paper: every member pays
a fixed amount each cycle into a pot, and one member takes the whole
pot each cycle, in rotation, until everyone has had a turn. When the
records live in one treasurer's notebook, one "mistake" can wipe out
a group — and nobody can prove what happened.

This tool shows how a digitised group ledger would work: a member
list with paid/owing status per cycle, a payout rotation schedule,
per-member balances (contributed vs received), a timestamped ledger
of every contribution and payout that anyone can audit, and an audit
report that flags discrepancies — a missing contribution, a payout
that does not match the pot, a duplicate entry, a member paid twice.

What it does NOT do: this is a local demo ledger only. There is no
real money here, no bank or mobile-money integration, no payment
collection, and no legal standing. Every member, group and amount in
the built-in data is fictional and labelled DEMO, and the naira
figures are made-up demo figures. A clean audit here proves nothing
about a real group, and a flagged discrepancy here is a fictional
example of what the check would catch — not an accusation against
any real person.

How the audit works (explained in full in ``audit_ledger``):
  * MISSING_CONTRIBUTION — a member has no contribution entry for
    a cycle that other members paid into.
  * DUPLICATE_ENTRY — two ledger entries with the same cycle, kind,
    member and amount (the same payment recorded twice).
  * PAYOUT_MISMATCH — the payouts in a cycle do not add up to the
    pot (members x contribution per cycle). Short means the
    recipient got less than the pot; over means more went out than
    the pot holds.
  * DOUBLE_PAYOUT — one member received a payout in more than one
    cycle (the rotation gives each member the pot exactly once), or
    received two payouts inside a single cycle.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Group setup
# ---------------------------------------------------------------------------

GROUP_NAME = "Unity Savers Cooperative (DEMO)"
CONTRIBUTION_AMOUNT = 10_000  # naira per member per cycle (DEMO figure)
CURRENCY = "NGN"


def pot_size(member_count: int | None = None,
             contribution: int = CONTRIBUTION_AMOUNT) -> int:
    """The pot for one cycle: members x contribution per member."""
    count = len(DEMO_MEMBERS) if member_count is None else member_count
    return count * contribution


def format_naira(amount: int) -> str:
    """Format a naira amount, e.g. 90000 -> "₦90,000"."""
    sign = "-" if amount < 0 else ""
    return f"{sign}₦{abs(amount):,}"


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class Member:
    """One fictional member of the DEMO group."""

    name: str  # always ends with "(DEMO)" — fictional, invented name
    contribution: int = CONTRIBUTION_AMOUNT  # naira per cycle (demo)


@dataclass
class LedgerEntry:
    """One timestamped entry in the group ledger (DEMO data)."""

    entry_id: str  # e.g. "C1-003" — cycle 1, third entry
    cycle: int  # which savings cycle (1, 2, 3, ...)
    timestamp: str  # when the entry was recorded (demo date/time)
    kind: str  # "contribution" or "payout"
    member: str  # member name, with "(DEMO)"
    amount: int  # naira (demo figure)
    note: str = ""  # free-text note recorded with the entry


@dataclass
class RotationSlot:
    """One slot in the payout rotation: who takes the pot, and when."""

    cycle: int
    recipient: str  # member name, with "(DEMO)"
    pot: int  # naira the recipient should receive (demo figure)
    payout_date: str  # scheduled payout date (demo date)
    status: str  # "COMPLETED" or "UPCOMING"


@dataclass
class Flag:
    """One discrepancy found by the audit."""

    flag_type: str  # MISSING_CONTRIBUTION / DUPLICATE_ENTRY /
    # PAYOUT_MISMATCH / DOUBLE_PAYOUT
    cycle: int | None  # cycle the discrepancy belongs to, if any
    member: str | None  # member involved, if any
    detail: str  # plain-language explanation of what is wrong


@dataclass
class MemberStatement:
    """One member's balance: what they put in vs what they took out."""

    member: str
    contributed: int  # total contributions recorded (demo naira)
    received: int  # total payouts recorded (demo naira)
    balance: int  # contributed - received (demo naira)
    cycles_paid: list[int]  # cycles with a contribution recorded
    cycles_owing: list[int]  # cycles with no contribution recorded
    payout_cycles: list[int]  # cycles in which the member got the pot
    flags: list[Flag] = field(default_factory=list)

    @property
    def status(self) -> str:
        """PAID UP if no cycle is owing, otherwise OWING."""
        return "OWING" if self.cycles_owing else "PAID UP"


@dataclass
class CycleStatus:
    """One cycle: who paid, who owes, what was collected and paid out."""

    cycle: int
    paid: list[str]  # members with a contribution recorded
    owing: list[str]  # members with no contribution recorded
    collected: int  # contributions recorded this cycle (demo naira)
    expected: int  # pot for the cycle (demo naira)
    paid_out: int  # payouts recorded this cycle (demo naira)
    recipients: list[str]  # members who received a payout this cycle


@dataclass
class GroupSummary:
    """The whole group at a glance."""

    group_name: str
    member_count: int
    contribution_per_member: int
    pot_per_cycle: int
    cycles_completed: int
    total_contributed: int  # contributions recorded, all cycles
    total_paid_out: int  # payouts recorded, all cycles
    net: int  # total_contributed - total_paid_out
    missing_contributions: int  # count of missing contribution entries
    missing_amount: int  # naira never recorded as contributed
    flag_count: int


@dataclass
class AuditReport:
    """The full audit: every flag, plus the totals it was checked against."""

    flags: list[Flag] = field(default_factory=list)
    cycles_checked: int = 0
    entries_checked: int = 0
    total_contributed: int = 0
    total_paid_out: int = 0
    pot_per_cycle: int = 0

    @property
    def clean(self) -> bool:
        """True when the audit found no discrepancies at all."""
        return not self.flags

    def flags_of_type(self, flag_type: str) -> list[Flag]:
        return [f for f in self.flags if f.flag_type == flag_type]


# ---------------------------------------------------------------------------
# DEMO group data (fictional data)
# ---------------------------------------------------------------------------
# *** DEMO DATA — a fictional savings group for demonstration only. ***
# This group does not exist. The members' names were invented, the
# naira amounts are made up, and the discrepancies in the ledger were
# planted on purpose so the audit has something to catch. No real
# organisation or person is named here, and no real money is involved.
#
# The story in the data (all fictional):
#   * Cycle 1: Adaeze Okafor's contribution was recorded twice.
#   * Cycle 2: Emeka Okonkwo did not pay, but the full pot still
#     went out to Musa Abdullahi — so the group paid out more than
#     it collected that cycle.
#   * Cycle 3: Funke Adeyemi received ₦80,000, not the ₦90,000 pot.
#   * Cycle 4: Chidi Nwosu received the pot on his turn — and Musa
#     Abdullahi received a second pot in the same cycle, although
#     he had already had his turn in cycle 2.

DEMO_MEMBERS: list[Member] = [
    Member(name="Adaeze Okafor (DEMO)"),
    Member(name="Musa Abdullahi (DEMO)"),
    Member(name="Funke Adeyemi (DEMO)"),
    Member(name="Chidi Nwosu (DEMO)"),
    Member(name="Emeka Okonkwo (DEMO)"),
    Member(name="Amina Bello (DEMO)"),
    Member(name="Tunde Balogun (DEMO)"),
    Member(name="Ngozi Eze (DEMO)"),
    Member(name="Ibrahim Sani (DEMO)"),
]

DEMO_ROTATION: list[RotationSlot] = [
    RotationSlot(1, "Adaeze Okafor (DEMO)", 90_000, "2026-01-10",
                 "COMPLETED"),
    RotationSlot(2, "Musa Abdullahi (DEMO)", 90_000, "2026-02-10",
                 "COMPLETED"),
    RotationSlot(3, "Funke Adeyemi (DEMO)", 90_000, "2026-03-10",
                 "COMPLETED"),
    RotationSlot(4, "Chidi Nwosu (DEMO)", 90_000, "2026-04-10",
                 "COMPLETED"),
    RotationSlot(5, "Emeka Okonkwo (DEMO)", 90_000, "2026-05-10",
                 "UPCOMING"),
    RotationSlot(6, "Amina Bello (DEMO)", 90_000, "2026-06-10",
                 "UPCOMING"),
    RotationSlot(7, "Tunde Balogun (DEMO)", 90_000, "2026-07-10",
                 "UPCOMING"),
    RotationSlot(8, "Ngozi Eze (DEMO)", 90_000, "2026-08-10",
                 "UPCOMING"),
    RotationSlot(9, "Ibrahim Sani (DEMO)", 90_000, "2026-09-10",
                 "UPCOMING"),
]

# Ledger entries, in order. Contribution entries are dated the 5th of
# each cycle month; payout entries the 10th. Amounts are DEMO figures.
DEMO_LEDGER: list[LedgerEntry] = [
    # --- Cycle 1: contributions, 2026-01-05 ---
    LedgerEntry("C1-001", 1, "2026-01-05 09:02", "contribution",
                "Adaeze Okafor (DEMO)", 10_000),
    LedgerEntry("C1-002", 1, "2026-01-05 09:05", "contribution",
                "Musa Abdullahi (DEMO)", 10_000),
    LedgerEntry("C1-003", 1, "2026-01-05 09:11", "contribution",
                "Funke Adeyemi (DEMO)", 10_000),
    LedgerEntry("C1-004", 1, "2026-01-05 09:14", "contribution",
                "Chidi Nwosu (DEMO)", 10_000),
    LedgerEntry("C1-005", 1, "2026-01-05 09:20", "contribution",
                "Emeka Okonkwo (DEMO)", 10_000),
    LedgerEntry("C1-006", 1, "2026-01-05 09:23", "contribution",
                "Amina Bello (DEMO)", 10_000),
    LedgerEntry("C1-007", 1, "2026-01-05 09:31", "contribution",
                "Tunde Balogun (DEMO)", 10_000),
    LedgerEntry("C1-008", 1, "2026-01-05 09:35", "contribution",
                "Ngozi Eze (DEMO)", 10_000),
    LedgerEntry("C1-009", 1, "2026-01-05 09:40", "contribution",
                "Ibrahim Sani (DEMO)", 10_000),
    # DEMO discrepancy: Adaeze's cycle 1 contribution recorded twice.
    LedgerEntry("C1-010", 1, "2026-01-05 15:48", "contribution",
                "Adaeze Okafor (DEMO)", 10_000,
                "Recorded a second time by the treasurer (DEMO)"),
    # --- Cycle 1: payout, 2026-01-10 ---
    LedgerEntry("C1-011", 1, "2026-01-10 11:00", "payout",
                "Adaeze Okafor (DEMO)", 90_000,
                "Cycle 1 pot — first in rotation"),
    # --- Cycle 2: contributions, 2026-02-05 (Emeka Okonkwo missing) ---
    LedgerEntry("C2-001", 2, "2026-02-05 09:04", "contribution",
                "Adaeze Okafor (DEMO)", 10_000),
    LedgerEntry("C2-002", 2, "2026-02-05 09:07", "contribution",
                "Musa Abdullahi (DEMO)", 10_000),
    LedgerEntry("C2-003", 2, "2026-02-05 09:12", "contribution",
                "Funke Adeyemi (DEMO)", 10_000),
    LedgerEntry("C2-004", 2, "2026-02-05 09:18", "contribution",
                "Chidi Nwosu (DEMO)", 10_000),
    LedgerEntry("C2-005", 2, "2026-02-05 09:25", "contribution",
                "Amina Bello (DEMO)", 10_000),
    LedgerEntry("C2-006", 2, "2026-02-05 09:29", "contribution",
                "Tunde Balogun (DEMO)", 10_000),
    LedgerEntry("C2-007", 2, "2026-02-05 09:33", "contribution",
                "Ngozi Eze (DEMO)", 10_000),
    LedgerEntry("C2-008", 2, "2026-02-05 09:38", "contribution",
                "Ibrahim Sani (DEMO)", 10_000),
    # --- Cycle 2: payout, 2026-02-10 ---
    LedgerEntry("C2-009", 2, "2026-02-10 11:00", "payout",
                "Musa Abdullahi (DEMO)", 90_000,
                "Cycle 2 pot — second in rotation"),
    # --- Cycle 3: contributions, 2026-03-05 ---
    LedgerEntry("C3-001", 3, "2026-03-05 09:03", "contribution",
                "Adaeze Okafor (DEMO)", 10_000),
    LedgerEntry("C3-002", 3, "2026-03-05 09:06", "contribution",
                "Musa Abdullahi (DEMO)", 10_000),
    LedgerEntry("C3-003", 3, "2026-03-05 09:10", "contribution",
                "Funke Adeyemi (DEMO)", 10_000),
    LedgerEntry("C3-004", 3, "2026-03-05 09:15", "contribution",
                "Chidi Nwosu (DEMO)", 10_000),
    LedgerEntry("C3-005", 3, "2026-03-05 09:19", "contribution",
                "Emeka Okonkwo (DEMO)", 10_000),
    LedgerEntry("C3-006", 3, "2026-03-05 09:24", "contribution",
                "Amina Bello (DEMO)", 10_000),
    LedgerEntry("C3-007", 3, "2026-03-05 09:30", "contribution",
                "Tunde Balogun (DEMO)", 10_000),
    LedgerEntry("C3-008", 3, "2026-03-05 09:34", "contribution",
                "Ngozi Eze (DEMO)", 10_000),
    LedgerEntry("C3-009", 3, "2026-03-05 09:41", "contribution",
                "Ibrahim Sani (DEMO)", 10_000),
    # --- Cycle 3: payout, 2026-03-10 — only ₦80,000, not the ₦90,000 pot ---
    LedgerEntry("C3-010", 3, "2026-03-10 11:00", "payout",
                "Funke Adeyemi (DEMO)", 80_000,
                "Cycle 3 pot — ₦10,000 short of the ₦90,000 pot (DEMO)"),
    # --- Cycle 4: contributions, 2026-04-05 ---
    LedgerEntry("C4-001", 4, "2026-04-05 09:02", "contribution",
                "Adaeze Okafor (DEMO)", 10_000),
    LedgerEntry("C4-002", 4, "2026-04-05 09:08", "contribution",
                "Musa Abdullahi (DEMO)", 10_000),
    LedgerEntry("C4-003", 4, "2026-04-05 09:13", "contribution",
                "Funke Adeyemi (DEMO)", 10_000),
    LedgerEntry("C4-004", 4, "2026-04-05 09:17", "contribution",
                "Chidi Nwosu (DEMO)", 10_000),
    LedgerEntry("C4-005", 4, "2026-04-05 09:22", "contribution",
                "Emeka Okonkwo (DEMO)", 10_000),
    LedgerEntry("C4-006", 4, "2026-04-05 09:26", "contribution",
                "Amina Bello (DEMO)", 10_000),
    LedgerEntry("C4-007", 4, "2026-04-05 09:32", "contribution",
                "Tunde Balogun (DEMO)", 10_000),
    LedgerEntry("C4-008", 4, "2026-04-05 09:36", "contribution",
                "Ngozi Eze (DEMO)", 10_000),
    LedgerEntry("C4-009", 4, "2026-04-05 09:39", "contribution",
                "Ibrahim Sani (DEMO)", 10_000),
    # --- Cycle 4: payouts, 2026-04-10 — Chidi on his turn, plus Musa again ---
    LedgerEntry("C4-010", 4, "2026-04-10 11:00", "payout",
                "Chidi Nwosu (DEMO)", 90_000,
                "Cycle 4 pot — fourth in rotation"),
    LedgerEntry("C4-011", 4, "2026-04-10 11:20", "payout",
                "Musa Abdullahi (DEMO)", 90_000,
                "Second pot for Musa Abdullahi (DEMO) — he already "
                "received the cycle 2 pot"),
]


def member_names() -> list[str]:
    """Names of all DEMO members, in joining order."""
    return [m.name for m in DEMO_MEMBERS]


def find_member(name: str) -> Member:
    """Find a DEMO member by name.

    Matching is case-insensitive and the "(DEMO)" suffix is optional,
    so "adaeze okafor" finds "Adaeze Okafor (DEMO)". Raises
    ValueError for a name that is not a member of the group.
    """
    cleaned = str(name or "").strip().lower().replace("(demo)", "").strip()
    for member in DEMO_MEMBERS:
        plain = member.name.lower().replace("(demo)", "").strip()
        if plain == cleaned:
            return member
    raise ValueError(
        f"Unknown member: {name!r}. Members of this DEMO group are: "
        + "; ".join(member_names()) + "."
    )


# ---------------------------------------------------------------------------
# Ledger queries
# ---------------------------------------------------------------------------


def entries_for_cycle(cycle: int,
                      entries: list[LedgerEntry] | None = None
                      ) -> list[LedgerEntry]:
    """Ledger entries for one cycle, in entry order."""
    ledger = DEMO_LEDGER if entries is None else entries
    return [e for e in ledger if e.cycle == cycle]


def contributions_in_cycle(cycle: int,
                           entries: list[LedgerEntry] | None = None) -> int:
    """Naira recorded as contributions in one cycle (DEMO figures)."""
    return sum(e.amount for e in entries_for_cycle(cycle, entries)
               if e.kind == "contribution")


def payouts_in_cycle(cycle: int,
                     entries: list[LedgerEntry] | None = None) -> int:
    """Naira recorded as payouts in one cycle (DEMO figures)."""
    return sum(e.amount for e in entries_for_cycle(cycle, entries)
               if e.kind == "payout")


def cycles_completed(entries: list[LedgerEntry] | None = None) -> list[int]:
    """Cycle numbers that appear in the ledger, in order."""
    ledger = DEMO_LEDGER if entries is None else entries
    return sorted({e.cycle for e in ledger})


def cycle_status(cycle: int,
                 entries: list[LedgerEntry] | None = None) -> CycleStatus:
    """Who paid, who owes, and what moved in one cycle.

    Raises ValueError for a cycle with no ledger entries at all.
    """
    ledger = DEMO_LEDGER if entries is None else entries
    cycle_entries = entries_for_cycle(cycle, ledger)
    if not cycle_entries:
        raise ValueError(
            f"No ledger entries for cycle {cycle}. Cycles in this DEMO "
            f"ledger are: "
            + ", ".join(str(c) for c in cycles_completed(ledger)) + "."
        )
    paid = sorted({e.member for e in cycle_entries
                   if e.kind == "contribution"})
    owing = [name for name in member_names() if name not in paid]
    recipients = sorted({e.member for e in cycle_entries
                         if e.kind == "payout"})
    return CycleStatus(
        cycle=cycle,
        paid=paid,
        owing=owing,
        collected=contributions_in_cycle(cycle, ledger),
        expected=pot_size(),
        paid_out=payouts_in_cycle(cycle, ledger),
        recipients=recipients,
    )


def rotation_schedule() -> list[RotationSlot]:
    """The full payout rotation: one pot per member, in order."""
    return list(DEMO_ROTATION)


# ---------------------------------------------------------------------------
# Member statement
# ---------------------------------------------------------------------------


def member_statement(name: str,
                     entries: list[LedgerEntry] | None = None
                     ) -> MemberStatement:
    """One member's statement: contributed vs received, per cycle.

    ``contributed`` is the total of the member's contribution entries
    exactly as recorded — so a duplicate entry inflates it, and the
    audit flag explains why. ``balance`` is contributed minus
    received: positive means the member has put in more than they
    have taken out; negative means they have taken out more.
    Raises ValueError for a name that is not a member.
    """
    member = find_member(name)
    ledger = DEMO_LEDGER if entries is None else entries
    cycles = cycles_completed(ledger)
    contributed = sum(e.amount for e in ledger
                      if e.member == member.name
                      and e.kind == "contribution")
    received = sum(e.amount for e in ledger
                   if e.member == member.name and e.kind == "payout")
    paid_cycles = sorted({e.cycle for e in ledger
                          if e.member == member.name
                          and e.kind == "contribution"})
    owing_cycles = [c for c in cycles if c not in paid_cycles]
    payout_cycles = sorted({e.cycle for e in ledger
                            if e.member == member.name
                            and e.kind == "payout"})
    report = audit_ledger(ledger)
    flags = [f for f in report.flags if f.member == member.name]
    return MemberStatement(
        member=member.name,
        contributed=contributed,
        received=received,
        balance=contributed - received,
        cycles_paid=paid_cycles,
        cycles_owing=owing_cycles,
        payout_cycles=payout_cycles,
        flags=flags,
    )


# ---------------------------------------------------------------------------
# Audit
# ---------------------------------------------------------------------------


def audit_ledger(entries: list[LedgerEntry] | None = None,
                 members: list[Member] | None = None
                 ) -> AuditReport:
    """Audit a ledger and flag every discrepancy found.

    Four checks, each explained in the flag it produces:
      * MISSING_CONTRIBUTION — a member with no contribution entry
        in a cycle where the ledger has entries.
      * DUPLICATE_ENTRY — two entries with the same cycle, kind,
        member and amount: the same payment recorded twice.
      * PAYOUT_MISMATCH — the payouts in a cycle do not add up to
        the pot (members x contribution). The flag says whether the
        cycle paid out short or over, and by how much.
      * DOUBLE_PAYOUT — a member who received a payout in more
        than one cycle, or twice inside one cycle. The rotation
        gives each member the pot exactly once.

    ``entries`` and ``members`` default to the DEMO ledger and DEMO
    members, so the checks can also be run on a caller-supplied
    ledger (the tests do this with a clean ledger).
    """
    ledger = DEMO_LEDGER if entries is None else entries
    group = DEMO_MEMBERS if members is None else members
    names = [m.name for m in group]
    pot = len(group) * CONTRIBUTION_AMOUNT
    cycles = sorted({e.cycle for e in ledger})
    flags: list[Flag] = []

    # 1. Missing contributions: one expected entry per member per cycle.
    for cycle in cycles:
        paid = {e.member for e in ledger
                if e.cycle == cycle and e.kind == "contribution"}
        for name in names:
            if name not in paid:
                flags.append(Flag(
                    flag_type="MISSING_CONTRIBUTION",
                    cycle=cycle,
                    member=name,
                    detail=(
                        f"{name} has no contribution recorded for "
                        f"cycle {cycle} (DEMO data) — "
                        f"{format_naira(CONTRIBUTION_AMOUNT)} expected, "
                        f"₦0 recorded. The group collected "
                        f"{format_naira(contributions_in_cycle(cycle, ledger))} "
                        f"that cycle instead of the "
                        f"{format_naira(pot)} pot."
                    ),
                ))

    # 2. Duplicate entries: same cycle, kind, member and amount twice.
    seen: Counter[tuple[int, str, str, int]] = Counter(
        (e.cycle, e.kind, e.member, e.amount) for e in ledger
    )
    for (cycle, kind, name, amount), count in sorted(seen.items()):
        if count > 1:
            flags.append(Flag(
                flag_type="DUPLICATE_ENTRY",
                cycle=cycle,
                member=name,
                detail=(
                    f"{name} has {count} identical {kind} entries of "
                    f"{format_naira(amount)} in cycle {cycle} (DEMO "
                    f"data) — the same payment recorded {count} times. "
                    f"Only one should count; the ledger overstates "
                    f"this {kind} by "
                    f"{format_naira(amount * (count - 1))}."
                ),
            ))

    # 3. Payout mismatch: payouts in a cycle must equal the pot.
    for cycle in cycles:
        paid_out = payouts_in_cycle(cycle, ledger)
        if paid_out != pot:
            difference = paid_out - pot
            direction = "over" if difference > 0 else "short"
            flags.append(Flag(
                flag_type="PAYOUT_MISMATCH",
                cycle=cycle,
                member=None,
                detail=(
                    f"Cycle {cycle} paid out "
                    f"{format_naira(paid_out)} but the pot is "
                    f"{format_naira(pot)} (DEMO data) — "
                    f"{format_naira(abs(difference))} {direction}. "
                    f"Recipients that cycle: "
                    + ", ".join(sorted(
                        {e.member for e in ledger
                         if e.cycle == cycle and e.kind == "payout"}))
                    + "."
                ),
            ))

    # 4. Double payout: one member, more than one payout cycle —
    #    or two payouts inside a single cycle.
    payouts_by_member: dict[str, list[LedgerEntry]] = defaultdict(list)
    for entry in ledger:
        if entry.kind == "payout":
            payouts_by_member[entry.member].append(entry)
    for name in sorted(payouts_by_member):
        member_payouts = payouts_by_member[name]
        payout_cycles = sorted({e.cycle for e in member_payouts})
        if len(payout_cycles) > 1:
            flags.append(Flag(
                flag_type="DOUBLE_PAYOUT",
                cycle=None,
                member=name,
                detail=(
                    f"{name} received the pot in more than one cycle "
                    f"(DEMO data) — cycles "
                    + ", ".join(str(c) for c in payout_cycles)
                    + ". The rotation gives each member the pot "
                    f"exactly once, so "
                    f"{format_naira(sum(e.amount for e in member_payouts[1:]))} "
                    f"of this member's payouts should not have been paid."
                ),
            ))
        elif len(member_payouts) > 1:
            flags.append(Flag(
                flag_type="DOUBLE_PAYOUT",
                cycle=payout_cycles[0],
                member=name,
                detail=(
                    f"{name} received {len(member_payouts)} payouts "
                    f"inside cycle {payout_cycles[0]} (DEMO data) — "
                    f"{format_naira(sum(e.amount for e in member_payouts))} "
                    f"in total. The rotation gives each member the pot "
                    f"exactly once per cycle."
                ),
            ))

    # Flags read best in cycle order, with cycle-less flags last.
    flags.sort(key=lambda f: (f.cycle is None, f.cycle or 0, f.flag_type))
    return AuditReport(
        flags=flags,
        cycles_checked=len(cycles),
        entries_checked=len(ledger),
        total_contributed=sum(e.amount for e in ledger
                              if e.kind == "contribution"),
        total_paid_out=sum(e.amount for e in ledger
                           if e.kind == "payout"),
        pot_per_cycle=pot,
    )


# ---------------------------------------------------------------------------
# Group summary
# ---------------------------------------------------------------------------


def group_summary(entries: list[LedgerEntry] | None = None) -> GroupSummary:
    """The whole DEMO group at a glance, with audit totals attached."""
    ledger = DEMO_LEDGER if entries is None else entries
    report = audit_ledger(ledger)
    missing = report.flags_of_type("MISSING_CONTRIBUTION")
    return GroupSummary(
        group_name=GROUP_NAME,
        member_count=len(DEMO_MEMBERS),
        contribution_per_member=CONTRIBUTION_AMOUNT,
        pot_per_cycle=pot_size(),
        cycles_completed=len(cycles_completed(ledger)),
        total_contributed=report.total_contributed,
        total_paid_out=report.total_paid_out,
        net=report.total_contributed - report.total_paid_out,
        missing_contributions=len(missing),
        missing_amount=len(missing) * CONTRIBUTION_AMOUNT,
        flag_count=len(report.flags),
    )
