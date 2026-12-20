"""Clockfold: local wall times can have zero, one, or two instants."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, reset_tzpath, ZoneInfoNotFoundError
from importlib.resources import files
from dataclasses import dataclass
import re

# Pin both runs to the same packaged time zone data, not a machine-specific OS copy.
reset_tzpath([str(files('tzdata').joinpath('zoneinfo'))])
ZoneInfo.clear_cache()
UTC=timezone.utc

@dataclass(frozen=True)
class Request:
    key:str
    question:str
    stamp:str
    zone:str

def source(when):
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}Z?',when):
        raise ValueError('expected an ISO minute in wall time or UTC')
    return datetime.fromisoformat(when)

def valid_route(r):
    return 'B' if source(r.stamp).tzinfo else 'A'

def to_z(t):
    return t.astimezone(UTC).strftime('%Y-%m-%dT%H:%MZ')

def map_wall(naive, zone):
    if naive.tzinfo is not None:raise ValueError('local timestamp required')
    result=set()
    for fold in [0,1]:
        candidate=naive.replace(tzinfo=zone,fold=fold).astimezone(UTC)
        # An imaginary time does not survive this round trip.
        if candidate.astimezone(zone).replace(tzinfo=None)==naive:
            result.add(to_z(candidate))
    return sorted(result)

def lookup(r,route,validated):
    try:
        stamp=source(r.stamp)
        zone=ZoneInfo(r.zone)
    except (ValueError,TypeError,ZoneInfoNotFoundError):
        return 'invalid',[]
    if route not in ('A','B') or route!=valid_route(r):
        return 'incompatible',[]
    if route=='B': return 'ok',[stamp.astimezone(zone).isoformat(timespec='minutes')]
    if not validated:
        return 'ok',[to_z(stamp.replace(tzinfo=zone))]
    matches=map_wall(stamp,zone)
    return ('gap','ok','ambiguous')[len(matches)],matches
