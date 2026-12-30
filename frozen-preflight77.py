"""R9 own fixture with an explicit interleaving before _run, no assertions in the model."""
from tests.test_agent_native_mail_own_archive import OwnArchive,Agent,agent_arrival_mail,agent_shared,agent_messages,agent_models,attention,agent_recall
from studio import agent_resource_turn as operation
from unittest.mock import patch
import unittest,json
class Boundary(OwnArchive):
 def probe(self,setting,when):
    if setting=='unset':
        with patch.object(Agent,'memory'): f=self.fixture()
    else:
        f=self.fixture();f.agent.memory(enabled=False)
    f.hide_anchor=True
    initial='CYPRESS-16912: Private plan for reviewing the nearby list.'
    selected='MAGNOLIA-21997: I have picked a calibration from the private notes.'
    final='Clover outcome ready.'
    entry,_=agent_shared._offer('calibrate','Calibration check',dict(kind='host'),server='Lab')
    current=attention.qualify('studio_chat',f.msg['id'],f.scope,{})
    marks=[];dropped=[];wake=[];ops=[];operands=[]
    def retire():
        cold=Agent(f.agent.path)
        cold.consume_observations([current],retain=False)
        reopened=Agent(cold.path)
        with reopened.store() as db:
            assert not attention.open_ids(db,reopened,[current])
        assert not reopened.history("CYPRESS-16912")["personal"]["items"]
        assert not reopened.history("MAGNOLIA-21997")["personal"]["items"]
        dropped.append(len(marks))
    def model(route,prompt,**kw):
        marks.append(dict(pre_discard=not dropped,question=f.question in prompt,listing=prompt.count(initial),choice=prompt.count(selected),handoff='previous_action_text' in prompt))
        if len(marks)==1:
            return agent_models.NativeTurn(initial,dict(id='menu',name='list_resources',arguments={})),(30,10)
        if len(marks)==2:
            if when=='inside-second':retire()
            return agent_models.NativeTurn(selected,dict(id='run',name='use_resource',arguments=dict(choice=entry['key'],purpose='Calibration check',arguments_json='{}'))),(30,10)
        return agent_models.NativeTurn(final),(30,10)
    def use(actor,transport,resource,purpose,args,op,**kw):
        ops.append(op);operands.append((purpose,args))
        return dict(state='succeeded',job=140,data=dict(body="Local synthetic answer"))
    f.model.side_effect=model
    def idle():
        return agent_arrival_mail.idle(Agent(f.agent.path),f.send,mail_tools=True,resources=True)
    original=agent_shared.menu_page
    def after_page(*args,**kw):
        result=original(*args,**kw)
        if when=='after-menu' and not dropped:retire()
        return result
    run=operation._run
    def after_report(*args,**kw):
        if when=='after-report' and isinstance(args[6],operation._Report) and not dropped:retire()
        return run(*args,**kw)
    with patch.object(agent_shared,'menu',return_value=[entry]),patch.object(agent_shared,'menu_page',side_effect=after_page),patch.object(agent_shared,'use',side_effect=use),patch.object(operation,'_run',side_effect=after_report):
        wake.append(idle())
        if when=='before-menu':retire()
        wake.append(idle())
        if when=='before-report':retire()
        for _ in range(4):wake.append(idle())
    cold=Agent(f.agent.path)
    self.assertEqual(agent_messages.catch_up(cold,f.send),'caught_up')
    with cold.store() as db:
        receipts=[(r['state'],bool(json.loads(r['proposed'] or '{}').get('own_retired')),bool(agent_recall.record_pin(db,'model:'+r['request_id'],cold,current_work=True))) for r in db.execute('SELECT request_id,proposed,state FROM agent_model_runs ORDER BY rowid')]
    later=[(r['listing'],r['choice']) for r in marks if not r['pre_discard']]
    retained=[len(cold.history(k)['personal']['items']) for k in ('CYPRESS-16912','MAGNOLIA-21997')]
    info=dict(setting=setting,when=when,discardedAfter=dropped,models=marks,receipts=receipts,states=wake,ops=len(set(ops)),sent=len(f.delivered),history=retained)
    print('OBSERVED',json.dumps(info,sort_keys=True))
    self.assertEqual(len(marks),3);self.assertEqual(len(set(ops)),1)
    self.assertEqual([r['text'] for r in f.delivered],[final])
    self.assertEqual(wake[-1],'idle');self.assertTrue(all(x==('Calibration check',{}) for x in operands))
    self.assertEqual([r[0] for r in receipts],['completed']*3)
    self.assertTrue(marks[1]['question'])
    if when=='retain':
        self.assertEqual(retained,[1,1]);self.assertEqual(marks[1]['listing'],1);self.assertEqual(marks[2]['choice'],1)
    else:
        self.assertEqual(len(dropped),1);self.assertEqual(retained,[0,0])
        self.assertTrue(all(not (a or b) for a,b in later),('forgotten private words present on later dispatch',later))
suite=unittest.TestSuite()
for setting in ('unset','disabled'):
 for when in ('retain','before-menu','after-menu','inside-second','before-report','after-report'):
    name='test_'+setting+'_'+when.replace('-','_')
    setattr(Boundary,name,lambda self,s=setting,w=when:self.probe(s,w))
    suite.addTest(Boundary(name))
raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
