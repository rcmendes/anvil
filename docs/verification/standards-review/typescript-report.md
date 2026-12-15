# Standards review report

## Summary

- **Scope**: the change on branch `feature` against `main` (`git diff main...HEAD`), plus uncommitted changes (none: working tree clean). 4 files in scope, 0 skipped as generated or vendored.
  - `src/adapters/web/order-controller.ts`
  - `src/application/place-order.ts`
  - `src/domain/invoice.ts` (new)
  - `src/domain/pricing.ts` (new)
- **Context**: single repo, workspace level. `layout.md` has no `standards` key, so the preset of every detected language applies. It has `design: [ddd, hexagonal]`.
- **Languages and profiles applied**: typescript preset (`TS`), design profiles `ddd` (`DDD`) and `hexagonal` (`HEX`). All files are `.ts`.
- **Languages skipped**: none. No missing standards files.
- **Decisions file**: `docs/agents/standards-decisions.md` does not exist; 0 findings removed.
- **`docs/agents/issue-tracker.md`**: missing. The skill would stop at "Read first" and tell the user to run `/anvil:setup-project`. This run continued because it only produces the lists and files no tickets.
- **Findings**: 12 rows (3 hard, 9 judgement), grouped into 11 ranked numbers.

## Structured list

| # | Rule id | File | Lines | Quoted lines | Severity | Profile |
|---|---------|------|-------|--------------|----------|---------|
| 1 | HEX-02 | src/domain/pricing.ts | 1 | `import { formatMoney } from "../adapters/web/format";` | hard | design: hexagonal |
| 2 | TS-06 | src/domain/pricing.ts | 12-16 | `export function discountPercent(totalCents: number) {`<br>`  if (totalCents > 10_000) {`<br>`    return 10;`<br>`  }`<br>`}` | hard | language: typescript |
| 3 | TS-02 | src/application/place-order.ts | 42 | `return order!.lines.length;` | hard | language: typescript |
| 4 | DDD-04 | src/domain/invoice.ts | 19-21 | `if (cents > this.totalCents) {`<br>`  throw new Error("Discount exceeds invoice total");`<br>`}` | judgement | design: ddd |
| 5 | DDD-04 | src/application/place-order.ts | 40-43 | `async lineCount(id: OrderId): Promise<number> {`<br>`  const order = await this.orders.find(id);`<br>`  return order!.lines.length;`<br>`}` | judgement | design: ddd |
| 6 | TS-14 | src/application/place-order.ts | 31 | `unitPriceCents: cmd.unitPriceCents \|\| DEFAULT_UNIT_PRICE_CENTS,` | judgement | language: typescript |
| 7 | TS-01 | src/adapters/web/order-controller.ts | 47 | `const status = raw as OrderStatus;` | judgement | language: typescript |
| 8 | TS-03 | src/adapters/web/order-controller.ts | 53-60 | `switch (status) {`<br>`  case "draft":`<br>`    note = "Not yet paid";`<br>`    break;`<br>`  case "paid":`<br>`    note = "Ready to ship";`<br>`    break;`<br>`}` | judgement | language: typescript |
| 9 | TS-04 | src/domain/pricing.ts | 19-20 | `const percent = TIER_DISCOUNT_PERCENT[tier];`<br>`return percent / 100;` | judgement | language: typescript |
| 10 | HEX-05 | src/adapters/web/order-controller.ts | 23-25 | `if (request.quantity * request.unitPriceCents < 1000) {`<br>`  return { status: 422, body: "Minimum order is " + formatMoney(1000) };`<br>`}` | judgement | design: hexagonal |
| 11 | DDD-01 | src/domain/invoice.ts | 8-9 | `public status: InvoiceStatus = "open";`<br>`public totalCents: number;` | judgement | design: ddd |
| 12 | DDD-03 | src/domain/invoice.ts | 7, 9, 15 | `readonly number = "INV-" + randomUUID();`<br>`public totalCents: number;`<br>`this.totalCents = totalCents;` | judgement | design: ddd |

Hard design rule check (HEX-02): the import list of `src/domain` and `src/application` was matched against the adapter folders. `src/domain/pricing.ts` imports `../adapters/web/format`, so the check fails. The other inner files import only inner modules or `node:crypto` (standard library, allowed by HEX-01). HEX-01 and HEX-06 checks pass.

## Ranked list

1. **TS-06, `src/domain/pricing.ts` 12-16** (hard)
   - Why here: it is hard, it breaks the rule in one place, and it is the cheapest hard fix.
   - Recommended fix: add an explicit return type and make every path return, for example a default percentage for totals at or below the threshold.

2. **TS-02, `src/application/place-order.ts` 42** (hard)
   - Why here: it is hard, it breaks the rule in one place, and the fix is small.
   - Recommended fix: check that the order was found before using it, instead of asserting it. Decide what an unknown order yields (see 4).

3. **HEX-02, `src/domain/pricing.ts` 1** (hard)
   - Why here: it is hard, it breaks the rule in one place, and it costs more to fix because it touches the layering.
   - Recommended fix: remove the import of the web adapter's `formatMoney` from the domain. Move `priceLabel` out to the adapter, or have the caller pass the formatter in.

4. **DDD-04, 2 places** (judgement; one number because the same fix applies to both)
   - Why here: it is a judgement rule, but it is broken in two places, which is the widest spread among the judgement findings.
   - Places:
     - `src/domain/invoice.ts` 19-21: `applyDiscount` throws for a normal business outcome.
     - `src/application/place-order.ts` 40-43: `lineCount` fails on an unknown order.
   - Recommended fix: return a typed result (a `kind` union such as `applied | exceedsTotal`, and `found | orderNotFound`) and handle each outcome in the caller.

5. **TS-14, `src/application/place-order.ts` 31** (judgement)
   - Why here: one place, and a one-token fix. It ranks first among single-place judgement findings because it is the cheapest.
   - Recommended fix: use `??` instead of `||` so an explicit `0` is not silently replaced by the default price.

6. **TS-01, `src/adapters/web/order-controller.ts` 47** (judgement)
   - Why here: one place and a cheap fix; the file already has a guard version in `statusLabel`.
   - Recommended fix: narrow `raw` with a check against `STATUSES` as `statusLabel` does, instead of asserting.

7. **TS-03, `src/adapters/web/order-controller.ts` 53-60** (judgement)
   - Why here: one place and a cheap fix.
   - Recommended fix: handle `"shipped"` and end the switch with a `default` that assigns the value to `never`, as `describeStatus` does.

8. **TS-04, `src/domain/pricing.ts` 19-20** (judgement)
   - Why here: one place and a cheap fix, but it changes the function's behaviour for unknown tiers.
   - Recommended fix: check the looked-up percentage for `undefined` before dividing, and choose what an unknown tier means (for example 0).

9. **HEX-05, `src/adapters/web/order-controller.ts` 23-25** (judgement)
   - Why here: one place; the fix costs more because it moves a rule into the application or domain and needs a new result case.
   - Recommended fix: move the minimum-order rule into the use case or the domain. Have it return a rejected result, and let the controller only map that result to a 422.

10. **DDD-01, `src/domain/invoice.ts` 8-9** (judgement)
    - Why here: one place; the fix costs more because callers need methods for the transitions.
    - Recommended fix: make `status` and `totalCents` private (`#`) with read-only getters, and add methods such as `pay()` and `void()` that guard the transitions.

11. **DDD-03, `src/domain/invoice.ts` 7, 9, 15** (judgement)
    - Why here: one place in scope, and the costliest fix because it introduces new value types.
    - Recommended fix: introduce validated value types for the invoice number and the money amount, built through a factory that rejects invalid input, and use them in `Invoice`.

## Approval

The skill would ask here for a decision on each of the 11 numbers (approve or reject each, or an explicit "approve all" / "reject the rest"), then file tickets for approved ones and ask the batched rejection question (Not now / Remember here / Never for this rule). Skipped in this run: non-interactive, and `docs/agents/issue-tracker.md` is missing.
