import unittest,sys,traceback
names=["tests.test_agent_owner_unified","tests.test_agent_mail_archive","tests.test_reference_events","tests.test_agent_canonical_observation_relevance","tests.test_agent_literal_recall","tests.test_agent_mail_receipt_flags","tests.test_agent_memory_association_pages","tests.test_agent_memory_decay","tests.test_agent_retained_memory","tests.test_agent_unicode_windows","tests.test_arrival_mail","tests.test_live_recall_batch","tests.test_peer_participation","tests.test_agent_mail_quota","tests.test_agent_mail_choice","tests.test_agent_cross_provider"]
class Immediate(unittest.TextTestResult):
    def addFailure(self,test,err):
        super().addFailure(test,err); print('IMMEDIATE_FAILURE',test.id(),flush=True); traceback.print_exception(*err)
    def addError(self,test,err):
        super().addError(test,err); print('IMMEDIATE_ERROR',test.id(),flush=True); traceback.print_exception(*err)
result=unittest.TextTestRunner(verbosity=2,resultclass=Immediate).run(unittest.defaultTestLoader.loadTestsFromNames(names))
print('ORDERED_SUMMARY',result.testsRun,len(result.failures),len(result.errors),len(result.skipped),flush=True)
sys.exit(not result.wasSuccessful() or bool(result.skipped))
