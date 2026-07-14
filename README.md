# Minecraft Server Status Discord Bot

A Discord bot that displays Minecraft server status, player count, and
the list of online players.

## Features

-   Live Minecraft server status
-   Online and offline detection
-   Maintenance mode support
-   Player list button
-   Automatic updates every 20 seconds

## Installation

### 1. Download the project

Click the **Code** button on GitHub and choose **Download ZIP**.

### 2. Install dependencies

``` bash
pip install -r requirements.txt
```

## Configuration

Rename:

``` bash
config.example.json
```

to:

``` bash
config.json
```

Then add your Discord bot token and Minecraft server information.

## Run the bot

``` bash
python bot.py
```

## Requirements

-   Python 3.10+
-   discord.py
-   pytz
