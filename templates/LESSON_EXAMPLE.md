# Worked lesson example — secant slope

Status: original proposed fixture/creative example. It is not a generated or published video and has no measured duration. The exact mathematics below is independently checkable; the storyboard/narration remain editorial proposals.

## Concept and prerequisites

Concept ID: `math.calc.derivative.secant-slope`, revision 1. Objective: compute average rate of change between two stated points and interpret it as a secant slope. Prerequisite stubs: `math.functions.evaluate`, `math.coordinate.slope`, `math.arithmetic.rational`. Next concept: `math.calc.derivative.tangent-intuition`.

Given function: f(x)=x² on real x. Example points are x=1 and x=3. Do not call this secant slope the derivative at either endpoint.

## Independent math key

| ID | Claim | Exact check |
|---|---|---|
| c1 | f(1)=1 | 1²=1 |
| c2 | f(3)=9 | 3²=9 |
| c3 | Secant slope on [1,3] is 4 | (9−1)/(3−1)=8/2=4 |
| c4 | f(2)=4 | 2²=4 |
| c5 | Checkpoint slope on [1,2] is 3 | (4−1)/(2−1)=3/1=3 |
| c6 | Vertical change on [1,3] is 8 | 9−1=8 |
| c7 | Horizontal change on [1,3] is 2 | 3−1=2, which is nonzero |

The geometric definition “average change in y divided by change in x” is an editorial/conceptual review item. The graph is constructed from the given polynomial and exact points, with trusted plotting code. Unit tags are dimensionless in this fixture.

## Illustrative structured math fragment

This is a valid JSON fragment showing the proposed representation. It is **not a complete LessonPlan**; M0 materializes a complete strict fixture with the remaining required fields from DATA_CONTRACTS.

```json
{
  "expression_table": {
    "fx": {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2},
    "one": {"op": "integer", "value": 1},
    "two": {"op": "integer", "value": 2},
    "three": {"op": "integer", "value": 3},
    "four": {"op": "integer", "value": 4},
    "nine": {"op": "integer", "value": 9},
    "eight": {"op": "integer", "value": 8},
    "rise_1_3": {"op": "add", "args": [{"op": "integer", "value": 9}, {"op": "integer", "value": -1}]},
    "run_1_3": {"op": "add", "args": [{"op": "integer", "value": 3}, {"op": "integer", "value": -1}]},
    "secant_1_3": {
      "op": "mul",
      "args": [
        {"op": "add", "args": [{"op": "integer", "value": 9}, {"op": "integer", "value": -1}]},
        {"op": "rational", "numerator": 1, "denominator": 2}
      ]
    },
    "secant_1_2": {
      "op": "add",
      "args": [{"op": "integer", "value": 4}, {"op": "integer", "value": -1}]
    }
  },
  "given_expression_refs": ["fx"],
  "claims": [
    {"claim_id": "c1", "claim_type": "evaluation", "expression_ref": "fx", "substitutions": {"x": "one"}, "expected_ref": "one", "domain_ref": "real_x"},
    {"claim_id": "c2", "claim_type": "evaluation", "expression_ref": "fx", "substitutions": {"x": "three"}, "expected_ref": "nine", "domain_ref": "real_x"},
    {"claim_id": "c3", "claim_type": "equality", "lhs_ref": "secant_1_3", "rhs_ref": "four", "domain_ref": "real_x"},
    {"claim_id": "c4", "claim_type": "evaluation", "expression_ref": "fx", "substitutions": {"x": "two"}, "expected_ref": "four", "domain_ref": "real_x"},
    {"claim_id": "c5", "claim_type": "equality", "lhs_ref": "secant_1_2", "rhs_ref": "three", "domain_ref": "real_x"},
    {"claim_id": "c6", "claim_type": "equality", "lhs_ref": "rise_1_3", "rhs_ref": "eight", "domain_ref": "real_x"},
    {"claim_id": "c7", "claim_type": "equality", "lhs_ref": "run_1_3", "rhs_ref": "two", "domain_ref": "real_x"}
  ]
}
```

Here substitution values are expression references. The complete fixture declares symbol x and the `real_x` domain context. A denominator such as 3−1 must be independently verified nonzero before it is normalized to the rational 1/2; a generic parser must not treat this fragment as permission to divide by arbitrary expressions.

## Proposed script and storyboard

| Scene | Narration | Trusted visual intent | Bindings |
|---|---|---|---|
| s1 | “How steep is this curve between one and three?” | Heading; axes and f(x)=x²; highlight x interval | Given fx; conceptual review |
| s2 | “The points are one, one and three, nine. Connect them with a secant line.” | Reveal exact points and secant; label coordinates | c1, c2 |
| s3 | “The height changes by eight. The horizontal distance is two. Eight divided by two gives an average slope of four.” | Rise/run braces; equation in steps, no caption overlap | c3, c6, c7 |
| s4 | “Now try one to two. What is the average slope? It is three. Next, bring the points closer.” | New point at (2,4), thinking pause, answer reveal, next concept label | c4, c5; conceptual next-step review |

Intermediate values eight and two are explicitly bound by c6/c7; they are not validated merely because c3 returns four. The normalized secant expression also needs a trusted semantic check that its numerator/denominator come from the stated function values and distinct x coordinates, not an unrelated expression that happens to equal four. The complete fixture preserves those source references. Displayed coordinate values and checkpoint answer must agree with the independent math key.

Reserve a genuine checkpoint pause and measure actual speech before resolving duration. If this script is too long under the canonical target, split/rewrite it; do not assign a fictitious exact runtime. Avoid a cramped six-equation screen. The last phrase previews the next reel without claiming the secant already equals a tangent.

## Example review items

- Does the line pass through exactly the labeled curve points?
- Do the rise/run annotations match the horizontal and vertical axis scales?
- Is “average slope” clearly distinguished from a point derivative?
- Is the prompt visible long enough before the answer appears?
- Are the final rendered equations/captions readable in the phone preview?
- Does the next link resolve to the intended concept ID without requiring prior-post context?

## Deliberately failing variants

Claim c3 equals five: `false`. Points with identical x values but a claimed finite secant slope: reject. A model-provided `__import__` or raw LaTeX input: schema/policy rejection. A polynomial degree beyond supported bounds: `unsupported` or structural rejection, never a pass. A missing prerequisite ID: graph failure. A fixture with no actual media: blocked capability, not ready_for_review.
