import math
import re
import time

from dataclasses import dataclass
from enum import Enum

from android_cookbook.activity_lifecycle import run_adb_command

PACKAGE = "com.example.androidcookbook.fixture"
ACTIVITY = ".FullDisplayActivity"
COMPONENT = f"{PACKAGE}/{ACTIVITY}"

class DisplayDiagnosticsError(RuntimeError):
    pass


class DisplayMode(str, Enum):
    BLOCKING = "blocking"
    ASYNC = "async"


class DisplayEventType(str, Enum):
    DISPLAYED = "displayed"
    FULLY_DRAWN = "fully_drawn"


class DisplayStatus(str, Enum):
    COMPLETE = "complete"
    MISSING_TTFD = "missing_ttfd"
    MISSING_TTID = "missing_ttid"
    INVALID = "invalid"


@dataclass(frozen=True)
class DisplayEvent:
    event_type: DisplayEventType
    component: str
    duration_ms: int


@dataclass(frozen=True)
class DisplayTiming:
    component: str
    ttid_ms: int | None
    ttfd_ms: int | None
    status: DisplayStatus

    @property
    def display_gap_ms(self) -> int | None:
        
        if self.status != DisplayStatus.COMPLETE:
            return None
        
        if self.ttid_ms is None or self.ttfd_ms is None:
            return None
        
        return self.ttfd_ms - self.ttid_ms

DURATION_PATTERN = re.compile(
    r"\+?"
    r"(?:(?P<days>\d+)d)?"
    r"(?:(?P<hours>\d+)h)?"
    r"(?:(?P<minutes>\d+)m)?"
    r"(?:(?P<seconds>\d+)s)?"
    r"(?:(?P<milliseconds>\d+)ms)?"
)

DISPLAY_PATTERN = re.compile(
    r"\b(?P<event>Displayed|Fully drawn)\s+"
    r"(?P<component>[\w.$]+/[\w.$]+)"
    r"(?:\s+for user \d+)?"
    r":\s*(?P<duration>\+?[0-9a-z]+)"
    r"(?=\s|$)",
    re.IGNORECASE,
)

FRAMEWORK_TAG_PATTERN = re.compile(
    r"\b(?:ActivityTaskManager|ActivityManager)"
    r"\s*(?:\(\s*\d+\s*\))?\s*:"
)

def parse_duration_ms(value: str) -> int:

    match = DURATION_PATTERN.fullmatch(
        value.strip()
    )

    if match is None:
        raise ValueError(
            f"Invalid duration: {value!r}"
        )
    
    parts = match.groupdict()

    if all(item is None for item in parts.values()):
        raise ValueError(
            f"Empty duration: {value!r}"
        )
    
    def number(key: str) -> int:
        return int(parts[key] or 0)
    
    return (
        number("days") * 86400000
        + number("hours") * 3600000
        + number("minutes") * 60000
        + number("seconds") * 1000
        + number("milliseconds")
    )


def normalize_component(component: str) -> str:

    package, separator, activity = component.partition("/")

    if not separator or not package or not activity:
        raise ValueError(
            f"Invalid component: {component}"
        )
    
    if activity.startswith("."):
        activity = package + activity
    
    return f"{package}/{activity}"


def parse_display_events(
    output: str,
) -> list[DisplayEvent]:

    events: list[DisplayEvent] = []

    for line in output.splitlines():

        if not FRAMEWORK_TAG_PATTERN.search(line):
            continue
        
        match = DISPLAY_PATTERN.search(line)

        if match is None:
            continue
        
        try:
            duration_ms = parse_duration_ms(
                match.group("duration")
            )

            component = normalize_component(
                match.group("component")
            )

        except ValueError:
            continue
        
        event_name = match.group("event").lower()

        event_type = DisplayEventType.DISPLAYED if event_name == "displayed" else DisplayEventType.FULLY_DRAWN

        events.append(
            DisplayEvent(
                event_type=event_type,
                component=component,
                duration_ms=duration_ms,
            )
        )
    
    return events


def extract_display_timing(
    events: list[DisplayEvent],
    component: str = COMPONENT,
) -> DisplayTiming:

    target = normalize_component(component)

    ttid_ms = None
    ttfd_ms = None

    displayed_count = 0
    fully_drawn_count = 0

    for event in events:

        if event.component != target:
            continue
        
        if event.event_type == DisplayEventType.DISPLAYED:
            displayed_count += 1
            ttid_ms = event.duration_ms
        
        elif event.event_type == DisplayEventType.FULLY_DRAWN:
            fully_drawn_count += 1
            ttfd_ms = event.duration_ms
    
    if displayed_count > 1 or fully_drawn_count > 1:

        # Multiple launches cannot be safely
        # correlated within one observation window.
        status = DisplayStatus.INVALID
    
    elif ttid_ms is None:

        status = DisplayStatus.MISSING_TTID
    
    elif ttfd_ms is None:

        status = DisplayStatus.MISSING_TTFD
    
    elif ttfd_ms < ttid_ms:

        status = DisplayStatus.INVALID
    
    else:

        status = DisplayStatus.COMPLETE
    
    return DisplayTiming(
        component=target,
        ttid_ms=ttid_ms,
        ttfd_ms=ttfd_ms,
        status=status,
    )


def validate_delay(delay_ms: int) -> None:

    if type(delay_ms) is not int or not 0 <= delay_ms <= 10000:
        raise ValueError(
            "delay_ms must be an integer between 0 and 10000"
        )
    

def launch_full_display_activity(
    serial: str,
    *,
    mode: DisplayMode = DisplayMode.ASYNC,
    delay_ms: int = 1500,
    report_fully_drawn: bool = True,
) -> str:

    validate_delay(delay_ms)

    if not isinstance(mode, DisplayMode):
        raise ValueError("Invalud display mode")
    
    if type(report_fully_drawn) is not bool:
        raise ValueError("report_fully_drawn must be boolean")
    
    output = run_adb_command(
        serial,
        "shell",
        "am",
        "start",
        "-W",
        "-n",
        COMPONENT,
        "--es",
        "cookbook_display_mode",
        mode.value,
        "--el",
        "cookbook_delay_ms",
        str(delay_ms),
        "--ez",
        "cookbook_report_fully_drawn",
        str(report_fully_drawn).lower(),
        timeout=30.0,
    )

    if not re.search(
        r"^Status:\s*ok\s*$",
        output,
        re.MULTILINE,
    ):
        raise DisplayDiagnosticsError(f"Activity launch failed: {output}")
    
    return output


def read_display_logcat(
    serial: str,
    *,
    timeout: float = 10.0,
) -> str:

    return run_adb_command(
        serial,
        "logcat",
        "-d",
        "-v",
        "brief",
        "-s",
        "ActivityTaskManager:I",
        "ActivityManager:I",
        "CookbookDisplay:I",
        "*:S",
        timeout=timeout,
    )


@dataclass(frozen=True)
class DisplayObservation:
    timing: DisplayTiming
    raw_logcat: str


def wait_for_full_display(
    serial: str,
    *,
    component: str = COMPONENT,
    timeout_seconds: float = 15.0,
    poll_interval: float = 0.2,
) -> DisplayObservation:

    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")
    
    if not math.isfinite(poll_interval) or poll_interval <= 0:
        raise ValueError("poll_interval must be positive")
    
    deadline = time.monotonic() + timeout_seconds

    raw_logcat = ""

    timing = extract_display_timing(
        [],
        component,
    )

    while True:

        remaining = deadline - time.monotonic()

        if remaining <= 0:
            break
        
        raw_logcat = read_display_logcat(
            serial,
            timeout=min(10.0, remaining),
        )

        events = parse_display_events(raw_logcat)

        timing = extract_display_timing(
            events,
            component,
        )

        if timing.status in {DisplayStatus.COMPLETE, DisplayStatus.INVALID}:
            break
        
        remaining = deadline - time.monotonic()

        if remaining > 0:
            time.sleep(min(poll_interval, remaining))
        
    return DisplayObservation(
        timing=timing,
        raw_logcat=raw_logcat,
    )