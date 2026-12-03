# Parity Testing Against a Legacy Implementation

## The situation

- The ERP rejected converted sales journals as out of balance.
- The client expected a specific control total and kept flagging individual lines.
- Nobody was sure which of several legacy scripts defined the "correct" output.
- The Python conversion had been written from a draft and had **drifted** from the legacy **Perl converter** that production actually used.

## Method

1. **Find the real reference.** Get the production Perl converter, not a draft or a copy someone remembered.
2. **Run it in a sandbox.** I stubbed out a debug-only module the script imported so it would run outside its normal environment, then ran it on the same input files to produce **ground-truth output**.
3. **Diff, don't eyeball.**
   ```bash
   diff <(python convert.py sample.xml) perl_output.txt
   md5sum python_output.txt perl_output.txt
   ```
4. **Port rule for rule.** Every difference got traced to a specific rule in the Perl code and re-implemented exactly:
   - full location and route tables (only 12 of ~30 had been mapped)
   - merchandise posted to its own revenue account
   - coupons + discounts combined into one line, and upcharges + environmental fees combined into one line
   - route AR posted to the route's own cost center
   - route day-suffixes stripped from descriptions
   - statistical piece counts included in the header control total
   - LF line endings
5. **Remove the safety nets that hid bugs.** The catch-all suspense account and the default center were deleted. Unmapped data now produces a warning instead of a quiet wrong post.
6. **Repeat until the hashes match.** The final rewrite produced output **byte-for-byte identical** to production: same MD5, 421 lines, 0 warnings.

## Reconciling the client's comparison

The client's own TEST-vs-LIVE spreadsheet compared 432 lines (345 matching, 76 not). Instead of fixing the flagged lines one at a time, I grouped the mismatches into **remap rules** (account corrections and center corrections). Each rule covered a whole family of lines.

## What parity revealed

The expected control total turned out to come from a **different, larger export** than the file being converted. Even the production Perl, run on this source file, produced a smaller total. That would never have been provable without a ground-truth reference: the fix was to get the matching export, not to change the converter.

## Takeaways

- Test against the implementation production trusts, not against a spec someone remembers.
- MD5 equality is a clear pass/fail standard that everyone, including non-engineers, can verify.
- A catch-all account hides bugs. Failing loudly on unknown input is safer for accounting data.
