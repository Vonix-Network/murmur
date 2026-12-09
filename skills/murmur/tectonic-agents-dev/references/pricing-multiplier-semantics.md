# Pricing multiplier semantics and fairness review

Use this reference whenever Tecton pricing is discussed in terms of a multiplier, bundle size, API cost, or customer fairness. The durable rule is to separate **customer price**, **credit face value**, **upstream-cost allowance**, and **gross margin** before evaluating a proposal.

## Canonical meanings

In the current Tecton wallet model:

```text
face_value_usd = included_credits × credit_value_usd
upstream_cost_allowance_usd = face_value_usd ÷ billing_multiplier
gross_profit_before_overhead = plan_price_usd − upstream_cost_allowance_usd
gross_margin_before_overhead = gross_profit_before_overhead ÷ plan_price_usd
```

The multiplier is the **face-value-to-upstream-cost ratio**. It is not automatically “customer price divided by API cost,” and it is not a discount percentage. Always state the numerator and denominator in prose and show the reverse calculation when the owner is exploring a new structure.

## Worked examples

For a `$200` plan with `20,000` credits at `$0.01` each:

```text
face value = 20,000 × $0.01 = $200
at 1.5×: upstream allowance = $200 ÷ 1.5 = $133.33
profit before Stripe/infra = $200 − $133.33 = $66.67
gross margin before Stripe/infra = 33.33%
```

If the intent is to cover `$200` of underlying API cost at `1.5×`, the face value must be `$300`. Charging only `$200` for that allowance leaves **0% gross margin before all overhead**; charging `$199` is already negative.

A statement such as “$150 for $200 of API cost” is `0.75×` cost recovery and loses `$50` before overhead. A `$150` plan at `1.5×` can safely fund at most `$100` of upstream cost, unless another explicit revenue source covers the difference.

## Fairness/profitability review procedure

1. Normalize every proposal into: plan price, included credits, credit value, multiplier, top-up price, and expected usage mix.
2. Compute face value, upstream-cost allowance, gross profit, and gross margin at full included-credit burn.
3. Add Stripe/payment costs, fixed tenant infrastructure, support, refunds, and premium-model concentration before calling a plan profitable.
4. Compare customer effective dollars per upstream dollar across tiers. The value curve should improve monotonically with higher commitment; do not judge fairness from multipliers alone.
5. Prefer increasing credit quantities or adjusting bundle sizes to improve customer value while preserving a tested margin floor. Lowering multipliers without shrinking the bundle can create a loss; shrinking the bundle without explaining it can create an expectation trap.
6. Test both the normal mix and adverse Sol/Opus-heavy usage. Keep PAYG, subscriptions, annual discounts, rollover, refunds, and grandfathering in the same model.
7. Present the result with explicit labels: **customer pays**, **face value**, **upstream-cost allowance**, **gross profit**, and **gross margin before overhead**.

## Tecton decision captured from the review

The proposed `2.5× entry → 1.5× top` compression was rejected for the existing bundles because it produced approximately `11%` Starter margin and negative Pro margin at full burn. The fairer lever was to retain the tested `4.0× → 2.5×` multiplier ladder and improve value through bundle quantities, with the review proposing Operator `15,000` and Pro `32,000` credits. Those numbers remain candidates until encoded, tested, and separately accepted; this reference does not authorize billing or production changes.

Policy checks that belong beside every future bundle change: Free/PAYG-only disclosure, credit expiry, refunds, transferability, payment-processing floors, wallet-float liability, annual-discount stacking, and grandfathering of existing subscribers.
