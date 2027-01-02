"""Offline #2048 continuation check. From the isolated revision's repository root:
../../../export-env/bin/python -B - < ../../review/continuation0739.py
Or use any Python with the Studio test dependencies and an absolute path to this file.
All messages, signatures, provider responses, and local stores are synthetic.
"""
import time
from unittest.mock import patch

from studio import agent_arrival as wire, agent_arrival_mail, agent_inference as ai
from studio import agent_models, agent_store, cloud_usage
from studio.agent import Agent
from tests.test_agent_native_conversation import Conversations


def run(cap):
    test = Conversations()
    test.setUp()  # Installs the existing no-network guards.
    try:
        f = test.fresh("message", memory=False)
        route = "openai:guide-recovery"
        test.enterContext(patch.dict("os.environ", TEST_GUIDE_MODEL="synthetic-local-fixture-only"))
        with f.agent.store(write=True) as db:
            ai.grant(db, f.agent.actor, route=route, payer="demo", key_env="TEST_GUIDE_MODEL",
                     private=True, calls=10, input_rate=1000, output_rate=1, budget_micros=cap)
        f.agent.prefer(route)
        ref = f.agent.file("create", name="Example.txt", text="Neutral details " * 72)
        read = dict(action="read", name="", id=ref["id"], sha256=ref["sha256"], offset=0, text="")
        usage = cloud_usage.Usage((11, 3), {}, cost_micros=25)
        provider = test.enterContext(patch.object(agent_models, "complete", side_effect=[
            (agent_models.NativeTurn("", dict(id="call", name="local_file", arguments=read)), usage),
            (agent_models.NativeTurn("A considered result."), usage),
        ]))
        quotes = []
        original = ai._allowance

        def trace(option, window, inputs, outputs):
            result = original(option, window, inputs, outputs)
            if option["route"] == route and inputs > 100:
                quotes.append((result["reserve_micros"], result["affordable"]))
            return result

        test.enterContext(patch.object(ai, "_allowance", side_effect=trace))
        first = f.msg
        second = dict(first, id=26, body="Can you confirm?", source="c"*64,
                      observation=dict(first["observation"], at=1800000026))
        active = [first]

        def signed(packet):
            request = wire._verify(packet["public_key"], b"request", packet)
            data = request["data"]
            if request["action"] == "poll":
                items = [m for m in active if not data.get("event") or m["id"] == data["event"]]
                if "groups_after" in data:
                    items = []
                result = dict(enabled=True, messages=items, private_text=[m["id"] for m in items], contacts=[])
            elif request["action"] == "deliver":
                assert (data["event"], data["source"]) == (second["id"], second["source"])
                item = f.event(27, "progress", "dm:worker", "worker", "Rae", "Rae",
                               data["body"], reply_to=data["event"])
                f.delivered.append(item)
                active.remove(second)
                result = dict(state="delivered", event=item["id"], observation=item)
            else:
                return f.send(packet)
            return wire._signed(f.signer, b"reply", dict(request=agent_store.digest(packet),
                                id=1, state="placed", member=f.scope[2], result=result))

        def wake():
            quotes.clear()
            result = agent_arrival_mail.run_one(Agent(f.agent.path), signed, automatic=True)
            status = result.get("event"), result["state"], provider.call_count
            print("cap", cap, "event/state/calls", status, "reserve/affordable", list(dict.fromkeys(quotes)))
            return status

        assert wake() == (25, "ready", 1)
        active.append(second)
        pending = [wake(), wake()]
        # A whole spend window later the first continuation still cannot fit.
        with patch("time.time", return_value=time.time() + 86410):
            pending.append(wake())
            # Withdraw 25 as an independent control. A delayed delivery here proves 26 fits.
            active.remove(first)
            after = wake()
        assert len(f.delivered) == 1 and provider.call_count == 2
        return pending, after
    finally:
        test.doCleanups()


if __name__ == "__main__":
    # 2990 fails the first continuation's preliminary quote. 3300 clears it
    # on 19256691a but cannot cover the real prompt with the file read result.
    for cap in (2990, 3300):
        pending, after = run(cap)
        assert (26, "delivered", 2) in pending, (cap, pending, after)
        assert after == (None, "idle", 2), (cap, pending, after)
