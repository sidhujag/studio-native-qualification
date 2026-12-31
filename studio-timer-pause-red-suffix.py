
    def _unleased_timer_survives_recovery(self, *, pause):
        self.approve()
        now=1800000000
        due=now+60
        reason="Revisit independent Olivine result at its scheduled time"
        with patch.object(agent_local,"now",return_value=now) as clock:
            self.a.goal("Finish unrelated work and schedule the later reminder")
            def model(route,prompt,**kw):
                body=json.loads(prompt)
                if self.provider.call_count==1:
                    self.assertIn("schedule_reminder",{f["name"] for f in kw["functions"]})
                    return agent_models.NativeTurn("Original work completed.",self.call(due,reason)),(30,8)
                if reason in prompt:
                    return self.response("answer","Scheduled work reconsidered.")
                return self.response("answer","Other work completed.")
            self.provider.side_effect=model
            self.assertEqual(self.a.run()["state"],"completed")
            timer,=self.pending()
            self.assertEqual(timer["at"],due)
            self.assertEqual(self.provider.call_count,1)
            clock.return_value=now+1
            cold=Agent(self.path)
            if pause:
                self.assertEqual(cold.pause(),{"paused":True})
                self.assertEqual(cold.resume(),{"paused":False})
            else:
                self.assertEqual(cold.resume(recover=True),{"paused":False})
            restarted=Agent(self.path)
            no_work=restarted.run()
            self.assertEqual((no_work["state"],self.provider.call_count),("idle",1),
                             "Recovered an unleased timer before its due time.")
            self.assertEqual(restarted.run(goal=timer["id"])["retry_at"],due)
            self.assertEqual(self.pending(),[timer])
            other=restarted.goal("Check independent Quartz work now")
            self.assertEqual(restarted.run()["goal"],other)
            self.assertEqual(self.provider.call_count,2)
            self.assertEqual(restarted.run()["state"],"idle")
            clock.return_value=due
            result=restarted.run()
            self.assertEqual((result["goal"],result["text"]),(timer["id"],"Scheduled work reconsidered."))
            self.assertEqual(self.provider.call_count,3)
            self.assertEqual(restarted.run()["state"],"idle")
            self.assertFalse(self.pending())

    def test_pause_resume_preserves_unleased_native_timer_due_time(self):
        self._unleased_timer_survives_recovery(pause=True)

    def test_explicit_lease_recovery_preserves_unleased_native_timer_due_time(self):
        self._unleased_timer_survives_recovery(pause=False)
