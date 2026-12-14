class AirValveActuator:
    """Simulates the FCV-102 air injection valve with first-order lag and flow conversion."""

    def __init__(
        self,
        initial_position_pct: float,
        time_constant_s: float,
        nominal_air_flow_m3_min: float,
    ) -> None:
        if time_constant_s < 0.0:
            raise ValueError("time_constant_s must be non-negative")
        if nominal_air_flow_m3_min < 0.0:
            raise ValueError("nominal_air_flow_m3_min must be non-negative")
        clamped = self._clamp_pct(initial_position_pct)
        self._command_pct: float = clamped
        self._position_pct: float = clamped
        self._time_constant_s: float = time_constant_s
        self._nominal_air_flow_m3_min: float = nominal_air_flow_m3_min

    @property
    def command_pct(self) -> float:
        return self._command_pct

    @property
    def position_pct(self) -> float:
        return self._position_pct

    @property
    def opening_fraction(self) -> float:
        return self._position_pct / 100.0

    @property
    def air_flow_m3_min(self) -> float:
        return self.opening_fraction * self._nominal_air_flow_m3_min

    def set_command(self, command_pct: float) -> None:
        self._command_pct = self._clamp_pct(command_pct)

    def step(self, dt_s: float) -> float:
        if dt_s <= 0.0:
            raise ValueError("dt_s must be positive")
        if self._time_constant_s == 0.0:
            self._position_pct = self._command_pct
            return self._position_pct

        alpha = min(1.0, dt_s / self._time_constant_s)
        self._position_pct += alpha * (self._command_pct - self._position_pct)
        self._position_pct = self._clamp_pct(self._position_pct)
        return self._position_pct

    def reset(self, position_pct: float) -> None:
        clamped = self._clamp_pct(position_pct)
        self._command_pct = clamped
        self._position_pct = clamped

    @staticmethod
    def _clamp_pct(value: float) -> float:
        return max(0.0, min(100.0, float(value)))
