"""Public catalog duration rule: at least 40 minutes, without rounding up."""
import math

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
