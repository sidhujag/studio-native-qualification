import json,unittest
from tests import test_agent_native_mail_own_archive as test
from studio import agent_arrival_mail,agent_messages,agent_models,agent_observation_turn as attention,agent_shared,agent_recall
from studio.agent import Agent
from unittest.mock import patch
class Direct(unittest.TestCase):
 fixture=test.OwnArchive.fixture
 def check(self,when,mode):
    f=self.fixture()
    if mode=='disabled':f.agent.memory(enabled=False)
    f.hide_anchor=True
    first='MOSS-90471: I will check availability.'
    second='FLINT-77315: I selected a measurement.'
    final='SUN-99112: Measurement complete.'
    source=attention.qualify('studio_chat',f.msg['id'],f.scope,{})
    entry,_=agent_shared._offer('calibrate','Calibration check',dict(kind='host'),server='Lab')
    flags=[]
    def retire(phase):
        if phase==when:
            x=Agent(f.agent.path);x.consume_observations([source],retain=False)
            self.assertEqual(x.open_observations([source]),{'items':[]})
            flags.append(when)
    def model(route,prompt,**kw):
        idx=f.model.call_count
        if not flags:
            if idx==2:self.assertIn(first,prompt)
            if idx==3:self.assertIn(second,prompt)
        else:
            self.assertNotIn(first,prompt);self.assertNotIn(second,prompt)
        retire("model"+str(idx))
        if idx==1:return agent_models.NativeTurn(first,dict(id='resources',name='list_resources',arguments={})),(30,10)
        if idx==2:return agent_models.NativeTurn(second,dict(id='resource',name='use_resource',arguments=dict(choice=entry["key"],purpose='Calibration check',arguments_json='{}'))),(30,10)
        return agent_models.NativeTurn(final),(30,10)
    f.model.side_effect=model
    self.assertEqual(agent_messages.catch_up(f.agent,f.send),'caught_up')
    with patch.object(agent_shared,'menu',return_value=[entry]),patch.object(agent_shared,'use',return_value=dict(state='succeeded',data=dict(body=test.RAW))) as use:
        for i,expect in enumerate(['ready','ready','completed'],1):
            retire('before'+str(i))
            x=Agent(f.agent.path)
            self.assertEqual(agent_arrival_mail.idle(x,f.send,mail_tools=True,resources=True),expect)
        self.assertEqual(len({c.args[5] for c in use.call_args_list}),1)
    self.assertEqual(f.model.call_count,3)
    self.assertEqual([r['text'] for r in f.delivered],[final])
    self.assertEqual(flags,[when])
    for repeat in range(2):
        cold=Agent(f.agent.path)
        self.assertEqual(agent_messages.catch_up(cold,f.send),'caught_up')
        for term in ('MOSS-90471','FLINT-77315'):
            self.assertFalse(cold.history(term)['personal']['items'])
        with cold.store() as db:
            rows=db.execute('SELECT request_id,state,proposed FROM agent_model_runs ORDER BY rowid').fetchall()
            self.assertEqual([r["state"] for r in rows],['completed']*3)
            for r in rows[:2]:
                self.assertIsNone(agent_recall.record_pin(db,'model:'+r['request_id'],cold,current_work=True))
            self.assertFalse(attention.open_ids(db,cold,[source]))
        self.assertEqual(f.model.call_count,3)
        self.assertEqual(len(f.delivered),1)
for m in ('enabled','disabled'):
 for w in ('before1','model1','before2','model2','before3','model3'):
    setattr(Direct,'test_'+m+'_'+w,lambda self,w=w,m=m:self.check(w,m))
unittest.main(verbosity=2)
