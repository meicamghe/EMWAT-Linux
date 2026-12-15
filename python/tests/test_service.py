import unittest
from unittest.mock import patch

from emwat_linux import service
from emwat_linux.bridge_supervisor import BridgeSupervisorState


class FakeSupervisor:
    def __init__(self):
        self.started = False
        self.stopped = False
        self.state = BridgeSupervisorState.IDLE
        self.failure = None

    def start(self):
        self.started = True
        self.state = BridgeSupervisorState.RUNNING

    def stop(self):
        self.stopped = True
        self.state = BridgeSupervisorState.STOPPED


class ServiceTests(unittest.TestCase):
    def test_service_starts_bridge_waits_for_signal_and_stops_it(self):
        supervisor = FakeSupervisor()
        with (
            patch.object(service.threading, "Event") as event_factory,
            patch.object(service.signal, "signal") as signal_call,
        ):
            event = event_factory.return_value
            event.wait.return_value = True
            result = service.run_service(supervisor)

        self.assertEqual(result, 0)
        self.assertTrue(supervisor.started)
        self.assertTrue(supervisor.stopped)
        event.wait.assert_called_once_with(service._SUPERVISOR_POLL_SECONDS)
        self.assertEqual(signal_call.call_count, 4)

    def test_runtime_failure_after_start_exits_nonzero_and_attempts_cleanup(self):
        supervisor = FakeSupervisor()
        failure = RuntimeError("simulated_serving_thread_failure")
        supervisor.failure = failure

        with (
            patch.object(service.threading, "Event") as event_factory,
            patch.object(service.signal, "signal"),
        ):
            event = event_factory.return_value
            event.wait.return_value = False

            # The serving thread failed after start; the supervisor exposes
            # that state to the service monitor.
            original_start = supervisor.start

            def start_then_fail():
                original_start()
                supervisor.state = BridgeSupervisorState.FAILED

            supervisor.start = start_then_fail
            with self.assertRaisesRegex(
                RuntimeError, "bridge_supervisor_runtime_failed"
            ) as raised:
                service.run_service(supervisor)

        self.assertIs(raised.exception.__cause__, failure)
        self.assertTrue(supervisor.stopped)

    def test_start_failure_does_not_call_stop_and_restores_signal_handlers(self):
        class BrokenSupervisor(FakeSupervisor):
            def start(self):
                raise RuntimeError("start failed")

        with patch.object(service.signal, "signal") as signal_call:
            broken = BrokenSupervisor()
            with self.assertRaisesRegex(RuntimeError, "start failed"):
                service.run_service(broken)
        self.assertFalse(broken.stopped)
        self.assertEqual(signal_call.call_count, 4)


if __name__ == "__main__":
    unittest.main()
