"""Module to handle login on dashboard."""

from .controller import StreamlitUserAuthentication

__all__ = [
    "StreamlitUserAuthentication", "StreamlitUserAuthenticationLoginView"]


def __getattr__(name: str):
    """Load login view lazily to avoid import cycles with app singletons."""
    if name == "StreamlitUserAuthenticationLoginView":
        from .view import StreamlitUserAuthenticationLoginView
        return StreamlitUserAuthenticationLoginView
    msg = "module {mod!r} has no attribute {name!r}".format(
        mod=__name__, name=name)
    raise AttributeError(msg)