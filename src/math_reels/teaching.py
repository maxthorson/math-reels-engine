"""Proposed curriculum-stage assumptions, never claims about a real student."""

from .creative import TeachingPlan


def plan_for(mode, algebra_role, prerequisites, explanation_style="concept_first", derivative_focus=None):
    focus = {
        "difference_quotient": [
            "Why a finite interval gives average slope, while shrinking it gives local tangent slope",
            "Why the limit of height change per horizontal step is called the derivative",
        ],
        "derivative": ["How the derivative describes tangent slope rather than function height", "How the stated derivative rule applies to this example"],
        "secant": ["Why the two-point rise divided by run measures average change over an interval"],
        "polynomial_limit": ["Why polynomial continuity allows this limiting value to be found by substitution"],
        "evaluation": ["How an input selects an output through the given function rule and grouping"],
        "identity": ["Why the algebraic transformation preserves the expression for every allowed input"],
    }[mode]
    assumed = list(prerequisites)
    reminders = []
    if algebra_role == "assumed_support":
        assumed += ["Basic arithmetic and polynomial simplification"]
        reminders.append("Show routine calculation clearly, but do not reteach its algebra rules.")
    else:
        focus = [*focus, "Explain the required algebra transformations because they are part of this lesson's objective"]
    if mode == "difference_quotient":
        reminders.append("Keep the step nonzero during division; taking a limit is not dividing by zero.")
        if explanation_style == "concrete_beginner" and algebra_role == "assumed_support":
            assumed = ["Reading an across-position and height on a graph", "Basic arithmetic and polynomial simplification", "Division as a per-one comparison"]
            focus = ["Why measuring a whole stretch of a curved hill does not isolate how steep one spot is", "How smaller across-steps pin down steepness right here; explain that meaning before naming the derivative"]
    if explanation_style == "concrete_beginner":
        reminders.append("Start with a concrete situation and visible up/across quantities. Explain the purpose of each new idea before its label; never narrate renderer instructions or recite undefined calculus terms.")
    return TeachingPlan(explanation_style=explanation_style, derivative_focus=derivative_focus, algebra_role=algebra_role, assumed_skills=list(dict.fromkeys(assumed))[:6], teach_in_depth=focus, brief_reminders=reminders)


def uses_assumed_algebra(lesson):
    return lesson.extensions.get("teaching_plan", {}).get("algebra_role") == "assumed_support"


def word_target(lesson):
    if uses_concrete_story(lesson):
        return "105–120"
    return "90–110" if uses_assumed_algebra(lesson) else "105–120"


def uses_concrete_story(lesson):
    return uses_assumed_algebra(lesson) and lesson.extensions.get("teaching_plan", {}).get("explanation_style") == "concrete_beginner"


def uses_concrete_quotient(lesson):
    from .contracts import PolynomialDifferenceQuotient
    from .intent import _coefficients
    from .symbolic import expression

    return uses_concrete_story(lesson) and not lesson.extensions.get("teaching_plan", {}).get("power_rule_reason") and any(isinstance(c, PolynomialDifferenceQuotient) for c in lesson.claims) and len(expression(lesson.expression_table["fx"]).free_symbols) == 1 and any(d > 1 and c for d, c in _coefficients(lesson.expression_table["fx"]).items())
