# -*- coding: utf-8 -*-
"""
I2PShare | https://geti2p.net

Copyright (C) 2014-2022 Micah Lee, et al. <micah@micahflee.com>

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""

import os
from .common import AutoStopTimer


class I2PShare(object):
    """
    I2PShare is the main application class. Pass in options and run
    start_i2p_service and it will do the magic.
    """

    def __init__(self, common, i2p, local_only=False, autostop_timer=0):
        self.common = common

        self.common.log("I2PShare", "__init__")

        # The I2P object
        self.i2p = i2p

        self.hidserv_dir = None
        self.i2p_host = None
        self.port = None

        # Listen on a unix socket instead of TCP, if possible
        self.unix_socket = None
        self.unix_socket_dir = None
        self._unix_socket_decided = False

        # do not use I2P -- for development
        self.local_only = local_only

        # optionally shut down after N hours
        self.autostop_timer = autostop_timer
        # init auto-stop timer thread
        self.autostop_timer_thread = None

    def choose_port(self):
        """
        Choose a random port.
        """
        try:
            self.port = self.common.get_available_port(17600, 17650)
        except Exception:
            raise OSError("Cannot find an available I2PShare port")

    def choose_unix_socket(self, mode):
        """
        Choose a unix socket path, or None to use a TCP port.
        """
        # SAM can only forward to TCP, never to a unix socket
        return None

    def start_i2p_service(self, mode, mode_settings, await_publication=True):
        """
        Start the i2pshare i2p service.
        """
        self.common.log("I2PShare", "start_i2p_service")

        if not self.port:
            self.choose_port()

        self.choose_unix_socket(mode)

        if self.autostop_timer > 0:
            self.autostop_timer_thread = AutoStopTimer(self.common, self.autostop_timer)

        if self.local_only:
            self.i2p_host = f"127.0.0.1:{self.port}"
            if not mode_settings.get("general", "public"):
                self.auth_string = (
                    "E2GOT5LTUTP3OAMRCRXO4GSH6VKJEUOXZQUC336SRKAHTTT5OVSA"
                )
            return

        self.i2p_host = self.i2p.start_i2p_service(
            mode, mode_settings, self.port, await_publication, self.unix_socket
        )

        if not mode_settings.get("general", "public"):
            self.auth_string = self.i2p.auth_string

    def stop_i2p_service(self, mode_settings):
        """
        Stop the i2p service
        """
        self.i2p.stop_i2p_service(mode_settings)

        # Clean up and forget the socket, so a restart picks a new one
        if self.unix_socket_dir:
            try:
                self.unix_socket_dir.cleanup()
            except OSError:
                pass
        self.unix_socket_dir = None
        self.unix_socket = None
        self._unix_socket_decided = False
