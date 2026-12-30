from .contracts import Curriculum, LessonPlan


def secant_fixture():
    concept = "math.calc.derivative.secant-slope"
    prerequisites = ["math.functions.evaluate", "math.coordinate.slope", "math.arithmetic.rational"]
    next_id = "math.calc.derivative.tangent-intuition"
    concepts = []
    for cid in [*prerequisites, concept, next_id]:
        concepts.append({"id": cid, "kind": "concept", "title": cid.rsplit(".", 1)[-1].replace("-", " ").title(), "domain": "math", "objective": "Compute average rate of change between stated points" if cid == concept else "Reviewed prerequisite/next concept metadata stub", "support_status": ["metadata_reviewed"], "misconceptions": ["A secant slope need not be the derivative at an endpoint"] if cid == concept else []})
    curriculum = Curriculum.model_validate({"id": "math.pilot", "concepts": concepts, "edges": [*({"from_id": x, "to_id": concept, "relation": "prerequisite", "rationale": "Needed to interpret the example", "review_status": "reviewed"} for x in prerequisites), {"from_id": concept, "to_id": next_id, "relation": "next", "rationale": "Bring the points closer", "review_status": "reviewed"}]})
    integer = lambda n: {"op": "integer", "value": n}  # noqa: E731
    expressions = {name: integer(value) for name, value in [("one", 1), ("two", 2), ("three", 3), ("four", 4), ("eight", 8), ("nine", 9)]}
    expressions.update({"fx": {"op": "pow", "base": {"op": "symbol", "name": "x"}, "exponent": 2}, "rise": {"op": "add", "args": [integer(9), integer(-1)]}, "run": {"op": "add", "args": [integer(3), integer(-1)]}, "slope": {"op": "mul", "args": [{"op": "add", "args": [integer(9), integer(-1)]}, {"op": "rational", "numerator": 1, "denominator": 2}]}, "checkpoint_slope": {"op": "add", "args": [integer(4), integer(-1)]}})
    claims = [
        {"claim_id": "c1", "claim_type": "evaluation", "expression_ref": "fx", "substitutions": {"x": "one"}, "expected_ref": "one", "domain_ref": "real_x"},
        {"claim_id": "c2", "claim_type": "evaluation", "expression_ref": "fx", "substitutions": {"x": "three"}, "expected_ref": "nine", "domain_ref": "real_x"},
        {"claim_id": "c3", "claim_type": "equality", "lhs_ref": "slope", "rhs_ref": "four", "domain_ref": "real_x"},
        {"claim_id": "c4", "claim_type": "evaluation", "expression_ref": "fx", "substitutions": {"x": "two"}, "expected_ref": "four", "domain_ref": "real_x"},
        {"claim_id": "c5", "claim_type": "equality", "lhs_ref": "checkpoint_slope", "rhs_ref": "three", "domain_ref": "real_x"},
        {"claim_id": "c6", "claim_type": "equality", "lhs_ref": "rise", "rhs_ref": "eight", "domain_ref": "real_x"},
        {"claim_id": "c7", "claim_type": "equality", "lhs_ref": "run", "rhs_ref": "two", "domain_ref": "real_x"},
    ]
    script = [
        ("How steep is this curve between one and three?", [], ["context"]),
        ("At x equals one, y is one. At x equals three, y is nine. Connect the points with a secant line.", ["c1", "c2"], []),
        ("The height changes by eight. The horizontal distance is two. Eight divided by two gives an average slope of four.", ["c3", "c6", "c7"], []),
        ("Now try one to two. What is the average slope?", ["c4", "c5"], ["context"]),
        ("It is three. Next, bring the points closer.", ["c5"], ["context"]),
    ]
    narration = [{"segment_id": f"n{i}", "scene_id": f"s{i}", "text": text, "claim_ids": refs, "editorial_item_ids": editorial, "pause_after_ms": 2000 if i == 3 else 250} for i, (text, refs, editorial) in enumerate(script)]
    lesson = LessonPlan.model_validate({"id": "lesson.secant-slope", "concept_ref": {"id": concept}, "objective": "Compute average rate of change between two stated points", "assumed_prerequisites": [{"id": x} for x in prerequisites], "explanation_summary": "Average slope is vertical change divided by horizontal change; it is not automatically an endpoint derivative.", "symbols": [{"name": "x"}], "domains": {"real_x": {"symbols": ["x"]}}, "expression_table": expressions, "given_expression_refs": ["fx"], "claims": claims, "narration": narration, "checkpoint": {"item_id": "checkpoint.secant", "objective_ref": concept, "prompt": "For f(x)=x², what is the secant slope from x=1 to x=2?", "expression_refs": ["fx", "checkpoint_slope"], "answer": "3", "explanation": "The vertical change is 4−1=3 and the horizontal change is 2−1=1.", "claim_ids": ["c4", "c5"]}, "next_refs": [{"id": next_id}], "editorial_review_items": [{"id": "context", "text": "Interpretation of average slope and next-concept context", "justification": "Coordinate geometry; compare the actual plot and complete narration during human review"}]})
    return lesson, curriculum
