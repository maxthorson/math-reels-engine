import pytest
from pydantic import ValidationError

from math_reels.intent import MathIntent, compile_intent
from math_reels.planning import make_lesson
from math_reels.validation import validate_lesson
from math_reels.video_pipeline import curriculum_for


@pytest.mark.parametrize('mode,worked,checkpoint,gold,claim_count',[
    ('secant',[1,3],[2,4],'6',10),
    ('derivative',[3],[4],'8',5),
    ('polynomial_limit',[2],[3],'9',4),
    ('evaluation',[2],[3],'9',2),
])
def test_exact_compiler_independent_square_gold(mode,worked,checkpoint,gold,claim_count):
    intent=MathIntent(mode=mode,function={'op':'pow','base':{'op':'symbol','name':'x'},'exponent':2},worked_inputs=worked,checkpoint_inputs=checkpoint,title='Square',concept_id='square',objective='One concept',summary='One small explanation')
    draft=compile_intent(intent)
    assert draft.checkpoint.answer==gold
    assert len(draft.claims)==claim_count
    assert validate_lesson(make_lesson(draft),curriculum_for(draft),calculus=True).passed
    if mode=='secant':
        assert draft.expression_table['worked.slope'].value==4
        assert draft.expression_table['worked.rise'].value==8
        assert draft.expression_table['worked.run'].value==2


def test_intent_cannot_reuse_checkpoint_or_choose_unsafe_function():
    data={'mode':'secant','function':{'op':'symbol','name':'x'},'worked_inputs':[1,3],'checkpoint_inputs':[3,1],'title':'Secant','concept_id':'secant','objective':'Slope','summary':'A line'}
    with pytest.raises(ValidationError,match='fresh'):
        MathIntent.model_validate(data)
    data['checkpoint_inputs']=[2,4]
    data['function']={'op':'call','name':'eval'}
    with pytest.raises(ValidationError):
        MathIntent.model_validate(data)


def test_difference_quotient_keeps_nonzero_domain_and_separate_limit():
    from math_reels.contracts import Integer
    from math_reels.validation import check_claim
    intent=MathIntent(mode='difference_quotient',function={'op':'pow','base':{'op':'symbol','name':'x'},'exponent':2},worked_inputs=[1],checkpoint_inputs=[3],title='Definition',concept_id='definition',objective='One first-principles example',summary='Preserve nonzero h until taking the limit of the extension.')
    draft=compile_intent(intent)
    lesson=make_lesson(draft)
    assert draft.checkpoint.answer=='6'
    report=validate_lesson(lesson,curriculum_for(draft),calculus=True)
    assert report.passed and len(report.claim_results)==9
    quotient=next(c for c in lesson.claims if c.claim_id=='worked.quotient')
    assert check_claim(lesson,quotient,calculus=False).verdict=='unsupported'
    wrong=lesson.model_copy(deep=True)
    wrong.expression_table['worked.quotient']=Integer(op='integer',value=99)
    assert check_claim(wrong,quotient,calculus=True).verdict=='false'
    wrong=lesson.model_copy(deep=True)
    wrong.domains['nonzero_h'].excluded=[]
    assert check_claim(wrong,quotient,calculus=True).verdict=='error'
    assert 'worked.limit' in {c.claim_id for c in lesson.claims}
    assert lesson.domains['extension_h'].excluded==[]
