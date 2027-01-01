"""Exact accepted quoted operator answer with paid route forecast (offline fixture)."""
import json
import os
from unittest.mock import patch

from studio import agent_inference as ai, agent_store, agent_recall
from studio.agent import Agent
from tests.test_agent_iterative import Loops, native_reply

class EncodedForecast(Loops):
    def test_accepted_encoded_answer_and_actual_quote_share_the_same_packet(self):
        route="openai:local-stub"
        self.enterContext(patch.dict(os.environ,ITERATE_TEST_MODEL="synthetic-private-key-12345"))
        self.grant(route,key_env="ITERATE_TEST_MODEL",input_rate=4,output_rate=5,
                   budget_micros=100000,calls=4,efforts=["low"])
        goal=self.a.goal("Check counts.",loop=dict(route=route,effort="low",steps=6,budget_micros=100000))
        self.provider.return_value=native_reply("clarify","Send the rows.")
        question=self.a.run(goal=goal,steps=1)
        self.assertEqual(question["state"],"help")
        answer=agent_store.encode([dict(station=f"S{i%100:02d}",state="ok") for i in range(1800)])
        self.assertEqual((len(answer.encode()),len(agent_store.encode(answer).encode())),(55801,70203))
        self.assertEqual(Agent(self.path).provide(goal,answer,question_id=question["question_id"])["state"],"ready")
        self.assertEqual(Agent(self.path).provide(goal,answer,question_id=question["question_id"])["state"],"ready")
        frames=[]
        pages=[]
        def read(selected,prompt,**kw):
            self.assertEqual(selected,route)
            packet=json.loads(prompt)
            row=packet["observations"][-1]
            self.assertLessEqual(len(prompt.encode()),64000)
            start,end,total=row["range"]
            self.assertEqual((start,total),(sum(map(len,pages)),len(answer)))
            self.assertEqual(row["text"],answer[start:end])
            pages.append(row["text"])
            guide=kw["instructions"]
            forecast=packet if "affordable_now" in packet else json.loads(next(
                line for line in guide.splitlines() if line.startswith('{"affordable_now"')))
            self.assertEqual(forecast["affordable_now"][route],1)
            self.assertIn(route,forecast["goal_affordable_next"])
            frames.append(dict(bytes=len(prompt.encode()),range=[start,end,total],
                forecast_in_guide="affordable_now" not in packet))
            if end==total:
                return native_reply("answer","Checked.")
            return native_reply("reconsider",dict(answer=row["answer"],offset=end))
        self.provider.side_effect=read
        for _ in range(3):
            result=Agent(self.path).run(goal=goal,steps=1)
            if result["state"]=="completed":
                break
            self.assertEqual(result["state"],"ready",result)
        self.assertEqual(result["state"],"completed",result)
        self.assertEqual("".join(pages),answer)
        self.assertTrue(any(x["forecast_in_guide"] for x in frames),frames)
        self.assertEqual(self.provider.call_count,len(pages)+1)
        self.assertEqual(Agent(self.path).run(goal=goal),result)
        self.assertEqual(self.provider.call_count,len(pages)+1)
        with self.a.store() as db:
            key,=result["receipt"]["provided_inputs"]
            self.assertEqual(agent_recall.exact_record(db,key)["text"],answer)
            self.assertTrue(agent_recall.iteration_receipt(db,goal))
            rows=list(db.execute("SELECT request_id,reserve,state FROM agent_model_runs WHERE actor=?",(self.a.actor,)))
            self.assertEqual(len(rows),len(pages)+1)
            self.assertEqual(len({r["request_id"] for r in rows}),len(rows))
            self.assertTrue(all(r["reserve"]>0 and r["state"]=="completed" for r in rows))
            self.assertLessEqual(sum(r["reserve"] for r in rows),100000)
            reserves=[r["reserve"] for r in rows]
        print("ENCODED_FORECAST",json.dumps(dict(raw=55801,encoded=70203,frames=frames,reserves=reserves,
            calls=self.provider.call_count)),flush=True)
