import unittest
from unittest.mock import patch

from emwat_linux import service


class FakeSupervisor:
    def __init__(self):
        self.started = False
        self.stopped = False

    def start(self):
        self.started = True

    def stop(self):
        self.stopped = True


class ServiceTests(unittest.TestCase):
    def test_service_starts_bridge_waits_for_signal_and_stops_it(self):
        supervisor = FakeSupervisor()
        with (
            patch.object(service.threading, "Event") as event_factory,
            patch.object(service.signal, "signal") as signal_call,
        ):
            event = event_factory.return_value
            event.wait.return_value = None
            result = service.run_service(supervisor)

        self.assertEqual(result, 0)
        self.assertTrue(supervisor.started)
        self.assertTrue(supervisor.stopped)
        event.wait.assert_called_once_with()
        self.assertEqual(signal_call.call_count, 4)

    def test_start_failure_does_not_call_stop_and_restores_signal_handlers(self):
        class BrokenSupervisor(FakeSupervisor):
            def start(self):
                raise RuntimeError("start failed")

        with patch.object(service.signal, "signal") as signal_call:
            with self.assertRaisesRegex(RuntimeError, "start failed"):
                service.run_service(BrokenSupervisor())
        self.assertEqual(signal_call.call_count, 4)


if __name__ == "__main__":
    unittest.main()
