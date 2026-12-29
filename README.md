# I2PShare

Share files, receive files, host a static website or chat over I2P, from the command line.

**Status: experimental.** It has not been tested against a real I2P router. Do not rely on it for anonymity yet.

## Requirements

- Python 3.10 or newer
- [i2pd](https://i2pd.website) or Java I2P, running with the SAM bridge enabled (port 7656)

## Install on macOS

Install [Homebrew](https://brew.sh) first, then:

    brew install i2pd pipx python@3.12
    pipx ensurepath
    pipx install poetry

Close and reopen Terminal. Start the I2P router, then get the code:

    brew services start i2pd
    # On this GitHub page: Code > Download ZIP, unzip it,
    # then open a terminal in the unzipped folder

### Desktop app

    cd desktop
    poetry env use "$(brew --prefix python@3.12)/bin/python3.12"
    poetry install
    poetry run i2pshare

### Command line

From the project folder (if you are in `desktop`, run `cd ..` first):

    "$(brew --prefix python@3.12)/bin/python3.12" -m venv .venv
    . .venv/bin/activate
    pip install ./cli

i2pd can need several minutes after its first start before shares work.

## Install on Linux (Ubuntu or Debian)

    sudo apt install i2pd python3-venv
    sudo systemctl start i2pd
    # On this GitHub page: Code > Download ZIP, unzip it,
    # then open a terminal in the unzipped folder
    python3 -m venv .venv
    . .venv/bin/activate
    pip install ./cli

## Use

    i2pshare-cli FILE              # share a file
    i2pshare-cli --receive         # receive files
    i2pshare-cli --website FOLDER  # host a static website
    i2pshare-cli --chat            # chat
    i2pshare-cli --help

Send the printed `.b32.i2p` address to the other person, who opens it in a browser set up for I2P. For private shares they also need the printed password (any username).

## Limitations

- Anyone with the address can reach the login prompt.
- Other users on the same computer can reach the local web server.
- Closing right after a transfer may cut off data still queued in the router.

Router settings (`sam_address`, `sam_port`, `http_proxy_address`, `http_proxy_port`) are in `i2pshare.json`.

## Credits and licence

This is a modified version of OnionShare, copyright Micah Lee and contributors, changed in 2026 to use I2P. It is not affiliated with or endorsed by that project. Licensed under GPL-3.0-or-later; see `LICENSE.txt`.
