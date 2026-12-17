import math
import random

from src.domain.cell_parameters import CellParameters


class DisturbanceGenerator:
    """Generates Rougher feed (Q_in) and air flow (Q_air) profiles per specification."""

    def __init__(
        self,
        parameters: CellParameters,
        rng_seed: int | None = None,
    ) -> None:
        self._params = parameters
        self._rng = random.Random(rng_seed)
        self._manual_q_in_m3_h: float | None = None
        self._manual_q_air_nm3_min: float | None = None

    @property
    def manual_q_in_m3_h(self) -> float | None:
        return self._manual_q_in_m3_h

    @property
    def manual_q_air_nm3_min(self) -> float | None:
        return self._manual_q_air_nm3_min

    def set_manual_q_in(self, q_in_m3_h: float | None) -> None:
        if q_in_m3_h is None:
            self._manual_q_in_m3_h = None
            return
        self._manual_q_in_m3_h = max(
            self._params.min_feed_flow_m3_h,
            min(self._params.max_feed_flow_m3_h, float(q_in_m3_h)),
        )

    def set_manual_q_air(self, q_air_nm3_min: float | None) -> None:
        if q_air_nm3_min is None:
            self._manual_q_air_nm3_min = None
            return
        self._manual_q_air_nm3_min = max(0.0, min(12.0, float(q_air_nm3_min)))

    def sample_feed_flow_m3_h(self, sim_time_s: float) -> float:
        if self._manual_q_in_m3_h is not None:
            return self._manual_q_in_m3_h

        wave = self._params.feed_wave_amplitude_m3_h * math.sin(
            2.0 * math.pi * sim_time_s / self._params.feed_wave_period_s
        )
        noise = (
            self._rng.gauss(0.0, self._params.feed_noise_std_m3_h)
            if self._params.feed_noise_std_m3_h > 0.0
            else 0.0
        )
        raw_q_in = self._params.nominal_feed_flow_m3_h + wave + noise
        return max(
            self._params.min_feed_flow_m3_h,
            min(self._params.max_feed_flow_m3_h, raw_q_in),
        )

    def sample_air_flow_nm3_min(
        self,
        sim_time_s: float,
        sp_aire: float | None = None,
    ) -> float:
        if sp_aire is not None:
            return max(0.0, float(sp_aire))
        if self._manual_q_air_nm3_min is not None:
            return self._manual_q_air_nm3_min

        wave = self._params.air_wave_amplitude_nm3_min * math.cos(
            2.0 * math.pi * sim_time_s / self._params.air_wave_period_s
        )
        noise = (
            self._rng.gauss(0.0, self._params.air_noise_std_nm3_min)
            if self._params.air_noise_std_nm3_min > 0.0
            else 0.0
        )
        return max(0.0, self._params.nominal_air_flow_nm3_min + wave + noise)
