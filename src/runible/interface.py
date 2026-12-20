ENTRY_GROUP = "runible"


class Interface:

    @staticmethod
    def get_interface(self, name: str):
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
            raise click.UsageError(
                f"The '{name}' interface plugin was not found in entry-point group '{ENTRY_GROUP}'. "
                "Make sure the plugin is installed so entry points are registered."
            )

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
                raise click.UsageError(
                    f"Multiple {ENTRY_GROUP} plugins named '{name}' were found; please uninstall the extra plugin(s)"
                )
        try:
            return interface_plugin.load()
        except Exception as e:
            raise click.UsageError(
                f"Failed to load interface plugin '{name}' from '{getattr(interface_plugin, 'value', '<unknown>')}'"
            ) from e
