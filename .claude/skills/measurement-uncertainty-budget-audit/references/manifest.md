# measurement-uncertainty-budget-v1

One UTF-8 JSON object with exactly:

* schema: "measurement-uncertainty-budget-v1"
* model: "independent-linear"
* independence_confirmed: literal JSON true. The caller declares the normalized terms are mutually independent; no correlation is inferred.
* output_unit: caller-declared exact unit label.
* coverage_factor: positive decimal string k.
* max_expanded_uncertainty: nonnegative decimal string, or null for calculation only.
* contributions: nonempty array. Each record has exactly id (unique), standard_uncertainty (nonnegative decimal string uᵢ), sensitivity (signed decimal string cᵢ), contribution_unit (must exactly match declared output unit).

The caller supplies input uncertainties already expressed as standard (not expanded) uncertainties in the corresponding input units, and sensitivity coefficients such that their product has the declared output unit. The checker cannot establish those coefficient dimensions; it verifies only the declared contribution-unit labels. No automatic unit conversion, distribution modeling, covariance, correlations, effective degrees of freedom, coverage probability or nonlinear propagation. Additional fields, including covariance/correlation, are invalid. IDs and unit labels are trimmed printable strings 1–200 characters. Numeric strings preserve supplied decimal values; at most 40 mantissa digits and absolute exponent 100, ordinary decimal or E notation, no fractions, whitespace, NaN or Infinity.

Exact rational arithmetic computes signed zᵢ=cᵢuᵢ and vᵢ=zᵢ², total variance V=sum(vᵢ), variance fractions vᵢ/V, combined standard uncertainty sqrt(V), and expanded uncertainty k sqrt(V). The gate compares k²V with the square of the declared limit using exact fractions; equality passes for positive V. Signed coefficients never cancel independent variances. Square-root displays use 50-digit Decimal working precision and scientific notation with 40 significand digits (approximation only, not a guaranteed rounding of every last digit). Exact squared values are returned as numerator/denominator decimal integer strings. Largest-variance indices include ties; zero total variance is flagged REVIEW rather than assuming perfect measurement. Fraction of variance is null if V=0. Numeric positions are 1-based; input IDs are not echoed.

PASS/0: positive V and expanded uncertainty at or below supplied limit. FAIL/1: above declared limit. INVALID/2: unreadable, malformed or unsupported manifest. REVIEW/3: no max limit or zero V. Results establish only arithmetic consistency of supplied terms, not true measurement uncertainty, validity, metrological traceability, accuracy, certification or operational safety.

Bounded: 2,000,000 input bytes, 5000 contributions, bounded numeric strings and labels. Selected regular local file only, no leaf symlink, no adversarial concurrent snapshot guarantee. No network or file mutation. Duplicate JSON keys and nonfinite constants invalid.
