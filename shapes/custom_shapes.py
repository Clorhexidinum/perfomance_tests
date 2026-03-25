from locust import LoadTestShape


class StepLoadShape(LoadTestShape):
    step_time = 60
    step_users = 10
    spawn_rate = 5
    max_steps = 5

    def tick(self) -> tuple[int, float] | None:
        run_time = int(self.get_run_time())
        current_step = run_time // self.step_time
        if current_step >= self.max_steps:
            return None
        return ((current_step + 1) * self.step_users, float(self.spawn_rate))


class SpikeLoadShape(LoadTestShape):
    base_users = 10
    spike_users = 100
    spawn_rate = 20
    spike_start_second = 60
    spike_duration_seconds = 30
    total_duration_seconds = 180

    def tick(self) -> tuple[int, float] | None:
        run_time = int(self.get_run_time())
        if run_time > self.total_duration_seconds:
            return None
        in_spike = self.spike_start_second <= run_time < self.spike_start_second + self.spike_duration_seconds
        users = self.spike_users if in_spike else self.base_users
        return (users, float(self.spawn_rate))


class RampLoadShape(LoadTestShape):
    start_users = 1
    target_users = 100
    ramp_duration_seconds = 300
    spawn_rate = 10

    def tick(self) -> tuple[int, float] | None:
        run_time = int(self.get_run_time())
        if run_time > self.ramp_duration_seconds:
            return None
        ratio = run_time / self.ramp_duration_seconds
        users = int(self.start_users + (self.target_users - self.start_users) * ratio)
        return (max(users, self.start_users), float(self.spawn_rate))
