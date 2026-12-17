#!/bin/sh
# Devium for Mac (Apple chip) BETA: step 1 of 2, run in macOS (Terminal).
#
#   curl -fsSL https://raw.githubusercontent.com/yeeboein/devium-linux/main/apple-silicon/install-macos.sh | sh
#
# What it does: checks this is an Apple chip Mac, tells you what is about to happen, then starts the Asahi Arch Linux
# ARM installer (the asahi-alarm project's, which does the dangerous part: making room next to macOS and registering
# Linux with Apple's boot system). Devium doesn't rewrite that part: it has been tested on real Macs by its authors.
# Step 2 (inside the new Arch system) turns it into Devium: see the end of this script, or docs/MACBOOK.md.
#
# Asahi's installer and the asahi-alarm bootstrap are their own projects; their licences and credits are theirs.
set -e

if [ ! -e /System ]; then
    echo "This is step 1 and runs in macOS. You appear to be on Linux or another system."
    echo "If Arch is already running on your Apple chip Mac, go straight to step 2:"
    echo "  curl -fsSL https://raw.githubusercontent.com/yeeboein/devium-linux/main/tools/devium-for-apple-silicon.sh | sudo bash"
    exit 1
fi
if [ "$(uname -m)" != "arm64" ]; then
    echo "This is for Macs with Apple's own chip (M1 and newer). This Mac is an Intel Mac: use the normal"
    echo "\"Devium for Mac\" ISO from the Devium releases page instead."
    exit 1
fi

cat <<'TXT'

  Devium for Mac (Apple chip) BETA, step 1 of 2
  ---------------------------------------------
  This starts the Asahi Arch Linux ARM installer. It will:
    - ask how much disk space to give Linux (macOS is shrunk to make room; your files stay),
    - install Arch Linux ARM next to macOS,
    - leave macOS working. Hold the power button at start-up to choose which one to start.

  Before you go on:
    * Make a Time Machine backup. Resizing a disk is safe when it works, but this is your data.
    * Plug the Mac in. Don't close the lid or turn it off while it runs.
    * MacBook Air and Pro with M1, M2 and M3 are supported by Asahi. M4 and the MacBook Neo are not yet:
      the installer will say so, and nothing is changed.
    * This is new and not tested by us on every Mac. If anything looks wrong, stop and ask on the Devium Discord.

TXT
printf "Type yes to start: "
read -r answer < /dev/tty
[ "$answer" = "yes" ] || { echo "Cancelled. Nothing was changed."; exit 0; }

echo
echo "Starting the Asahi Arch Linux ARM installer..."
curl -fsSL https://asahi-alarm.org/installer-bootstrap.sh | sh

cat <<'TXT'

  Step 2 of 2 (after the install finishes and you have started the new Arch system):
  connect to the internet, open a terminal and run:

    curl -fsSL https://raw.githubusercontent.com/yeeboein/devium-linux/main/tools/devium-for-apple-silicon.sh | sudo bash

  Restart when it says Done, and you're in Devium.
TXT
