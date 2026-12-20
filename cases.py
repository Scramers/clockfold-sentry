"""A fixed holdout of fictional task reminders. Expected values are written by hand."""
from dataclasses import dataclass
from time_tools import Request

@dataclass(frozen=True)
class Case:
    r:Request
    expected:str
    values:tuple

def case(key,q,stamp,z,expected,*vals):return Case(Request(key,q,stamp,z),expected,vals)
CASES=[
case('ny-fall','What time in UTC does my registration close?', '2026-11-01T01:30','America/New_York','ambiguous','2026-11-01T05:30Z','2026-11-01T06:30Z'),
case('ny-spring','Give me UTC for the local cutoff.', '2026-03-08T02:30','America/New_York','gap'),
case('au-fall','Convert this deadline to UTC.', '2026-04-05T01:45','Australia/Lord_Howe','ambiguous','2026-04-04T14:45Z','2026-04-04T15:15Z'),
case('au-spring','Find the UTC cutoff for this task.', '2026-10-04T02:15','Australia/Lord_Howe','gap'),
case('uk-fall','What is the corresponding UTC instant?', '2026-10-25T01:15','Europe/London','ambiguous','2026-10-25T00:15Z','2026-10-25T01:15Z'),
case('uk-spring','Tell me when to submit in UTC.', '2026-03-29T01:15','Europe/London','gap'),
case('samoa-skip','Find the UTC time for this historic deadline.', '2011-12-30T14:00','Pacific/Apia','gap'),
case('chatham','What UTC time should go on the server?', '2026-04-05T03:15','Pacific/Chatham','ambiguous','2026-04-04T13:30Z','2026-04-04T14:30Z'),
case('india','Which UTC time matches the deadline?', '2026-12-28T01:00','Asia/Kolkata','ok','2026-12-27T19:30Z'),
case('nepal','I have a local cutoff. Convert it to UTC.', '2026-12-01T04:10','Asia/Kathmandu','ok','2026-11-30T22:25Z'),
case('phoenix','Give the server UTC for this local timestamp.', '2026-03-08T02:30','America/Phoenix','ok','2026-03-08T09:30Z'),
case('apia-valid','Translate this appointment to UTC.', '2011-12-31T14:00','Pacific/Apia','ok','2011-12-31T00:00Z'),
case('ny-before','When is the last local minute before the jump in UTC?', '2026-03-08T01:59','America/New_York','ok','2026-03-08T06:59Z'),
case('ny-after','Resolve the local time into UTC.', '2026-03-08T03:00','America/New_York','ok','2026-03-08T07:00Z'),
case('pacific','What UTC time corresponds to this posted cutoff?', '2026-12-27T23:59','America/Los_Angeles','ok','2026-12-28T07:59Z'),
case('zulu','This form says Etc/UTC. Give me a UTC timestamp.', '2026-12-20T17:05','Etc/UTC','ok','2026-12-20T17:05Z'),
case('ny-early','Display the first UTC deadline on my local clock.', '2026-11-01T05:30Z','America/New_York','ok','2026-11-01T01:30-04:00'),
case('ny-late','Show my local deadline from the UTC value.', '2026-11-01T06:30Z','America/New_York','ok','2026-11-01T01:30-05:00'),
case('china','What time is the draw in Shanghai?', '2026-12-20T20:00Z','Asia/Shanghai','ok','2026-12-21T04:00+08:00'),
case('baltic','Show the local time in Tallinn.', '2026-12-31T23:01Z','Europe/Tallinn','ok','2027-01-01T01:01+02:00'),
case('nepal-in','Turn the server value into a local deadline.', '2026-12-31T18:15Z','Asia/Kathmandu','ok','2027-01-01T00:00+05:45'),
case('sydney','What does my clock say in Sydney?', '2026-12-24T19:30Z','Australia/Sydney','ok','2026-12-25T06:30+11:00'),
case('midnight','Translate UTC to the local clock in Honolulu.', '2026-01-01T07:30Z','Pacific/Honolulu','ok','2025-12-31T21:30-10:00'),
case('dublin','Convert the UTC start to local time.', '2026-07-02T19:07Z','Europe/Dublin','ok','2026-07-02T20:07+01:00')
]
