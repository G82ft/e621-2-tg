from argparse import ArgumentParser
from datetime import datetime
from os.path import abspath
from json import load, JSONDecodeError
from typing import Any

from api import get_posts, s, ORIGIN
from config import get, DEFAULT, get_last_id
from logs import get_logger

parser: ArgumentParser = ArgumentParser(
    description="Script for verifying config for e621-2-tg.",
    epilog="https://github.com/G82ft/e621-2-tg",
)

parser.add_argument(
    "config_path",
    nargs="?",
    default="config.json"
)
VALIDATION: tuple[tuple[str, Any, tuple | dict, bool], ...]
CONFIG_PATH: str = "config.json"

logger = get_logger(__name__)


def validate_config() -> None:
    logger.info(f'Validating "{abspath(CONFIG_PATH)}"...')
    invalid: bool = False

    for name, validate_arg, args, mand in VALIDATION:
        if is_default(name, config_path=CONFIG_PATH):
            logger.info(f'{name}: DEFAULT')
            continue
        if check := validate_arg(get(name, config_path=CONFIG_PATH), name, *args):
            logger.error(f"{name}: {check}")
            invalid = True
            if mand:
                break
            continue

        logger.info(f'{name}: OK')

    if invalid:
        invalidate()

    logger.info(f'CONFIG: OK')


def check_type(value: Any, name: str, type_: type | tuple[type, ...]) -> str:
    """
    :param value: Value to check
    :param name: Name of the parameter
    :param type_: Required type
    :return: Empty string if OK, error message if not
    """
    return not isinstance(value, type_) and f'{name} must be {type_.__name__}. ("{value}" is {type(value).__name__}).'


def check_range(value: Any, name: str, min_: int, max_: int) -> str:
    """
    Check if the value is int, then check if the value is in the range between min_ and max_.

    :param value: Value to check
    :param name: Name of the parameter
    :param min_: Minimum value
    :param max_: Maximum value
    :return: Empty string if OK, error message if not
    """
    return (
            check_type(value, name, int)
            or (
                    value not in range(min_, max_ + 1)
                    and f'{name} must be in range {min_}...{max_}.'
            )
    )


def check_options(value: Any, name: str, options: list) -> str:
    """
    Check if the value is the same type as the first option, then check if the value is one of the options.

    :param value: Value to check
    :param name: Name of the parameter
    :param options: Valid options for the value
    :return: Empty string if OK, error message if not
    """
    return (
            check_type(value, name, type(options[0]))
            or (
                    value not in options
                    and f'{name} must be in {options}.'
            )
    )


def check_config_path(config_path: str, name: str = "config_path") -> str:
    """
    Check if the config_path is a string, then check if config_path can be opened, then check if the file is a JSON file.

    :param config_path: Config path to check
    :param name: Name of the parameter
    :return: Empty string if OK, error message if not
    """
    if check := check_type(config_path, name, str):
        return check

    try:
        with open(config_path) as f:
            load(f)
    except FileNotFoundError:
        return f'File {abspath(config_path)} not found!'
    except JSONDecodeError:
        return f'{abspath(config_path)} is not a valid JSON!'

    return ''


def check_tags(tags: str, name: str = "tags") -> str:
    """
    Check if the tags is a string, then check if any posts match those tags (get_posts() with validate=True).

    :param tags: Tags to check
    :param name: Name of the parameter
    :return: Empty string if OK, error message if not
    """
    if check := check_type(tags, name, str):
        return check

    try:
        next(get_posts(tags, validate=True))
    except StopIteration:
        return f"{name} \"{tags}\" doesn't match any posts."

    return ''


def check_post_id(post_id: int, name: str = "post_id") -> str:
    """
    Checks if the post_id is an integer,
    then check if post with the post_id exists. If post_id is equal to -1, then the check will also pass (for end_id).

    If the parameter is start_id and use_last_id is True, and there is a valid last ID, then the check is skipped.

    :param post_id: Post ID to check
    :param name: Name of the parameter
    :return: Empty string if OK, error message if not
    """
    if name == "start_id" and get("use_last_id", config_path=CONFIG_PATH) and get_last_id() is not None:
        return ''

    if check := check_type(post_id, name, int):
        return check

    if post_id != -1 and "id" not in s.get(f"{ORIGIN}/posts/{post_id}.json").json():
        return f"Post with ID: {post_id} doesn't exist."

    return ''


def check_blacklist(blacklist: list, name: str = "blacklist") -> str:
    """
    Checks if the blacklist is a list, then iterates over every entry, checking their type and tags.

    :param blacklist: Blacklist to check
    :param name: Name of the parameter
    :return: Empty string if OK, error message if not
    """
    if check := check_type(blacklist, name, list):
        return check

    for entry in blacklist:
        if check := check_type(entry, f'item "{entry}"', str):
            return check

        if check := check_tags(entry, f'item'):
            return check

    return ''


def check_schedule(schedule: list, name: str = "schedule") -> str:
    """
    Checks if the schedule is a list, then iterates over every entry, checking their type and if it is parseable by
    datetime.strptime() with "%H:%M:%S" format.

    :param schedule: Schedule to check
    :param name: Name of the parameter
    :return: Empty string if OK, error message if not
    """
    if check := check_type(schedule, name, list):
        return check

    for time in schedule:
        if check := check_type(time, f'item "{time}"', str):
            return check

        try:
            datetime.strptime(time, '%H:%M:%S')
        except ValueError:
            return f'item "{time}" must be in HH:MM:SS format.'

    return ''


def is_default(name: str, *, config_path: str) -> bool:
    """
    Checks if parameter with the name is the same as default value.

    If the parameter is config_path, the check is skipped.
    If the parameter is start_id and use_last_id is True, and there is a valid last ID, then the check is skipped.

    :param name: Name of the parameter
    :param config_path: Config path
    :return: Empty string if OK, error message if not
    """
    if name == "start_id" and get("use_last_id", config_path=CONFIG_PATH) and get_last_id() is not None:
        return True
    if name == "config_path":
        return False
    return get(name, config_path=config_path) == DEFAULT[name]


def invalidate():
    logger.critical(f'CONFIG: FAILED')
    exit(1)

# Validation config
# (parameter_name, arguments_for_validating_function, validating_function, is_mandatory)
VALIDATION = (
    ("config_path", check_config_path, (), True),
    ("peer", check_type, (str,), False),
    ("tags", check_tags, (), False),
    ("post", check_options, (('sample', 'preview', 'link'),), False),
    ("no_sample", check_options, (('skip', 'preview', 'link'),), False),
    ("use_last_id", check_type, (bool,), False),
    ("start_id", check_post_id, (), False),
    ("end_id", check_post_id, (), False),
    ("start_page", check_range, (1, 750), False),
    ("end_page", check_range, (1, 750), False),
    ("schedule_limit", check_range, (1, 100), False),
    ("blacklist", check_blacklist, (), False),
    ("schedule", check_schedule, (), False),
    ("time_tolerance", check_type, (int,), False),
    ("reversed", check_type, (bool,), False),
)

if __name__ == "__main__":
    CONFIG_PATH = parser.parse_args().config_path
    validate_config()
