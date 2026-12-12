import importlib.util
import sys
from datetime import datetime
from pathlib import Path
from types import ModuleType


PACKAGE_ROOT = Path(__file__).parents[1] / "custom_components" / "volets_intelligents"
PACKAGE_NAME = "volets_intelligents_test"
package = ModuleType(PACKAGE_NAME)
package.__path__ = [str(PACKAGE_ROOT)]
sys.modules[PACKAGE_NAME] = package


def _load(name):
    spec = importlib.util.spec_from_file_location(f"{PACKAGE_NAME}.{name}", PACKAGE_ROOT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


const = _load("const")
engine = _load("engine")

ACTION_CLOSE = const.ACTION_CLOSE
ACTION_OPEN = const.ACTION_OPEN
KIND_HEAT = const.KIND_HEAT
MODE_AUTO = const.MODE_AUTO
CoverInputs = engine.CoverInputs
CoverRuntime = engine.CoverRuntime
Env = engine.Env
decide = engine.decide
schedule_due = engine.schedule_due


def _cover(**overrides):
    cover = {
        "entity_id": "cover.chambre",
        "enabled": True,
        "schedule_open_enabled": True,
        "schedule_close_enabled": True,
        "close_method": "position",
        "close_position": 10,
        "open_position": 100,
        "window_entities": [],
        "block_close_if_open": True,
        "window_open_action": "block",
        "wind_sensitive": False,
        "allow_open_closed_in": [],
    }
    cover.update(overrides)
    return cover


def _env(now, **overrides):
    env = Env(
        now=now,
        mode=MODE_AUTO,
        scenario_key="summer",
        scenario={"kind": KIND_HEAT},
        schedule_open_at=now.replace(hour=7, minute=30),
        schedule_close_at=now.replace(hour=21),
    )
    for key, value in overrides.items():
        setattr(env, key, value)
    return env


def test_open_disabled_does_not_disable_evening_close():
    now = datetime(2026, 12, 12, 21, 5)
    cover = _cover(schedule_open_enabled=False)
    rt = CoverRuntime()
    env = _env(now)

    due = schedule_due(cover, rt, env)

    assert due is not None
    assert due[0] == ACTION_CLOSE
    decision = decide(cover, CoverInputs(available=True, state="open", position=100), rt, env)
    assert decision.action == ACTION_CLOSE


def test_close_disabled_does_not_disable_morning_open():
    now = datetime(2026, 12, 12, 7, 35)
    cover = _cover(schedule_close_enabled=False)
    rt = CoverRuntime()
    env = _env(now)

    due = schedule_due(cover, rt, env)

    assert due is not None
    assert due[0] == ACTION_OPEN
    decision = decide(cover, CoverInputs(available=True, state="closed", position=0), rt, env)
    assert decision.action == ACTION_OPEN
