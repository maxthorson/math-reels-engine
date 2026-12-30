from __future__ import annotations

import math
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ID = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9._-]{0,127}$")]
Text = Annotated[str, StringConstraints(min_length=1, max_length=4000)]
Number = Annotated[int, Field(ge=-(10**12), le=10**12)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Record(Strict):
    schema_version: Literal["1.0.0"] = "1.0.0"
    id: ID
    revision: int = Field(default=1, ge=1)
    extensions: dict = Field(default_factory=dict)


class Ref(Strict):
    id: ID
    revision: int = Field(default=1, ge=1)


class Integer(Strict):
    op: Literal["integer"]
    value: Number


class Rational(Strict):
    op: Literal["rational"]
    numerator: Number
    denominator: int = Field(ge=1, le=10**12)

    @model_validator(mode="after")
    def reduced(self):
        if math.gcd(self.numerator, self.denominator) != 1:
            raise ValueError("Rational literals must be reduced")
        return self


class Symbol(Strict):
    op: Literal["symbol"]
    name: ID


class Add(Strict):
    op: Literal["add"]
    args: list[Expr] = Field(min_length=2, max_length=16)


class Mul(Strict):
    op: Literal["mul"]
    args: list[Expr] = Field(min_length=2, max_length=16)


class Pow(Strict):
    op: Literal["pow"]
    base: Expr
    exponent: int = Field(ge=0, le=16)


Expr = Annotated[Integer | Rational | Symbol | Add | Mul | Pow, Field(discriminator="op")]
for _class in (Add, Mul, Pow):
    _class.model_rebuild()


class SymbolDeclaration(Strict):
    name: ID
    domain: Literal["real"] = "real"
    unit: str = "dimensionless"


class Domain(Strict):
    symbols: list[ID] = Field(max_length=16)
    interval: list[Rational | Integer] | None = None
    left_open: bool = False
    right_open: bool = False
    excluded: list[Rational | Integer] = Field(default_factory=list, max_length=32)

    @model_validator(mode="after")
    def valid_interval(self):
        if len(set(self.symbols)) != len(self.symbols):
            raise ValueError("Duplicate domain symbols")
        if self.interval is not None and (len(self.interval) != 2 or len(self.symbols) != 1):
            raise ValueError("An interval needs two bounds and exactly one symbol")
        if self.excluded and len(self.symbols) != 1:
            raise ValueError("Exclusions currently require one symbol")
        return self


class Equality(Strict):
    claim_id: ID
    claim_type: Literal["equality"]
    lhs_ref: ID
    rhs_ref: ID
    domain_ref: ID


class Evaluation(Strict):
    claim_id: ID
    claim_type: Literal["evaluation"]
    expression_ref: ID
    substitutions: dict[ID, ID]
    expected_ref: ID
    domain_ref: ID


class Derivative(Strict):
    claim_id: ID
    claim_type: Literal["derivative"]
    expression_ref: ID
    variable: ID
    expected_ref: ID
    domain_ref: ID


class PolynomialLimit(Strict):
    claim_id: ID
    claim_type: Literal["polynomial_limit"]
    expression_ref: ID
    variable: ID
    approach: ID
    expected_ref: ID
    domain_ref: ID


class PolynomialDifferenceQuotient(Strict):
    claim_id: ID
    claim_type: Literal["polynomial_difference_quotient"]
    expression_ref: ID
    variable: ID
    at_ref: ID
    increment: ID
    expected_ref: ID
    domain_ref: ID


Claim = Annotated[Equality | Evaluation | Derivative | PolynomialLimit | PolynomialDifferenceQuotient, Field(discriminator="claim_type")]


class Narration(Strict):
    segment_id: ID
    scene_id: ID
    text: Text
    spoken_math_overrides: dict[str, str] = Field(default_factory=dict)
    claim_ids: list[ID] = Field(default_factory=list)
    editorial_item_ids: list[ID] = Field(default_factory=list)
    pause_after_ms: int = Field(default=0, ge=0, le=10000)


class Checkpoint(Strict):
    item_id: ID
    objective_ref: ID
    prompt: Text
    expression_refs: list[ID]
    answer: Text
    explanation: Text
    claim_ids: list[ID]
    reveal_policy: Literal["after_pause", "caption", "withheld"] = "after_pause"
    pause_ms: int = Field(default=2000, ge=0, le=10000)


class EditorialItem(Strict):
    id: ID
    text: Text
    justification: Text


class Concept(Record):
    kind: Literal["concept"] = "concept"
    title: Annotated[str, StringConstraints(min_length=1, max_length=160)]
    domain: ID
    objective: Annotated[str, StringConstraints(min_length=1, max_length=500)]
    tags: list[ID] = Field(default_factory=list)
    notation: list[str] = Field(default_factory=list)
    misconceptions: list[Text] = Field(default_factory=list)
    support_status: list[Literal["planned", "metadata_reviewed", "generation_supported", "math_validator_supported", "content_reviewed", "published"]]
    source_refs: list[str] = Field(default_factory=list)


class ConceptEdge(Strict):
    from_id: ID
    to_id: ID
    relation: Literal["prerequisite", "next", "related"]
    rationale: Text
    review_status: Literal["proposed", "reviewed"]


class Curriculum(Record):
    kind: Literal["curriculum"] = "curriculum"
    concepts: list[Concept] = Field(max_length=1000)
    edges: list[ConceptEdge] = Field(default_factory=list, max_length=5000)

    @model_validator(mode="after")
    def graph(self):
        ids = [c.id for c in self.concepts]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate concept IDs")
        adjacency = {x: [] for x in ids}
        indegree = dict.fromkeys(ids, 0)
        seen = set()
        for edge in self.edges:
            key = (edge.from_id, edge.to_id, edge.relation)
            if key in seen:
                raise ValueError("Duplicate concept edge")
            seen.add(key)
            if edge.from_id not in adjacency or edge.to_id not in adjacency:
                raise ValueError("Dangling concept edge")
            if edge.relation == "prerequisite":
                adjacency[edge.from_id].append(edge.to_id)
                indegree[edge.to_id] += 1
        queue = [x for x, count in indegree.items() if count == 0]
        visited = 0
        while queue:
            node = queue.pop()
            visited += 1
            for target in adjacency[node]:
                indegree[target] -= 1
                if indegree[target] == 0:
                    queue.append(target)
        if visited != len(ids):
            raise ValueError("Prerequisite cycle")
        return self


def ast_properties(node: Expr, declared: set[str], depth=1):
    if depth > 16:
        raise ValueError("AST depth exceeds 16")
    if isinstance(node, Symbol):
        if node.name not in declared:
            raise ValueError(f"Undeclared symbol: {node.name}")
        return 1, 1, 1
    if isinstance(node, Integer | Rational):
        return 1, 0, 1
    children = node.args if isinstance(node, Add | Mul) else [node.base]
    parts = [ast_properties(x, declared, depth + 1) for x in children]
    count = 1 + sum(x[0] for x in parts)
    degree = max(x[1] for x in parts) if isinstance(node, Add) else sum(x[1] for x in parts)
    terms = sum(x[2] for x in parts) if isinstance(node, Add) else math.prod(x[2] for x in parts)
    if isinstance(node, Pow):
        degree *= node.exponent
        terms = min(2049, terms**node.exponent)
    if count > 128 or degree > 16 or terms > 2048:
        raise ValueError("AST exceeds node, polynomial degree, or expansion-cost bounds")
    return count, degree, terms


class LessonPlan(Record):
    kind: Literal["lesson"] = "lesson"
    concept_ref: Ref
    language: Literal["en-US"] = "en-US"
    objective: Annotated[str, StringConstraints(min_length=1, max_length=500)]
    assumed_prerequisites: list[Ref]
    explanation_summary: Text
    symbols: list[SymbolDeclaration] = Field(max_length=16)
    domains: dict[ID, Domain]
    expression_table: dict[ID, Expr]
    given_expression_refs: list[ID]
    claims: list[Claim] = Field(min_length=1, max_length=32)
    narration: list[Narration] = Field(min_length=1, max_length=12)
    checkpoint: Checkpoint
    next_refs: list[Ref]
    editorial_review_items: list[EditorialItem]

    @model_validator(mode="after")
    def references(self):
        names = [s.name for s in self.symbols]
        if len(set(names)) != len(names):
            raise ValueError("Duplicate declared symbol")
        declared = set(names)
        for expr in self.expression_table.values():
            ast_properties(expr, declared)
        for domain in self.domains.values():
            if not set(domain.symbols) <= declared:
                raise ValueError("Unknown domain symbol")
        expr_ids = set(self.expression_table)
        if not set(self.given_expression_refs) <= expr_ids:
            raise ValueError("Unknown given expression")
        claim_ids = [c.claim_id for c in self.claims]
        if len(set(claim_ids)) != len(claim_ids):
            raise ValueError("Duplicate claim ID")
        for claim in self.claims:
            if claim.domain_ref not in self.domains:
                raise ValueError("Unknown claim domain")
            refs = [claim.lhs_ref, claim.rhs_ref] if isinstance(claim, Equality) else [claim.expression_ref, claim.expected_ref]
            if isinstance(claim, Evaluation):
                if not set(claim.substitutions) <= declared:
                    raise ValueError("Unknown substitution symbol")
                refs += list(claim.substitutions.values())
            if isinstance(claim, Derivative | PolynomialLimit | PolynomialDifferenceQuotient) and claim.variable not in declared:
                raise ValueError("Unknown calculus variable")
            if isinstance(claim, PolynomialDifferenceQuotient):
                refs.append(claim.at_ref)
                if claim.increment not in declared or claim.increment == claim.variable:
                    raise ValueError("Difference quotient needs a distinct declared increment")
            if isinstance(claim, PolynomialLimit):
                refs.append(claim.approach)
            if not set(refs) <= expr_ids:
                raise ValueError(f"Unknown expression references: {sorted(set(refs) - expr_ids)}")
        editorial = {e.id for e in self.editorial_review_items}
        segment_ids = [n.segment_id for n in self.narration]
        if len(segment_ids) != len(set(segment_ids)):
            raise ValueError("Duplicate narration ID")
        for segment in self.narration:
            if not set(segment.claim_ids) <= set(claim_ids) or not set(segment.editorial_item_ids) <= editorial:
                raise ValueError("Unknown narration claim/editorial reference")
            if not segment.claim_ids and not segment.editorial_item_ids:
                raise ValueError("Narration needs claim or editorial coverage")
        if not set(self.checkpoint.claim_ids) <= set(claim_ids) or not set(self.checkpoint.expression_refs) <= expr_ids:
            raise ValueError("Unknown checkpoint references")
        if self.checkpoint.objective_ref != self.concept_ref.id:
            raise ValueError("Checkpoint must bind to the lesson concept")
        return self


class ClaimResult(Strict):
    claim_id: ID
    verdict: Literal["verified", "false", "unknown", "unsupported", "error"]
    method: str
    domain_checked: bool
    evidence: str
    elapsed_ms: float
    validator_version: str = "0.2.0"


class ValidationReport(Record):
    kind: Literal["validation_report"] = "validation_report"
    scope: Literal["structural_and_supported_math"] = "structural_and_supported_math"
    lesson_ref: Ref
    passed: bool
    claim_results: list[ClaimResult]
    errors: list[str]
    warnings: list[str]
    semantic_review_pending: bool = True
