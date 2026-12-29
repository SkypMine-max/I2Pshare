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

import base64
import hashlib
import importlib.metadata as importlib_metadata
import importlib.resources as importlib_resources
import os
import platform
import random
import requests
import socket
import sys
import threading
import time
import shutil
import re
import tempfile

import colorama
from colorama import Fore, Back, Style

from .settings import Settings


class Common:
    """
    The Common object is shared amongst all parts of I2PShare.
    """

    def __init__(self, verbose=False):
        self.verbose = verbose

        colorama.init(autoreset=True)

        # The platform I2PShare is running on
        self.platform = platform.system()
        if self.platform.endswith("BSD") or self.platform == "DragonFly":
            self.platform = "BSD"

        # The current version of I2PShare
        self.version = importlib_metadata.version(__package__)

    def display_banner(self):
        """
        Print the I2P Share banner
        """
        print(f"\n  I2P Share {self.version}\n  Share files and chat over I2P\n")

    def load_settings(self, config=None):
        """
        Loading settings, optionally from a custom config json file.
        """
        self.settings = Settings(self, config)
        self.settings.load()

    def log(self, module, func, msg=None):
        """
        If verbose mode is on, log error messages to stdout
        """
        if self.verbose:
            timestamp = time.strftime("%b %d %Y %X")
            final_msg = f"{Fore.LIGHTBLACK_EX + Style.DIM}[{timestamp}]{Style.RESET_ALL} {Fore.WHITE + Style.DIM}{module}.{func}{Style.RESET_ALL}"
            if msg:
                final_msg = (
                    f"{final_msg}{Fore.WHITE + Style.DIM}: {msg}{Style.RESET_ALL}"
                )
            print(final_msg)

    def get_resource_path(self, filename):
        """
        Returns the absolute path of a resource
        """
        ref = importlib_resources.files("i2pshare_cli.resources") / filename
        with importlib_resources.as_file(ref) as path:
            self.log("Common", "get_resource_path", f"filename={filename}, path={str(path)}")
            return str(path)


    def build_data_dir(self):
        """
        Returns the path of the I2PShare data directory.
        """
        if self.platform == "Windows":
            try:
                appdata = os.environ["APPDATA"]
                i2pshare_data_dir = f"{appdata}\\I2PShare"
            except Exception:
                # If for some reason we don't have the 'APPDATA' environment variable
                # (like running tests in Linux while pretending to be in Windows)
                try:
                    xdg_config_home = os.environ["XDG_CONFIG_HOME"]
                    i2pshare_data_dir = f"{xdg_config_home}/i2pshare"
                except Exception:
                    i2pshare_data_dir = os.path.expanduser("~/.config/i2pshare")
        elif self.platform == "Darwin":
            i2pshare_data_dir = os.path.expanduser(
                "~/Library/Application Support/I2PShare"
            )
        else:
            try:
                xdg_config_home = os.environ["XDG_CONFIG_HOME"]
                i2pshare_data_dir = f"{xdg_config_home}/i2pshare"
            except Exception:
                i2pshare_data_dir = os.path.expanduser("~/.config/i2pshare")

        # Modify the data dir if running tests
        if getattr(sys, "i2pshare_test_mode", False):
            i2pshare_data_dir += "-testdata"

        os.makedirs(i2pshare_data_dir, 0o700, True)
        return i2pshare_data_dir

    def build_cache_dir(self):
        """
        Returns the path of the I2PShare cache directory, which holds
        non-essential data that can safely be deleted. On Linux and BSD this
        follows the XDG Base Directory Specification (~/.cache/i2pshare).
        """
        xdg_cache_home = os.environ.get("XDG_CACHE_HOME", "")
        if not os.path.isabs(xdg_cache_home):
            xdg_cache_home = os.path.expanduser("~/.cache")

        i2pshare_cache_dir = os.path.join(xdg_cache_home, "i2pshare")

        # Modify the cache dir if running tests
        if getattr(sys, "i2pshare_test_mode", False):
            i2pshare_cache_dir += "-testdata"

        os.makedirs(i2pshare_cache_dir, 0o700, True)
        return i2pshare_cache_dir

    def build_tmp_dir(self):
        """
        Returns path to a folder that can hold temporary files
        """
        if self.platform == "Darwin":
            # macOS Application Support contains a space, which makes Unix
            # socket targets unsuitable for a TCP forward target.
            # Keep all temporary files in the per-user system temp area.
            dirname = "i2pshare"
            if getattr(sys, "i2pshare_test_mode", False):
                dirname += "-testdata"
            tmp_dir = os.path.join(tempfile.gettempdir(), dirname)
        else:
            base_dir = (
                self.build_data_dir()
                if self.platform == "Windows"
                else self.build_cache_dir()
            )
            tmp_dir = os.path.join(base_dir, "tmp")

        os.makedirs(tmp_dir, mode=0o700, exist_ok=True)
        return tmp_dir

    def build_persistent_dir(self):
        """
        Returns the path to the folder that holds persistent files
        """
        persistent_dir = os.path.join(self.build_data_dir(), "persistent")
        os.makedirs(persistent_dir, 0o700, True)
        return persistent_dir

    def build_password(self, word_count=2):
        """
        Returns a random string made of words from the wordlist, such as "deter-trig".
        """
        with open(self.get_resource_path("wordlist.txt")) as f:
            wordlist = f.read().split()

        r = random.SystemRandom()
        return "-".join(r.choice(wordlist) for _ in range(word_count))

    def build_username(self, word_count=2):
        """
        Returns a random string made of words from the wordlist, such as "deter-trig".
        """
        with open(self.get_resource_path("wordlist.txt")) as f:
            wordlist = f.read().split()

        r = random.SystemRandom()
        return "-".join(r.choice(wordlist) for _ in range(word_count))

    def is_flatpak(self):
        """
        Returns True if I2PShare is running in a Flatpak sandbox
        """
        return os.environ.get("FLATPAK_ID") == "org.i2pshare.I2PShare"

    def is_snapcraft(self):
        """
        Returns True if I2PShare is running in a Snapcraft sandbox
        """
        return os.environ.get("SNAP_INSTANCE_NAME") == "i2pshare"

    @staticmethod
    def random_string(num_bytes, output_len=None):
        """
        Returns a random string with a specified number of bytes.
        """
        b = os.urandom(num_bytes)
        h = hashlib.sha256(b).digest()[:16]
        s = base64.b32encode(h).lower().replace(b"=", b"").decode("utf-8")
        if not output_len:
            return s
        return s[:output_len]

    @staticmethod
    def split_filesize(b):
        """
        Splits a filesize into a human readable value and the index of its
        unit, where 0 is bytes, 1 is KiB, 2 is MiB, and so on.
        """
        thresh = 1024.0
        if b < thresh:
            return b, 0
        u = 1
        b /= thresh
        while b >= thresh:
            b /= thresh
            u += 1
        return b, u

    @staticmethod
    def human_readable_filesize(b):
        """
        Returns filesize in a human readable format.
        """
        units = ("B", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB", "ZiB", "YiB")
        value, u = Common.split_filesize(b)
        return "{:.1f} {}".format(value, units[u])

    @staticmethod
    def parse_human_readable_filesize(size_str):
        """
        Parse a human readable filesize such as "100mb", "1 GiB" or "512" into
        an integer number of bytes. Uses base 1024, matching the KiB/MiB/GiB
        units produced by human_readable_filesize(). A bare number is treated
        as bytes. Raises ValueError if the string cannot be parsed.
        """
        match = re.match(r"^\s*([0-9]+(?:\.[0-9]+)?)\s*([a-zA-Z]*)\s*$", str(size_str))
        if not match:
            raise ValueError(f"Invalid filesize: {size_str}")

        value = float(match.group(1))
        unit = match.group(2).lower()
        multipliers = {
            "": 1,
            "b": 1,
            "k": 1024,
            "kb": 1024,
            "kib": 1024,
            "m": 1024**2,
            "mb": 1024**2,
            "mib": 1024**2,
            "g": 1024**3,
            "gb": 1024**3,
            "gib": 1024**3,
            "t": 1024**4,
            "tb": 1024**4,
            "tib": 1024**4,
        }
        if unit not in multipliers:
            raise ValueError(f"Unknown filesize unit: {unit}")

        return int(value * multipliers[unit])

    @staticmethod
    def format_seconds(seconds):
        """Return a human-readable string of the format 1d2h3m4s"""
        days, seconds = divmod(seconds, 86400)
        hours, seconds = divmod(seconds, 3600)
        minutes, seconds = divmod(seconds, 60)

        human_readable = []
        if days:
            human_readable.append("{:.0f}d".format(days))
        if hours:
            human_readable.append("{:.0f}h".format(hours))
        if minutes:
            human_readable.append("{:.0f}m".format(minutes))
        if seconds or not human_readable:
            human_readable.append("{:.0f}s".format(seconds))
        return "".join(human_readable)

    @staticmethod
    def estimated_time_remaining(bytes_downloaded, total_bytes, started):
        now = time.time()
        time_elapsed = now - started  # in seconds
        download_rate = bytes_downloaded / time_elapsed
        remaining_bytes = total_bytes - bytes_downloaded
        eta = remaining_bytes / download_rate
        return Common.format_seconds(eta)

    @staticmethod
    def get_available_port(min_port, max_port):
        """
        Find a random available port within the given range.
        """
        with socket.socket() as tmpsock:
            while True:
                try:
                    tmpsock.bind(("127.0.0.1", random.randint(min_port, max_port)))
                    break
                except OSError:
                    pass
            _, port = tmpsock.getsockname()
        return port

    @staticmethod
    def dir_size(start_path):
        """
        Calculates the total size, in bytes, of all of the files in a directory.
        """
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(start_path):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                if not os.path.islink(fp):
                    total_size += os.path.getsize(fp)
        return total_size


class AutoStopTimer(threading.Thread):
    """
    Background thread sleeps t hours and returns.
    """

    def __init__(self, common, time):
        threading.Thread.__init__(self)

        self.common = common

        self.daemon = True
        self.time = time

    def run(self):
        self.common.log(
            "AutoStopTimer", f"Server will shut down after {self.time} seconds"
        )
        time.sleep(self.time)
        return 1
