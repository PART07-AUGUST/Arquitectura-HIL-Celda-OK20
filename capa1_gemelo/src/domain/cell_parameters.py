from dataclasses import dataclass


@dataclass(frozen=True)
class CellParameters:
    """Official OK-20 Rougher flotation cell parameters from the project specification."""

    cross_section_area_m2: float = 7.5
    overflow_lip_height_m: float = 2.70
    valve_kv_m3_h: float = 215.0
    gas_holdup_factor_m_per_nm3_min: float = 0.028
    initial_pulp_height_m: float = 2.28
    reference_pulp_height_m: float = 2.28
    min_pulp_height_m: float = 1.50
    max_pulp_height_m: float = 2.68
    initial_froth_height_mm: float = 250.0
    max_froth_height_mm: float = 500.0
    nominal_feed_flow_m3_h: float = 150.0
    min_feed_flow_m3_h: float = 90.0
    max_feed_flow_m3_h: float = 210.0
    nominal_air_flow_nm3_min: float = 6.5
    nominal_concentrate_flow_m3_h: float = 8.5
    initial_dart_valve_pct: float = 52.0
    feed_wave_amplitude_m3_h: float = 18.0
    feed_wave_period_s: float = 180.0
    feed_noise_std_m3_h: float = 1.5
    air_wave_amplitude_nm3_min: float = 0.8
    air_wave_period_s: float = 120.0
    air_noise_std_nm3_min: float = 0.08
    sensor_noise_std_mm: float = 1.2
    default_dt_s: float = 0.5
