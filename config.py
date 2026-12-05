import os.path
from datetime import datetime, timedelta
from itertools import cycle, chain
from json import load, dump

from classes.anything import Anything

DEFAULT: dict[str, str | int | bool | Anything | list[str]] = {
    "peer": "me",
    "tags": "order:score meme",
    "post": "preview",
    "no_sample": "skip",
    "use_last_id": False,
    "start_id": Anything(),
    "end_id": -1,
    "start_page": 1,
    "end_page": 1,
    "schedule_limit": 10,
    "blacklist": [
        "rating:e",
        "rating:q"
    ],
    "schedule": [
        "12:00:00"
    ],
    "time_tolerance": 60,
    "reversed": False
}

cached: dict[str, str | int | bool | Anything | list[str]] = {}


def get(key: str, *,
        config_path: str = "config.json") -> str | int | bool | Anything | list[str]:
    """
    If the key is not present in the DEFAULT variable, KeyError is raised.
    If the key "config_path", config_path parameter is returned.
    If the key is "start_id" and "use_last_id" is true, then the value for last_id is returned.

    :param key: Configuration parameter name
    :param config_path: Config file path
    :return: Configuration parameter value
    """
    if key == "config_path":
        return config_path
    if key not in DEFAULT:
        raise KeyError(key)
    elif key == "start_id":
        if get("use_last_id", config_path=config_path) and (last_id := get_last_id()) is not None:
            return last_id

    global cached
    if cached:
        return cached.get(key, DEFAULT[key])

    with open(config_path, "r", encoding="utf-8") as f:
        cached = load(f)
        return cached.get(key, DEFAULT[key])


def get_schedule(start_from: datetime):
    """
    Infinite schedule generator

    :param start_from: Datetime to start from (i.e. now or latest post)
    """
    schedule: list = get("schedule").copy()
    schedule.sort()
    start_from = start_from.replace(microsecond=0)

    # Iterate until the latest time is reached (if the scheduling stopped in the middle of the schedule)
    for i, time in enumerate(schedule):
        parsed = datetime.strptime(time, "%H:%M:%S")
        dt_time = timedelta(hours=start_from.hour, minutes=start_from.minute, seconds=start_from.second)
        pars_time = timedelta(hours=parsed.hour, minutes=parsed.minute, seconds=parsed.second)
        if pars_time - timedelta(seconds=get("time_tolerance")) > dt_time:
            break
    else:
        start_from = start_from + timedelta(days=1)
        i = 0

    # Used only as a day counter, scheduling time is modified using replaced()
    start_from = start_from.replace(hour=0, minute=0, second=0)

    # [''] is a mark for the end of the schedule. When it is reached, a day is added
    for time in chain(schedule[i:] + [''], cycle(schedule + [''])):
        if not time:
            start_from = start_from + timedelta(days=1)
            continue

        repl = replaced(start_from, time)
        yield repl


def replaced(dt: datetime, time: str) -> datetime:
    parsed = datetime.strptime(time, "%H:%M:%S")
    return dt.replace(hour=parsed.hour, minute=parsed.minute, second=parsed.second)


def get_last_id():
    if os.path.isfile("last_id.json"):
        with open("last_id.json", "r") as f:
            return load(f)["id"]

    return None


def set_last_id(last_id: int):
    with open("last_id.json", "w") as f:
        dump({"id": last_id}, f)
