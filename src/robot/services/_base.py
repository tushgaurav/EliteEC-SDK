"""Shared helpers for the service mixins."""

from enum import IntEnum
from typing import Any, Dict, Optional, Sequence


class ServiceBase:
    """Interface that every service mixin relies on.

    :class:`robot.Robot` provides the real implementations.
    """

    def call(self, method: str, params: Optional[Dict[str, Any]] = None, timeout: Optional[float] = None) -> Any:
        raise NotImplementedError

    def send_only(self, method: str, params: Optional[Dict[str, Any]] = None) -> None:
        raise NotImplementedError


def floats(values: Sequence[float]) -> list:
    """Return ``values`` as a JSON-serialisable list of floats.

    Accepts lists, tuples and numpy arrays.
    """
    return [float(v) for v in values]


def ints(values: Sequence[int]) -> list:
    """Return ``values`` as a JSON-serialisable list of ints."""
    return [int(v) for v in values]


def params(**kwargs) -> Dict[str, Any]:
    """Build a parameter dict, dropping arguments that are ``None``.

    Optional controller parameters are omitted rather than sent as ``null``,
    so the controller applies its own default. Booleans and enum members are
    sent as plain integers (the manual documents these flags as ``int[0,1]``),
    and numpy scalars/arrays are converted to plain Python values.
    """
    out = {}
    for key, value in kwargs.items():
        if value is None:
            continue
        if isinstance(value, (bool, IntEnum)):
            value = int(value)
        elif hasattr(value, "tolist"):
            value = value.tolist()
        out[key] = value
    return out


def cond_params(cond_type=None, cond_num=None, cond_value=None, cond_judgment=None) -> Dict[str, Any]:
    """Optional stop-condition parameters shared by the motion commands."""
    return params(
        cond_type=None if cond_type is None else int(cond_type),
        cond_num=cond_num,
        cond_value=cond_value,
        cond_judgment=cond_judgment,
    )


def opt_int(value):
    return None if value is None else int(value)
