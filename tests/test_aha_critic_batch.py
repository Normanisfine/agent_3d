import copy
from types import SimpleNamespace

import pytest

from agen3d.multiagent.aha.contracts import BatchReview, ObjectReview, Work
from agen3d.multiagent.aha.critic_batch import validate_batch
from agen3d.multiagent.aha.runtime import Runtime


def request():
    return {'candidate_revision': 'r', 'images': {'a1': 'a.png', 'b1': 'b.png'},
            'object_views': {'a': ['a1'], 'b': ['b1']}, 'candidate_objects': {}}


def rows():
    return [ObjectReview(object_id=oid, candidate_revision='r', verdict='pass', severity='routine',
        observations=['visible'], defects=[], reviewed_images=[oid+'1']) for oid in ('a', 'b')]


@pytest.mark.parametrize('fault', ['missing', 'duplicate', 'revision', 'images', 'duplicate_images'])
def test_batch_rejects_incomplete_or_stale_per_object_coverage(fault):
    reviews = rows()
    if fault == 'missing': reviews.pop()
    if fault == 'duplicate': reviews[1] = reviews[0]
    if fault == 'revision': reviews[1].candidate_revision = 'stale'
    if fault == 'images': reviews[1].reviewed_images = ['a1']
    if fault == 'duplicate_images': reviews[1].reviewed_images = ['b1', 'b1']
    with pytest.raises(ValueError):
        validate_batch(BatchReview(reviews=reviews), ['a', 'b'], request())


def test_batch_preserves_each_verdict_and_all_images():
    r = Runtime.__new__(Runtime)
    r.c = SimpleNamespace(critic_batching=True, critic_batch_size=2)
    r.capacity = {'selected': {'model_calls': 4}}
    calls = []
    def call(role, schema, packet, images, **kwargs):
        calls.append(packet)
        assert schema is BatchReview
        assert set(images) == {'a1', 'b1'}
        review_rows = rows()
        review_rows[1] = review_rows[1].model_copy(update={'verdict': 'repair', 'defects': ['too tall']})
        return BatchReview(reviews=review_rows)
    r.call = call
    result = r.critic(Work(task_id='both', object_ids=['a', 'b'], instruction='build'), request())
    assert len(calls) == 1
    assert result.verdict == 'repair' and result.defects == ['too tall']
    assert set(result.reviewed_images) == {'a1', 'b1'}
