#!/usr/bin/env python3
# This file is used to build the Snapcraft and Flatpak packages
import setuptools

# The version must be hard-coded because Snapcraft won't have access to ../cli
version = "2.7.3"

setuptools.setup(
    name="i2pshare",
    version=version,
    long_description="Securely and anonymously share files, host websites, and chat with friends using the I2P network",
    author="Micah Lee",
    author_email="micah@micahflee.com",
    maintainer="Micah Lee",
    maintainer_email="micah@micahflee.com",
    url="https://geti2p.net",
    license="GPLv3",
    keywords="i2p, share, i2pshare, i2p, anonymous, web server",
    classifiers=[
        "Programming Language :: Python :: 3",
        "Framework :: Flask",
        "Topic :: Communications :: File Sharing",
        "Topic :: Security :: Cryptography",
        "License :: OSI Approved :: GNU General Public License v3 or later (GPLv3+)",
        "Intended Audience :: End Users/Desktop",
        "Operating System :: OS Independent",
        "Environment :: Web Environment",
    ],
    packages=[
        "i2pshare",
        "i2pshare.tab",
        "i2pshare.tab.mode",
        "i2pshare.tab.mode.share_mode",
        "i2pshare.tab.mode.receive_mode",
        "i2pshare.tab.mode.website_mode",
        "i2pshare.tab.mode.chat_mode",
    ],
    package_data={
        "i2pshare": [
            "resources/*",
            "resources/images/*",
            "resources/locale/*",
        ]
    },
    entry_points={
        "console_scripts": [
            "i2pshare = i2pshare:main",
        ],
    },
)
