"""Run exact archived Pro History scripts with a native fresh test fixture."""
from unittest import TestCase
from tests import test_event_replay_scale as scale
import history_compare, history_page, history_visibility

class HistoryStats(TestCase):
    fixture=scale.PostgresReplayScope.fixture

    def test_r5_exact_installed_history_pages(self):
        history_page.check(self)

    def test_r4_preserved_history_plan_variants(self):
        history_compare.check(self)

    def test_r5_preserved_relay_visibility(self):
        history_visibility.check(self)
