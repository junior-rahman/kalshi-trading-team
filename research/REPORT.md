# Calibration report

_Updated 2027-01-01 20:39 UTC_

```

==============================================================
  variant: blind    settled markets: 20
  recorded: 143    awaiting settlement: 123
==============================================================

Forecast accuracy (lower is better)
  model  Brier 0.0726   log loss 0.2491
  market Brier 0.0714   log loss 0.2513

Paired difference (market Brier minus model Brier)
  mean -0.0011  stderr 0.0024  t -0.48

Calibration of the model
  bucket             n   predicted   realised
  0.0 - 0.2          3       0.040      0.000
  0.2 - 0.4          3       0.240      0.000
  0.4 - 0.6          5       0.514      0.800
  0.6 - 0.8          2       0.730      1.000
  0.8 - 1.0          7       0.967      1.000

Hypothetical P&L  (edge >= 0.10, confidence >= 0.00)
  no signals cleared the thresholds

--------------------------------------------------------------
  VERDICT: too early. 20 settled, want 100+.
--------------------------------------------------------------

```
