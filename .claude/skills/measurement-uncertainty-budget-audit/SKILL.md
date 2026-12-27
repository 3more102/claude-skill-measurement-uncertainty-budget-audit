---
name: measurement-uncertainty-budget-audit
description: Audit an explicitly normalized independent linear measurement uncertainty budget using standard uncertainty contributions, sensitivity coefficients, exact variance and a caller-declared expanded-uncertainty limit. Use for local engineering calculation checks, not for estimating measurement accuracy or certifying equipment.
---
# Measurement uncertainty budget audit

1. Confirm the caller's output unit, input standard uncertainties, corresponding linear sensitivity coefficients, coverage factor, independence confirmation and intended limit. Read [manifest schema](references/manifest.md). Do not infer unit conversions, independence, uncertainty distributions, or coverage probability. Correlated terms and nonlinear models are unsupported.
2. Run `python3 <this-skill-directory>/scripts/audit.py <caller-selected-manifest.json>`. It computes each signed contribution cᵢuᵢ, variance (cᵢuᵢ)², root-sum-square, and expanded uncertainty k·RSS. All variance arithmetic and limit decisions are exact rational operations; square-root display is approximate.
3. Interpret exit 0 as within the declared limit with positive combined variance; 1 as above that limit; 2 as malformed/unsupported input; 3 as review required (no declared limit or zero variance). Explain dominant variance contributions by positional index, and report the approximate RSS and expanded value in the declared output unit.
4. State what is not established: model completeness, metrological traceability, distribution or confidence level, independence in reality, accuracy, certification, regulatory/safety compliance. Do not claim that k=2 necessarily yields 95% coverage. Do not modify or transmit engineering data without separate direction.

Only the explicit local budget is evaluated; no external measurements are taken.
