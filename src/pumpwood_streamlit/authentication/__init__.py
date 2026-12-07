"""Module for autentication asssociated with Streamlit dashboards."""
import importlib

# Controlers
from pumpwood_streamlit.authentication.abc.controller import (
    StreamlitAuthenticationABC, )
from pumpwood_streamlit.authentication.login.controller import (
    StreamlitUserAuthentication)
from pumpwood_streamlit.authentication.pumpwood.controller import (
    StreamlitPumpwoodAuthentication)


__all__ = [
    "StreamlitAuthenticationABC",
    "StreamlitUserAuthentication",
    "StreamlitUserAuthenticationLoginView",
    "StreamlitPumpwoodAuthentication",
]

_LAZY_EXPORTS = {
    "StreamlitUserAuthenticationLoginView": (
        "pumpwood_streamlit.authentication.login.view",
        "StreamlitUserAuthenticationLoginView",
    ),
}


def __getattr__(name: str):
    """Load login view lazily to avoid import cycles with app singletons."""
    if name in _LAZY_EXPORTS:
        module_path, attr_name = _LAZY_EXPORTS[name]
        module = importlib.import_module(module_path)
        return getattr(module, attr_name)
    msg = "module {mod!r} has no attribute {name!r}".format(
        mod=__name__, name=name)
    raise AttributeError(msg)