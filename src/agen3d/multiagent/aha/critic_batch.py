"""Small object-review batches; exact per-object coverage, no aggregate-only pass."""
from .contracts import BatchReview, Review


def validate_batch(batch, object_ids, request):
    expected = set(object_ids)
    returned = [r.object_id for r in batch.reviews]
    if len(returned) != len(set(returned)) or set(returned) != expected:
        raise ValueError('Batch critic omitted, duplicated or substituted object IDs')
    result = {}
    for row in batch.reviews:
        images = request['object_views'][row.object_id]
        if row.candidate_revision != request['candidate_revision']:
            raise ValueError('Batch critic reviewed a stale revision')
        if len(row.reviewed_images) != len(set(row.reviewed_images)) or set(row.reviewed_images) != set(images):
            raise ValueError('Batch critic omitted or substituted per-object images')
        result[row.object_id] = Review.model_validate(row.model_dump(exclude={'object_id'}))
    return result


def review_batch(runtime, task, request, object_ids, strong=False):
    views = {oid: request['object_views'].get(oid, []) for oid in object_ids}
    if any(not images for images in views.values()):
        raise ValueError('Required object missing from AHA review packet')
    images = {key: request['images'][key] for ids in views.values() for key in ids}
    metadata = request.get('candidate_objects', {})
    packet = {
        'candidate_revision': request['candidate_revision'],
        'task_instruction': task.instruction,
        'objects': [{'object_id': oid, 'candidate_object': metadata.get(oid),
                     'required_image_ids': views[oid]} for oid in object_ids],
        'sibling_objects': {oid: metadata.get(oid) for oid in task.object_ids},
        'scope_rule': 'Judge EACH listed object independently. Sibling IDs own their own geometry; '
            'never demand a sibling inside another object contour. Fireplace insert does not own hearth. '
            'Sibling metadata establishes existence, not visual correctness. Return exactly one review '
            'for each listed object_id, even when other objects fail.',
        'image_legend': 'Object-focus images are candidate contours over actual source RGB or approximate '
            'reference mesh backgrounds, not candidate RGB renders. Background holes/streaks do not prove '
            'candidate defects. Contours alone cannot establish materials or hidden geometry. '
            'For evidence_kind=appearance only, :appearance images are authored Cycles renders and '
            ':source images are source RGB; compare the paired illumination.',
        'instruction': 'Compare geometry, dimensions, orientation, support and neighbors. Missing parts '
            'or incorrect silhouettes are defects. State uncertainty rather than inventing defects. '
            'For EACH object copy candidate_revision exactly and list every exact required_image_ids '
            'entry once in reviewed_images; do not mix other objects images. Pass requires no defects; '
            'repair requires actionable defects. Do not let a passing object conceal another failing object.'}
    response = runtime.call('strong_critic_batch' if strong else 'local_critic_batch',
                            BatchReview, packet, images, strong=strong)
    return validate_batch(response, object_ids, request)
