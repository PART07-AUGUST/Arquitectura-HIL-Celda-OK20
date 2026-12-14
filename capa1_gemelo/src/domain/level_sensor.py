import random


class LevelSensor:
    """Simulates virtual level transmitter LIT-101 measuring froth depth in mm."""

    def __init__(
        self,
        overflow_lip_height_m: float,
        air_level_gain_m: float,
        nominal_air_fraction: float,
        noise_std_mm: float = 0.5,
        rng_seed: int | None = None,
    ) -> None:
        if overflow_lip_height_m <= 0.0:
            raise ValueError("overflow_lip_height_m must be positive")
        if noise_std_mm < 0.0:
            raise ValueError("noise_std_mm must be non-negative")
        self._overflow_lip_height_m = overflow_lip_height_m
        self._air_level_gain_m = air_level_gain_m
        self._nominal_air_fraction = nominal_air_fraction
        self._noise_std_mm = noise_std_mm
        self._rng = random.Random(rng_seed)

    def measure_froth_height_mm(self, pulp_height_m: float, air_opening_fraction: float) -> float:
        air_offset_m = self._air_level_gain_m * (
            air_opening_fraction - self._nominal_air_fraction
        )
        apparent_pulp_height_m = pulp_height_m + air_offset_m
        raw_froth_m = max(
            0.0,
            min(self._overflow_lip_height_m, self._overflow_lip_height_m - apparent_pulp_height_m),
        )
        noise_mm = (
            self._rng.gauss(0.0, self._noise_std_mm) if self._noise_std_mm > 0.0 else 0.0
        )
        measured_mm = raw_froth_m * 1000.0 + noise_mm
        max_mm = self._overflow_lip_height_m * 1000.0
        return max(0.0, min(max_mm, measured_mm))
