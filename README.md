# CoopSave

A transparent ledger for a cooperative savings group (ajo / esusu):
who paid, who owes, whose turn it is to take the pot, and an audit
anyone in the group can check — so one treasurer's "mistake" cannot
quietly wipe out the group.

## The problem

Ajo and esusu savings groups run on trust and paper. Every member
pays a fixed amount each cycle into a pot, and one member takes the
whole pot each cycle, in rotation, until everyone has had a turn.
When the records live in one treasurer's notebook, a missed
contribution, a short payout, a duplicated entry or a member paid
twice can go unnoticed for months — and when it is noticed, nobody
can prove what happened.

This tool shows how a digitised group ledger would work: a member
list with paid/owing status per cycle, a payout rotation schedule,
per-member balances (contributed vs received), a timestamped ledger
of every contribution and payout, and an audit report that flags
discrepancies with a plain-language explanation of each one.

## What it checks

| Check | Why it matters |
| --- | --- |
| Member list & status | Every member's contribution per cycle, and whether they are PAID UP or OWING in each cycle |
| Payout rotation | Who receives the pot in which cycle, and the pot size — each member gets the pot exactly once |
| Per-member balance | Contributed vs received, so anyone can see who has put in more than they have taken out (and vice versa) |
| Ledger | Every contribution and payout as a timestamped entry anyone can audit |
| MISSING_CONTRIBUTION | A member with no contribution recorded for a cycle other members paid into |
| DUPLICATE_ENTRY | The same payment recorded twice (same cycle, kind, member and amount) |
| PAYOUT_MISMATCH | The payouts in a cycle do not add up to the pot — short means the recipient got less, over means more went out than the pot holds |
| DOUBLE_PAYOUT | A member who received the pot in more than one cycle, or twice inside one cycle — the rotation gives each member the pot exactly once |

The DEMO group in this project is 9 fictional members paying
₦10,000 each per cycle, so the pot is ₦90,000 a cycle. Four cycles
of ledger data are included, with five discrepancies planted on
purpose so the audit has something to catch:

- **Cycle 1:** Adaeze Okafor's contribution was recorded twice.
- **Cycle 2:** Emeka Okonkwo did not pay, but the full pot still
  went out — so the group paid out more than it collected.
- **Cycle 3:** Funke Adeyemi received ₦80,000, not the ₦90,000 pot.
- **Cycle 4:** Chidi Nwosu received the pot on his turn — and Musa
  Abdullahi received a second pot in the same cycle, although he
  had already had his turn in cycle 2.

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/coopsave.git
cd coopsave
```

## Run

**Command line — the built-in DEMO example (group summary + audit):**

```bash
python cli.py --example
```

**Command line — one view at a time:**

```bash
python cli.py --summary
python cli.py --member "Adaeze Okafor"
python cli.py --rotation
python cli.py --audit
python cli.py --ledger
```

**Command line — interactive (menu prompts for everything):**

```bash
python cli.py
```

**Command line — JSON output:**

```bash
python cli.py --example --json
python cli.py --member "Musa Abdullahi" --json
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8016
```

The web UI has pages for the group summary, a member statement
(pick a member from the dropdown), the rotation calendar, the audit
report and the full ledger.

## Example

```bash
$ python cli.py --example

Unity Savers Cooperative (DEMO) — group summary (DEMO data)
================================================================
Members: 9 | Contribution per member per cycle: ₦10,000
Pot per cycle: ₦90,000 | Cycles completed: 4
Total contributed (recorded): ₦360,000
Total paid out (recorded): ₦440,000
Net (contributed - paid out): -₦80,000
  The group has paid out more than it collected — see the audit report.
Missing contributions: 1 (₦10,000 never recorded)
Audit flags: 5

Members:
  [PAID UP] Adaeze Okafor (DEMO) — contributed ₦50,000, received ₦90,000, balance -₦40,000
  [PAID UP] Musa Abdullahi (DEMO) — contributed ₦40,000, received ₦180,000, balance -₦140,000
  [PAID UP] Funke Adeyemi (DEMO) — contributed ₦40,000, received ₦80,000, balance -₦40,000
  [PAID UP] Chidi Nwosu (DEMO) — contributed ₦40,000, received ₦90,000, balance -₦50,000
  [OWING] Emeka Okonkwo (DEMO) — contributed ₦30,000, received ₦0, balance ₦30,000
  [PAID UP] Amina Bello (DEMO) — contributed ₦40,000, received ₦0, balance ₦40,000
  [PAID UP] Tunde Balogun (DEMO) — contributed ₦40,000, received ₦0, balance ₦40,000
  [PAID UP] Ngozi Eze (DEMO) — contributed ₦40,000, received ₦0, balance ₦40,000
  [PAID UP] Ibrahim Sani (DEMO) — contributed ₦40,000, received ₦0, balance ₦40,000

Unity Savers Cooperative (DEMO) — audit report (DEMO data)
================================================================
Checked 41 ledger entries across 4 cycles. Pot per cycle: ₦90,000.
Total contributed (recorded): ₦360,000 | Total paid out (recorded): ₦440,000

5 discrepancy flag(s):

  1. [DUPLICATE_ENTRY] (cycle 1)
     Adaeze Okafor (DEMO) has 2 identical contribution entries of ₦10,000 in cycle 1 (DEMO data) — the same payment recorded 2 times. Only one should count; the ledger overstates this contribution by ₦10,000.

  2. [MISSING_CONTRIBUTION] (cycle 2)
     Emeka Okonkwo (DEMO) has no contribution recorded for cycle 2 (DEMO data) — ₦10,000 expected, ₦0 recorded. The group collected ₦80,000 that cycle instead of the ₦90,000 pot.

  3. [PAYOUT_MISMATCH] (cycle 3)
     Cycle 3 paid out ₦80,000 but the pot is ₦90,000 (DEMO data) — ₦10,000 short. Recipients that cycle: Funke Adeyemi (DEMO).

  4. [PAYOUT_MISMATCH] (cycle 4)
     Cycle 4 paid out ₦180,000 but the pot is ₦90,000 (DEMO data) — ₦90,000 over. Recipients that cycle: Chidi Nwosu (DEMO), Musa Abdullahi (DEMO).

  5. [DOUBLE_PAYOUT] (no cycle)
     Musa Abdullahi (DEMO) received the pot in more than one cycle (DEMO data) — cycles 2, 4. The rotation gives each member the pot exactly once, so ₦90,000 of this member's payouts should not have been paid.
```

All group names, member names and naira amounts in the examples
are fictional DEMO data. No real organisation or person is named.

## Project structure

```
coopsave/
├── checker.py             # ledger, rotation and audit (all logic lives here)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8016)
├── tests/
│   └── test_checker.py
├── requirements.txt       # empty — standard library only
├── LICENSE
└── README.md
```

## Tests

```bash
python -m unittest discover -s tests -v
```

42 tests, covering the DEMO data, the rotation, per-cycle status,
member statements, every audit check (including a clean synthetic
ledger that must produce no flags), the group summary, and CLI
smoke tests.

## What this cannot do

- **It handles no real money.** This is a local demo ledger: it
  records figures and checks them, but it cannot collect, hold,
  send or pay out money. There is no bank, mobile-money or payment
  integration of any kind.
- **All data is fictional DEMO data.** The group, its nine members,
  their names, the naira amounts and the discrepancies in the
  ledger were invented for this project so the ledger and audit
  logic can be demonstrated and tested. No real organisation or
  person is named anywhere in this project, and the flags are
  fictional examples — not findings about any real group.
- **It has no legal standing.** An audit report from this tool is a
  demonstration of what the checks would catch. It is not evidence,
  not an accounting record and not a substitute for a real
  treasurer's books, a written group agreement, or legal advice.
- **It cannot prove a real group's books are correct.** A clean
  audit here only means the entries that were typed in add up. If
  a contribution was never recorded at all, or a payout happened
  off the books, no ledger check can see it.
- **It cannot fix a discrepancy.** It flags what is wrong and
  suggests what the group should agree on; the members themselves
  have to resolve it.
- **It stores nothing between runs.** The built-in DEMO ledger is
  fixed; there is no database, no user accounts and no way to add
  a real group yet.

## Notes and limits

- A member's recorded contributed total is exactly what the ledger
  entries add up to — so a duplicate entry inflates it, and the
  audit flag is what explains why. The statement does not silently
  "correct" the books; corrections belong in the ledger as new
  entries.
- A balance is contributed minus received. A negative balance
  means the member has taken out more than they have put in so
  far — which is normal for a member who has already had their
  turn early in the rotation, and only a problem when the audit
  flags say so.
- Everything runs locally. Nothing you enter is sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
