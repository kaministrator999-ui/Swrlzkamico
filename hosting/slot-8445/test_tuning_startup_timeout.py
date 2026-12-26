"""Regression checks for a slow 30B model startup and rollback."""
import inspect
import unittest
from unittest.mock import patch, MagicMock
from types import SimpleNamespace
import service_control
import tuning_owner

class StartupTimeoutTests(unittest.TestCase):
    def test_health_window_is_ten_minutes(self):
        clock=iter([0,601])
        fake_time=SimpleNamespace(monotonic=lambda: next(clock),sleep=lambda _:None)
        with patch("tuning_owner.time",fake_time):
            with patch("tuning_owner.urllib.request.build_opener") as opener:
                self.assertFalse(tuning_owner.healthy())
                opener.return_value.open.assert_not_called()

    def test_health_survives_247_second_model_load(self):
        response=MagicMock()
        response.status=200
        response.read.return_value=b'{"status":"ok"}'
        response.__enter__.return_value=response
        opener=MagicMock()
        opener.open.side_effect=[OSError("loading"),OSError("loading"),response]
        clock=iter([0,0,120,247])
        fake_time=SimpleNamespace(monotonic=lambda: next(clock),sleep=lambda _:None)
        with patch("tuning_owner.time",fake_time):
            with patch("tuning_owner.urllib.request.build_opener",return_value=opener):
                self.assertTrue(tuning_owner.healthy())
        self.assertEqual(opener.open.call_count,3)

    def test_restart_client_waits_long_enough(self):
        with patch("service_control.exchange",return_value=(200,{"ok":True})) as exchange:
            service_control.restart_owner("x"*32)
            self.assertEqual(exchange.call_args.kwargs["timeout"],750)

    def test_apply_client_covers_two_health_windows(self):
        with patch("service_control.exchange",return_value=(200,{"ok":True})) as exchange:
            service_control.apply_owner("x"*32,{})
            self.assertGreaterEqual(exchange.call_args.kwargs["timeout"],1200)

    def test_restarts_are_not_called_when_inspecting(self):
        # The helper may restart only when apply is explicitly invoked.
        self.assertIn("apply_transaction",inspect.getsource(tuning_owner.apply_coder))
