# Relay · Order routing

Four of 18 orders are on hold. One is missing its amount. What changes if an operator corrects just that order?

**[Try the live demo](https://drkmtr1.github.io/relay-workflow/)** · **[See the sample order report](https://drkmtr1.github.io/relay-workflow/example.html)** · [Source](index.html) · [Tests](test.py)

Select **Invalid data** to inspect R-1040. Choose **Correct order**, enter 450 as the missing amount and preview the routing change before applying it.

The simulated run reconciles 15 orders ready for dispatch and three held for review, totaling $21,138. No orders are sent.

*AI-assisted portfolio demo using synthetic data. Files are processed in your browser.*

[![Order routing flow showing 14 orders ready for dispatch and four in review](preview.webp)](https://drkmtr1.github.io/relay-workflow/)

## Try a policy change

Open `index.html` in a current browser. There is no server, account or installation step.

The sample contains $7,680 on hold plus one unpriced record. Select a reason below the flow to focus the matching rows. The reason groups are exclusive. An unpaid order over the limit appears under **Limit + unpaid**, and a validation error takes priority over either policy condition.

1. Select **Review**. Four of the 18 sample orders are on hold. Choose R-1042 to see why its $2,700 amount crosses the $2,500 limit.
2. Choose **Edit rules** and raise the threshold to 3000. Before committing, the preview shows R-1042 moving from Review to Dispatch, a $2,700 increase in dispatch value. Cancel to leave the run untouched or apply to reduce the review queue to three orders.
3. Select **Validate data**. R-1040 has a missing amount and cannot bypass validation. Choose **Correct order** in the trace, enter 450 as the sample amount, preview the result and select **Correct and run**.
4. Select **Review** and download **Review CSV** for the two remaining holds. Check **Run JSON** to reconcile all 18 orders.
5. Open **History** and restore run 1. The original amount, payment policy, input and four holds return as a new run. You can restore the corrected batch again.

**Run batch** repeats the current input and rules. Route changes are counted against the previous run only when the input is identical. **History** holds up to 20 runs in memory, newest first. **Reset demo** and reloading clear this history and restore the original sample.

## Hand off a queue

- **Report** downloads a self-contained, printable HTML handoff for the whole run. Open the file in a browser to review queue reconciliation, policy, unresolved orders, next steps and corrections. Use the browser print command for paper or PDF.
- **Run JSON** includes the complete current batch, a timestamp, rules, individual corrections, validation details and, when applicable, the run number used for restoration.
- **All CSV**, **Dispatch CSV**, **Review CSV** and **Invalid CSV** reflect the active filter. You can also download just a selected reason. Each exported row includes the source record position, route, reasons and policy. Invalid rows are a subset of Review. Dollar totals sum the displayed rows with parseable amounts, including any duplicate rows. Unpriced rows are counted separately.
- CSV fields are quoted. Embedded line breaks become spaces and nulls are removed. Formula-like values beginning with `=`, `+`, `-`, `@` or their full-width equivalents, even after invisible prefixes, receive a leading apostrophe. Use text import for ID columns to preserve leading zeros. Use the JSON report for normalized values without spreadsheet guards.

## Bring a sample CSV

Select **Import orders** to paste text or choose a UTF-8 file. The header and column order must match.

```csv
order_id,customer,amount,payment
A-01,"West, Inc.",3000.00,paid
A-02,River Works,125.50,unpaid
A-03,Cedar Co.,49.95,paid
```

- Maximum 500 orders and 256 KiB. The parser handles quoted commas, escaped double quotes and quoted newlines. It trims outer whitespace, skips blank lines and rejects malformed input before replacing the batch.
- Order IDs are case-sensitive. All copies of a duplicate ID go to review. The customer field must be nonempty.
- Amounts are positive USD decimals with up to nine whole digits and two fractional digits. Omit thousands separators and currency symbols. Comparisons use integer cents. The exported `amount` is the trimmed source string, `value` is cents or null for unparseable input, and `record` is the one-based data record position.
- Payment accepts paid or unpaid, ignoring case. By default, unpaid orders and amounts at or above the limit go to review. Invalid orders always go to review and skip business rules.

## How corrections work

**Correct order** is available on held rows. Changes are validated against the entire batch before saving. Resolving one duplicate ID can release a second order, so the preview shows related records too. The editor replaces the selected data row in a working copy with quoted, normalized fields. It never writes to the original file. Verify any payment or price change independently.

Corrections are tracked across rule changes, reruns and restoration of that batch. Importing a different CSV starts a separate correction history. A correction log is a session aid, not a tamper-proof audit trail. Review reports and JSON before sharing because they can include prior field values.

## Scope and verification

Dispatch is a simulated queue. Relay sends no orders, contacts no services and does not retain a run history after reload. Downloads contain order data, so use sample data and handle downloads appropriately.

For regression tests, install Python 3 and run these commands in this directory.

```sh
python -m pip install playwright
python -m playwright install chromium
python test.py
```

Set `CHROMIUM_PATH` to use an existing Chromium executable. Tests exercise disjoint hold categories, individual and related record changes, report totals and escaping, threshold equality, preview and cancel, policy changes, replay, malformed headers, local file import, duplicate holds, escaped display, CSV formula guards, queue reconciliation, JSON readback, reversible history, the 20-run limit, reset and viewport widths from 320 to 1400 pixels.
