# Verification protocol · axial-stress-v1

## Scope

For a positive cross-sectional area A in mm² and axial force F in N, the mean normal stress is σ = F/A in MPa. The calculation says nothing about local stress concentrations, stability, material failure, calibration or code compliance. Inputs are assumed to carry the stated units. The fixture is manufactured for testing.

The decimal check accepts a reported value R exactly when |R A − F| ≤ 0.005 A. This is an inclusive rounding check. It is separate from uncertainty propagation. Protocol values use decimal strings with at most 32 characters and magnitude below 10¹³, either zero or at least 10⁻¹². Python uses 80-digit decimal intermediate arithmetic for the protocol and 50 digits for display discrepancies. The page compares the original decimal literals using scaled integers and displays approximate binary64 values.

## First-order standard uncertainty

For y = a / b, set p = u(a)/b and q = −y u(b)/b. With correlation ρ the standard uncertainty is

    u(y) = sqrt(p² + q² + 2ρpq)
         = hypot(p + ρq, sqrt((1 − ρ)(1 + ρ)) q).

The CSV protocol assumes ρ = 0. For the first fixture row this gives hypot(0.06, −0.08) = 0.10 MPa. Both the CLI and the interactive ratio form accept −1 ≤ ρ ≤ 1. The independent-input command uses the Euclidean norm of the gradient times the input standard uncertainties term by term. Gradient entries must be supplied at the point of evaluation. There is no automatic differentiation.

The heuristic |b| ≤ 3u(b) raises a warning. Even beyond this cutoff, linearization can be unreliable. Binary64 underflow, ill conditioning or strongly nonlinear response need independent review. The displayed standard uncertainty is not a coverage interval. See [NIST Technical Note 1297, Appendix A](https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-appendix-law-propagation-uncertainty).

## Units and constants

Operators are explicit * and /, evaluated left to right. Exponents are signed integers from −12 through 12 using ^. Use kg*m/s^2, not implicit multiplication or parentheses. The base dimensions are kg, m, s, A, K, mol and cd. Supported symbols also include 1, sr, Hz, N, Pa, J, W, C, V, Ohm, F, Wb, T, H, L, g, min and h. For allowed prefixes see the short registry in peakverify/units.py. Conversion factors are rational, rounded to 34 significant decimal digits at output. Equal dimensions do not imply equal physical meaning.

The SI-2019 snapshot uses the seven [BIPM defining constants](https://www.bipm.org/en/measurement-units/si-defining-constants). K_cd applies at 540 THz. The steradian is dimensionless here. dnu_Cs is the unperturbed ground-state hyperfine transition frequency of caesium-133. The independent [IAU 2012 Resolution B2](https://www.iau.org/static/resolutions/IAU2012_English.pdf#page=3) snapshot defines the astronomical unit as exactly 149,597,870,700 m. Unknown editions fail rather than silently falling back. The exact definition can have an inexact representation after conversion.

## Files and trust

A successful audit writes source.csv (original bytes), report.json (results), figure.svg (plotted coordinates) and manifest.json (SHA-256 of the first three). The printed digest covers the manifest. Retain it independently. Verification rebuilds the three derived files from the current source and compares exact bytes, including the manifest. It checks only the four defined filenames, ignores unrelated files, and rejects symbolic links for these inputs. A modified source invalidates the derived files. A fully regenerated replacement may be self-consistent and still disagree with a prior trusted anchor. Matching hashes do not establish authorship. Different toolkit versions or numeric runtimes may require the original environment to reproduce bytes.

The general compare command makes pass/fail decisions on exact decimal fractions. The printed error and limit may be rounded to 50 significant digits.

The local checks require no network. [Crossref metadata lookup](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) is optional and limited to ASCII DOI patterns. It checks that the returned identifier matches. It cannot establish scientific validity, retraction status, full-text rights or the correctness of a citation. The automated tests use simulated HTTP responses.
