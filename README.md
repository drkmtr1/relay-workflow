# Relay · Order routing

Which orders can move forward, and which need a person to check them? Relay turns a CSV into two queues. Every decision opens into a trace showing what passed, what failed and why. The batch stays in your browser.

**[Try the live demo ↗](https://drkmtr1.github.io/relay-workflow/)**  ·  [View source](index.html)  ·  [Inspect tests](test.py)

[![Order routing flow showing 14 orders ready for dispatch and four in review](preview.webp)](https://drkmtr1.github.io/relay-workflow/)

## Try a policy change

Open `index.html` in a current browser. There is no server, account or installation step.

1. Select **Review**. Four of the 18 sample orders are on hold. Choose R-1042 to see why its $2,700 amount crosses the $2,500 limit.
2. Choose **Edit rules**. Raise the threshold to 3000 and apply. One order changes route. Three remain on hold.
3. Select **Validate data**. R-1040 has a missing amount and cannot bypass validation. Choose **Import orders**, put 450 between the two adjacent commas on that line and apply.
4. Select **Export run** to download a JSON report of the entire current batch, including errors, rule decisions and the policy in effect. Filters only change the view.

**Run batch** repeats the current input and rules. Route changes are counted against the previous run only when the input is identical. **Reset demo** restores the original sample.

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

## Scope and verification

AI-assisted portfolio demonstration with fictional records. Dispatch is a simulated queue. Relay sends no orders, contacts no services and does not retain a run history after reload. The JSON download contains the input records, so use sample data and handle downloads appropriately.

For regression tests, install Python 3 and run these commands in this directory.

```sh
python -m pip install playwright
python -m playwright install chromium
python test.py
```

Set `CHROMIUM_PATH` to use an existing Chromium executable. Tests exercise threshold equality, rule changes, replay, malformed headers, local file import, duplicates, escaped display, JSON readback and viewport widths from 320 to 1400 pixels.
