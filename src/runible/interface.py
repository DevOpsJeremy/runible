from importlib.metadata import entry_points

from .errors import (
    RunibleInterfacePluginLoadError,
    RunibleInterfacePluginNotFoundError,
    RunibleTooManyInterfacePlugins,
)

ENTRY_GROUP = "runible"


class Interface:
    @staticmethod
    def get_interface(name: str):
        eps = entry_points()
        if hasattr(eps, "select"):
            interface_plugins = [
                i
                for i in eps.select(group=ENTRY_GROUP)
                if isinstance(i, Interface) and i.name == name
            ]
        else:
            interface_plugins = [
                i
                for i in eps.get(ENTRY_GROUP, [])
                if isinstance(i, Interface) and i.name == name
            ]
        if len(interface_plugins) == 0:
            raise RunibleInterfacePluginNotFoundError(name, ENTRY_GROUP)

        interface_plugin = interface_plugins[0]

        if len(interface_plugins) > 1:
            preferred_plugins = [
                i
                for i in interface_plugins
                if getattr(i, "dist", None) is not None and i.dist.name == __package__
            ]
            if preferred_plugins:
                interface_plugin = preferred_plugins[0]
            else:
                raise RunibleTooManyInterfacePlugins(name, ENTRY_GROUP)
        try:
            return interface_plugin.load()
        except Exception as e:
            raise RunibleInterfacePluginLoadError(
                name, getattr(interface_plugin, "value", "<unknown>")
            ) from e
