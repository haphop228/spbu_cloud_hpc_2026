"""Estimate the load of the proposed video service in decimal SI units."""

import argparse
from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    sessions_per_day: int = 1_000_000
    viewing_seconds: int = 3_600
    peak_factor: float = 4
    playback_mbps: float = 4
    discovery_calls: int = 12
    progress_interval: int = 30
    renewal_interval: int = 720
    segment_seconds: int = 4
    titles: int = 10_000
    title_seconds: int = 7_200
    all_variants_mbps: float = 12
    copies: int = 2


def estimate(s: Scenario, hit_rate: float) -> dict[str, float]:
    """The hit rate is a fraction of bytes served by the CDN from cache."""
    if not 0 <= hit_rate <= 1:
        raise ValueError("hit_rate must be between 0 and 1")

    seconds_per_day = 86_400
    progress = s.viewing_seconds // s.progress_interval
    # Renew only while watching, never exactly at the end of a session.
    renewals = (s.viewing_seconds - 1) // s.renewal_interval
    api_calls = s.discovery_calls + 1 + renewals + progress
    sessions_per_second = s.sessions_per_day / seconds_per_day
    viewers = sessions_per_second * s.viewing_seconds * s.peak_factor
    peak_gbps = viewers * s.playback_mbps / 1_000
    media_seconds = s.titles * s.title_seconds
    return {
        "api_calls_per_session": api_calls,
        "avg_api_rps": sessions_per_second * api_calls,
        "peak_api_rps": sessions_per_second * api_calls * s.peak_factor,
        "peak_starts_per_second": sessions_per_second * s.peak_factor,
        "peak_viewers": viewers,
        "peak_segment_rps": viewers / s.segment_seconds,
        "peak_cdn_gbps": peak_gbps,
        "peak_origin_gbps": peak_gbps * (1 - hit_rate),
        "daily_video_pb": s.sessions_per_day * s.viewing_seconds * s.playback_mbps / 8e9,
        "encoded_tb": media_seconds * s.all_variants_mbps * s.copies / 8e6,
        "progress_gb_per_day": s.sessions_per_day * progress * 200 / 1e9,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hit-rate", type=float, default=0.97, help="byte hit ratio [0, 1]")
    args = parser.parse_args()
    if not 0 <= args.hit_rate <= 1:
        parser.error("--hit-rate must be between 0 and 1")
    for metric, value in estimate(Scenario(), args.hit_rate).items():
        print(f"{metric:25s} {value:12,.2f}")
