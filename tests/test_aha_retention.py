"""Failed visual reviews retain verified geometry without laundering acceptance."""
import json
from types import SimpleNamespace
from pathlib import Path

import pytest

from agen3d.multiagent.aha.runtime import Runtime
from agen3d.multiagent.aha.artifacts import file_revision, record_candidate, export_output
from agen3d.multiagent.aha.contracts import Work, Proposal, Plan
from agen3d.multiagent.aha.scheduling import dependencies_finished
from agen3d.multiagent.aha_driven.session import Session
from agen3d.multiagent.store import Ledger, save


def fixture(tmp_path, cls=Runtime):
    r=cls.__new__(cls)
    r.output=tmp_path
    r.current=tmp_path/'seed.blend';r.current.write_bytes(b'seed')
    r.revision=file_revision(r.current)
    r.c=SimpleNamespace(retain_failed_candidates=True,max_task_attempts=3,
                        initial_task_min=2,initial_task_max=3)
    r.inventory={};r.results={};r.candidates={};r.attempts={'sofa':3}
    r.ledger=Ledger(tmp_path/'ledger.sqlite',5)
    task=Work(task_id='sofa',object_ids=['sofa'],instruction='build')
    folder=tmp_path/'candidates/sofa';folder.mkdir(parents=True)
    scene=folder/'scene.blend';scene.write_bytes(b'seed+sofa')
    proposal=Proposal(parent_revision=r.revision,object_ids=['sofa'],route='code',reason='build',code='pass')
    save(folder/'request.json',{'proposal':proposal.model_dump()})
    save(folder/'validation.json',{'ok':True,'objects':{'sofa':{}}})
    save(folder/'local-review.json',{'verdict':'repair','defects':['seat too wide']})
    record_candidate(folder,scene,r.revision,task)
    return r,task,scene


def test_retained_scene_export_marks_defects_and_releases_child(tmp_path):
    r,task,scene=fixture(tmp_path)
    result=r.finish_failed_task(task,'attempts exhausted')
    assert result['status']=='candidate_committed'
    assert result['quality_status']=='needs_repair' and not result['review_passed']
    r.results[task.task_id]=result
    assert dependencies_finished(Work(task_id='prop',object_ids=['prop'],instruction='build',depends_on=['sofa']),r.results)
    out=export_output(r)
    assert (tmp_path/'final_scene.blend').read_bytes()==b'seed+sofa'
    assert out['retained_with_defects']['sofa']['review']['defects']==['seat too wide']
    assert not out['delivery_accepted']


@pytest.mark.parametrize('damage',['scene','validation','stale_global','disabled'])
def test_unverified_or_stale_global_changes_are_not_promoted(tmp_path,damage):
    r,task,scene=fixture(tmp_path)
    if damage=='scene':scene.write_bytes(b'tampered')
    if damage=='validation':save(scene.parent/'validation.json',{'ok':False})
    if damage=='stale_global':
        r.current.write_bytes(b'new canonical');r.revision=file_revision(r.current)
    if damage=='disabled':r.c.retain_failed_candidates=False
    before=r.current
    assert r.finish_failed_task(task,'failure')['status']=='blocked_construction'
    assert r.current==before


def test_driven_abandon_retains_after_budget_only(tmp_path):
    r,task,scene=fixture(tmp_path,Session)
    r.attempts['sofa']=2
    with pytest.raises(ValueError,match='remaining repair'):
        r.abandon(task,'failure')
    r.attempts['sofa']=3
    result=r.abandon(task,'budget exhausted')
    assert result['retained_after_failure']
    assert json.loads((tmp_path/'handoff.json').read_text())['layout_status']=='needs_repair'


def test_register_initial_plan_enforces_count_and_scope(tmp_path):
    r,task,_=fixture(tmp_path,Session);r.attempts={}
    with pytest.raises(ValueError):r.register_plan(Plan(summary='short',tasks=[task]))
    child=Work(task_id='prop',object_ids=['prop'],instruction='build',depends_on=['sofa'])
    assert r.register_plan(Plan(summary='valid',tasks=[task,child]))['tasks']==2
    with pytest.raises(ValueError,match='identity/scope'):
        r.check_task(task.model_copy(update={'object_ids':['unplanned']}))


def test_auto_retains_after_three_attempts_but_does_not_claim_acceptance(monkeypatch,tmp_path):
    from test_aha_job_flow import job
    r=job(monkeypatch,tmp_path,['accepted'])
    r.c.max_task_attempts=3;r.c.completion_repair_budget=0
    construct=r.construct
    def verified(task,proposal,folder):
        scene,request=construct(task,proposal,folder)
        save(folder/'validation.json',{'ok':True,'objects':{'floor':{}}})
        save(folder/'request.json',{'proposal':proposal.model_dump()})
        record_candidate(folder,scene,proposal.parent_revision,task)
        return scene,request
    r.construct=verified
    critic=r.critic;calls=[]
    def rejected(*args,**kwargs):
        calls.append(1)
        return critic(*args,**kwargs).model_copy(update={'verdict':'repair','defects':['extent wrong']})
    r.critic=rejected
    report=r.run()
    assert len(calls)==3
    assert report['status']=='needs_repair' and not report['delivery_accepted']
    assert report['results']['floor']['retained_after_failure']
    assert report['output']['retained_with_defects']['floor']['review']['defects']==['extent wrong']
    assert (r.output/'final_scene.blend').read_bytes()==b'floor'
