import random

from src.domain.cell_parameters import CellParameters


class LevelSensor:
    """Simulates virtual level transmitter LIT-101 measuring froth depth in mm."""

    def __init__(
        self,
        parameters: CellParameters,
        rng_seed: int | None = None,
    ) -> None:
        self._params = parameters
        self._rng = random.Random(rng_seed)
        self._noise_override_mm: float | None = None
        self._frozen_value_mm: float | None = None

    def set_noise_override(self, noise_std_mm: float | None) -> None:
        if noise_std_mm is None:
            self._noise_override_mm = None
            return
        self._noise_override_mm = max(0.0, float(noise_std_mm))

    def set_frozen(self, frozen_value_mm: float | None) -> None:
        self._frozen_value_mm = None if frozen_value_mm is None else float(frozen_value_mm)

    def reset_faults(self) -> None:
        self._noise_override_mm = None
        self._frozen_value_mm = None

    def measure_froth_height_mm(self, pulp_height_m: float, q_air_nm3_min: float) -> float:
        if self._frozen_value_mm is not None:
            return max(0.0, min(self._params.max_froth_height_mm, self._frozen_value_mm))

        apparent_level_m = (
            pulp_height_m + self._params.gas_holdup_factor_m_per_nm3_min * q_air_nm3_min
        )
        active_noise_std = (
            self._params.sensor_noise_std_mm
            if self._noise_override_mm is None
            else self._noise_override_mm
        )
        noise_mm = (
            self._rng.gauss(0.0, active_noise_std) if active_noise_std > 0.0 else 0.0
        )
        raw_mm = (self._params.overflow_lip_height_m - apparent_level_m) * 1000.0 + noise_mm
        return max(0.0, min(self._params.max_froth_height_mm, raw_mm))
