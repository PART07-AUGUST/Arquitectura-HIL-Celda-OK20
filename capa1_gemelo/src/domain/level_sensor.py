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

    def measure_froth_height_mm(self, pulp_height_m: float, q_air_nm3_min: float) -> float:
        apparent_level_m = (
            pulp_height_m + self._params.gas_holdup_factor_m_per_nm3_min * q_air_nm3_min
        )
        noise_mm = (
            self._rng.gauss(0.0, self._params.sensor_noise_std_mm)
            if self._params.sensor_noise_std_mm > 0.0
            else 0.0
        )
        raw_mm = (self._params.overflow_lip_height_m - apparent_level_m) * 1000.0 + noise_mm
        return max(0.0, min(self._params.max_froth_height_mm, raw_mm))
