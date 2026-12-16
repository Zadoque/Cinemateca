"""Public catalog rules: at least 40 minutes and release year >= 1965."""
import math

MIN_RELEASE_YEAR = 1965
MIN_RUNTIME_MINUTES = 40
MIN_RUNTIME_SECONDS = MIN_RUNTIME_MINUTES * 60

def eligible_runtime(movie):
    seconds = movie.get('duration_seconds')
    minutes = movie.get('runtime')
    if not isinstance(minutes, (int, float)) or isinstance(minutes, bool) or not math.isfinite(minutes) or minutes < MIN_RUNTIME_MINUTES:
        return False
    if seconds is not None:
        return isinstance(seconds, (int, float)) and not isinstance(seconds, bool) and math.isfinite(seconds) and seconds >= MIN_RUNTIME_SECONDS
    return True


def eligible_year(movie):
    year = movie.get('year')
    return type(year) is int and year >= MIN_RELEASE_YEAR

def eligible_movie(movie):
    return eligible_year(movie) and eligible_runtime(movie)


def eligible_language(movie):
    info=movie.get('languages') or {}
    return bool({'pt','es'} & (set(info.get('audio_languages') or []) | set(info.get('subtitle_languages') or [])))

def eligible_public_movie(movie):
    return eligible_movie(movie) and eligible_language(movie)
