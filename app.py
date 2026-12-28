"""Web UI for CoopSave (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8016
    python app.py --port 8080

Everything runs locally; nothing you enter is sent anywhere. All
group data is fictional DEMO data — this is a local demo ledger
only: no real money, no bank integration, no legal standing.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import (
    DEMO_LEDGER,
    audit_ledger,
    cycle_status,
    cycles_completed,
    format_naira,
    group_summary,
    member_names,
    member_statement,
    rotation_schedule,
)

PAGE_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>CoopSave — cooperative savings ledger (DEMO)</title>
<style>
body {{ font-family: sans-serif; max-width: 780px; margin: 2em auto; padding: 0 1em; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
select {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
li {{ margin-bottom: 0.5em; }}
.demo {{ background: #fff3cd; border: 1px solid #e6c200; padding: 0.75em; }}
.flag {{ background: #fdecea; border: 1px solid #b3261e; padding: 0.75em; margin-bottom: 0.75em; }}
.ok {{ color: #1a7f37; font-weight: bold; }}
.bad {{ color: #b3261e; font-weight: bold; }}
nav a {{ margin-right: 1em; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 1em; }}
th, td {{ border: 1px solid #ccc; padding: 0.4em 0.6em; text-align: left; }}
</style></head>
<body>
<h1>CoopSave</h1>
<p>A transparent ledger for a cooperative savings (ajo / esusu)
group: who paid, who owes, whose turn it is to take the pot, and
an audit anyone in the group can check. Everything runs on this
computer — nothing you enter leaves it.</p>
<p class="demo"><b>DEMO DATA WARNING:</b> this group, its members
and every naira figure here are fictional, for demonstration only.
This is a local demo ledger — <b>no real money</b>, no bank
integration, no legal standing. A clean audit here proves nothing
about a real group.</p>
<nav>
<a href="/?view=summary">Group summary</a>
<a href="/?view=rotation">Rotation calendar</a>
<a href="/?view=audit">Audit report</a>
<a href="/?view=ledger">Full ledger</a>
</nav>
<form method="get" action="/">
  <label>Member statement
    <select name="member">
      {member_options}
    </select></label>
  <input type="hidden" name="view" value="member">
  <button type="submit">Show member statement</button>
</form>
{content}
</body></html>
"""


def _member_options(selected: str) -> str:
    rows = []
    for name in member_names():
        sel = "selected" if name == selected else ""
        rows.append(
            f'<option value="{html.escape(name)}" {sel}>'
            f"{html.escape(name)}</option>"
        )
    return "\n".join(rows)


def _summary_html() -> str:
    summary = group_summary()
    rows = "".join(
        f"<tr><td>{html.escape(name)}</td>"
        f"<td>{format_naira(member_statement(name).contributed)}</td>"
        f"<td>{format_naira(member_statement(name).received)}</td>"
        f"<td>{format_naira(member_statement(name).balance)}</td>"
        f"<td>{html.escape(member_statement(name).status)}</td></tr>"
        for name in member_names()
    )
    net_class = "bad" if summary.net < 0 else "ok"
    return f"""<hr>
<h2>Group summary — {html.escape(summary.group_name)}</h2>
<p>Members: {summary.member_count} | Contribution per member per
cycle: {format_naira(summary.contribution_per_member)} | Pot per
cycle: {format_naira(summary.pot_per_cycle)} | Cycles completed:
{summary.cycles_completed}</p>
<p>Total contributed (recorded):
{format_naira(summary.total_contributed)} | Total paid out
(recorded): {format_naira(summary.total_paid_out)} | Net:
<span class="{net_class}">{format_naira(summary.net)}</span></p>
<p>Missing contributions: {summary.missing_contributions}
({format_naira(summary.missing_amount)} never recorded) |
Audit flags: <b>{summary.flag_count}</b></p>
<table>
<tr><th>Member (DEMO)</th><th>Contributed</th><th>Received</th>
<th>Balance</th><th>Status</th></tr>
{rows}
</table>"""


def _member_html(name: str) -> str:
    try:
        statement = member_statement(name)
    except ValueError as exc:
        return f"<hr><p><b>Error:</b> {html.escape(str(exc))}</p>"
    flags = "".join(
        f'<div class="flag"><b>[{html.escape(flag.flag_type)}]</b> '
        f"{html.escape(flag.detail)}</div>"
        for flag in statement.flags
    ) or "<p>No audit flags for this member.</p>"
    owing = ", ".join(str(c) for c in statement.cycles_owing) or "none"
    paid = ", ".join(str(c) for c in statement.cycles_paid) or "none"
    pots = ", ".join(str(c) for c in statement.payout_cycles) or "none yet"
    return f"""<hr>
<h2>Member statement — {html.escape(statement.member)}</h2>
<p>Contributed (recorded): {format_naira(statement.contributed)} |
Received (recorded): {format_naira(statement.received)} | Balance:
{format_naira(statement.balance)} | Status:
<b>{html.escape(statement.status)}</b></p>
<p>Cycles paid: {html.escape(paid)} | Cycles owing:
{html.escape(owing)} | Received the pot in cycle(s):
{html.escape(pots)}</p>
<h3>Flags for this member</h3>
{flags}"""


def _rotation_html() -> str:
    rows = "".join(
        f"<tr><td>Cycle {slot.cycle}</td>"
        f"<td>{html.escape(slot.recipient)}</td>"
        f"<td>{format_naira(slot.pot)}</td>"
        f"<td>{html.escape(slot.payout_date)}</td>"
        f"<td>{html.escape(slot.status)}</td></tr>"
        for slot in rotation_schedule()
    )
    cycles = "".join(
        "<tr><td>Cycle {cycle}</td><td>{collected}</td>"
        "<td>{expected}</td><td>{paid_out}</td>"
        "<td>{recipients}</td><td>{owing}</td></tr>".format(
            cycle=status.cycle,
            collected=format_naira(status.collected),
            expected=format_naira(status.expected),
            paid_out=format_naira(status.paid_out),
            recipients=html.escape(", ".join(status.recipients)
                                   or "nobody"),
            owing=html.escape(", ".join(status.owing) or "nobody"),
        )
        for status in (cycle_status(c) for c in cycles_completed())
    )
    return f"""<hr>
<h2>Payout rotation calendar</h2>
<p>One member takes the whole pot each cycle, in this order. Each
member gets the pot exactly once.</p>
<table>
<tr><th>Cycle</th><th>Recipient (DEMO)</th><th>Pot</th>
<th>Payout date</th><th>Status</th></tr>
{rows}
</table>
<h3>What actually happened, cycle by cycle</h3>
<table>
<tr><th>Cycle</th><th>Collected</th><th>Expected</th><th>Paid out</th>
<th>Recipient(s)</th><th>Owing</th></tr>
{cycles}
</table>"""


def _audit_html() -> str:
    report = audit_ledger()
    if report.clean:
        body = "<p class=\"ok\">No discrepancies found — the ledger balances.</p>"
    else:
        body = "".join(
            f'<div class="flag"><b>[{html.escape(flag.flag_type)}]</b> '
            f"(cycle {flag.cycle})<br>"
            f"{html.escape(flag.detail)}</div>"
            for flag in report.flags
        )
    return f"""<hr>
<h2>Audit report</h2>
<p>Checked {report.entries_checked} ledger entries across
{report.cycles_checked} cycles. Pot per cycle:
{format_naira(report.pot_per_cycle)}. Total contributed (recorded):
{format_naira(report.total_contributed)} | Total paid out (recorded):
{format_naira(report.total_paid_out)}.</p>
<p><b>{len(report.flags)} discrepancy flag(s)</b></p>
{body}
<h3>What to do</h3>
<ul>
<li>A missing contribution should be paid, or the group should agree
in writing how it is handled.</li>
<li>A duplicate entry should be struck from the ledger, with the
correction itself recorded as a new entry.</li>
<li>A payout that does not match the pot, and a member paid twice,
need the treasurer to explain the difference and the group to agree
the fix — before the next cycle.</li>
<li>This is DEMO data: the flags above are fictional examples, not
findings about any real group or person.</li>
</ul>"""


def _ledger_html() -> str:
    rows = "".join(
        f"<tr><td>{html.escape(entry.entry_id)}</td>"
        f"<td>{html.escape(entry.timestamp)}</td>"
        f"<td>{entry.cycle}</td>"
        f"<td>{html.escape(entry.kind)}</td>"
        f"<td>{html.escape(entry.member)}</td>"
        f"<td>{format_naira(entry.amount)}</td>"
        f"<td>{html.escape(entry.note)}</td></tr>"
        for entry in DEMO_LEDGER
    )
    return f"""<hr>
<h2>Full ledger</h2>
<p>Every contribution and payout, timestamped, in entry order.</p>
<table>
<tr><th>Entry</th><th>Timestamp</th><th>Cycle</th><th>Type</th>
<th>Member (DEMO)</th><th>Amount</th><th>Note</th></tr>
{rows}
</table>"""


def _content(view: str, member: str) -> str:
    if view == "member":
        return _member_html(member)
    if view == "rotation":
        return _rotation_html()
    if view == "audit":
        return _audit_html()
    if view == "ledger":
        return _ledger_html()
    return _summary_html()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        query = urllib.parse.parse_qs(
            urllib.parse.urlsplit(self.path).query)

        def get(name: str, default: str = "") -> str:
            return query.get(name, [default])[0].strip()

        view = get("view", "summary") or "summary"
        member = get("member", member_names()[0])
        self._send(PAGE_HTML.format(
            member_options=_member_options(member),
            content=_content(view, member),
        ))


def main() -> None:
    parser = argparse.ArgumentParser(description="CoopSave web UI")
    parser.add_argument("--port", type=int, default=8016)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
