# Homepage Checkout Nudge

*Window:* 2026-01-01 → 2026-01-07
*Assignment unit:* `user_id`

## Data quality
- Rows: 1986
- Users: 1200
- Sessions: 1986
- Assignment integrity: PASS
- SRM p-value: 0.86249 (alpha=0.001)

## Overall results
| Metric | Control | Treatment | Diff (T-C) | Rel uplift | CI low | CI high | p-value | q (BH-FDR) | Method |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| conversion_rate | 0.1277 | 0.1156 | -0.0121 | -0.0949 | -0.0491 | 0.0249 | 0.5209 | 0.6945 | diff_in_proportions_ztest |
| revenue_per_user | 7.9120 | 8.2818 | 0.3698 | 0.0467 | -2.2214 | 3.3559 | 0.7775 | 0.7775 | cuped+bootstrap_diff_means |
| bounce_rate | 0.3397 | 0.3572 | 0.0175 | 0.0516 | -0.0244 | 0.0594 | 0.4127 | 0.6945 | diff_in_proportions_ztest |
| time_on_site_sec | 78.18 | 76.84 | -1.3437 | -0.0172 | -4.1902 | 1.4680 | 0.3150 | 0.6945 | bootstrap_diff_means |

## Results by segment
| Segment | Value | Metric | Diff (T-C) | Rel uplift | p-value | q (BH-FDR) | N control | N treatment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| device | desktop | conversion_rate | 0.0198 | 0.1505 | 0.5299 | 0.6971 | 251 | 238 |
| device | desktop | revenue_per_user | 3.4118 | 0.4248 | 0.2050 | 0.6350 | 251 | 238 |
| device | desktop | bounce_rate | 0.0120 | 0.0485 | 0.6971 | 0.6971 | 405 | 394 |
| device | desktop | time_on_site_sec | -2.3313 | -0.0273 | 0.3175 | 0.6350 | 405 | 394 |
| device | mobile | conversion_rate | -0.0331 | -0.2646 | 0.1559 | 0.6235 | 352 | 359 |
| device | mobile | revenue_per_user | -1.6360 | -0.2091 | 0.3550 | 0.6833 | 352 | 359 |
| device | mobile | bounce_rate | 0.0187 | 0.0464 | 0.5125 | 0.6833 | 590 | 597 |
| device | mobile | time_on_site_sec | -0.5034 | -0.0069 | 0.8400 | 0.8400 | 590 | 597 |
| channel | ads | conversion_rate | 0.0796 | 0.8036 | 0.0956 | 0.1911 | 101 | 112 |
| channel | ads | revenue_per_user | 7.3598 | 1.1503 | 0.0675 | 0.1911 | 101 | 112 |
| channel | ads | bounce_rate | -0.0734 | -0.1813 | 0.1582 | 0.2109 | 163 | 181 |
| channel | ads | time_on_site_sec | -0.5234 | -0.0066 | 0.8675 | 0.8675 | 163 | 181 |
| channel | direct | conversion_rate | -0.0101 | -0.0949 | 0.7664 | 0.9298 | 159 | 155 |
| channel | direct | revenue_per_user | -0.9041 | -0.1502 | 0.7275 | 0.9298 | 159 | 155 |
| channel | direct | bounce_rate | -0.0037 | -0.0098 | 0.9298 | 0.9298 | 266 | 258 |
| channel | direct | time_on_site_sec | -1.4176 | -0.0183 | 0.6650 | 0.9298 | 266 | 258 |
| channel | seo | conversion_rate | -0.0249 | -0.1967 | 0.3627 | 0.4836 | 277 | 266 |
| channel | seo | revenue_per_user | -0.7109 | -0.0915 | 0.6975 | 0.6975 | 277 | 266 |
| channel | seo | bounce_rate | 0.0800 | 0.2861 | 0.0100 | 0.0399 | 447 | 456 |
| channel | seo | time_on_site_sec | -2.1861 | -0.0277 | 0.3000 | 0.4836 | 447 | 456 |
| country | CA | bounce_rate | 0.0833 | 0.3252 | 0.1317 | 0.2634 | 121 | 162 |
| country | CA | time_on_site_sec | -2.8654 | -0.0353 | 0.4750 | 0.4750 | 121 | 162 |
| country | FR | bounce_rate | -0.0180 | -0.0449 | 0.7873 | 0.8575 | 102 | 112 |
| country | FR | time_on_site_sec | -0.7742 | -0.0099 | 0.8575 | 0.8575 | 102 | 112 |
| country | US | conversion_rate | 0.0178 | 0.1525 | 0.4721 | 0.7500 | 359 | 356 |
| country | US | revenue_per_user | 2.2117 | 0.2809 | 0.2725 | 0.7500 | 359 | 356 |
| country | US | bounce_rate | 0.0078 | 0.0225 | 0.7789 | 0.7789 | 598 | 582 |
| country | US | time_on_site_sec | -1.0578 | -0.0136 | 0.5625 | 0.7500 | 598 | 582 |
