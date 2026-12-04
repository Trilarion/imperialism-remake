"""
Provide server network client functionality.

Copyright (c) 2026 The Imperialism Remake team
"""

from imperialism_remake.base import network as base_network


class ServerNetworkClient(base_network.NetworkClient):
    """
    Server network client.
    """

    def __init__(self, *args, **kwargs) -> None:
        """
        Initialize the instance.

        Args:
            *args: Value used for args.
            **kwargs: Value used for kwargs.
        """
        super().__init__(*args, **kwargs)

        # important properties
        self.subscribed_to_chat = False
        self.name = ''
