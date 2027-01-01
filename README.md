# Jarvis

A tiny command-line assistant written in Python, made while learning the basics.

## What Jarvis does

- Greets you with good morning, good afternoon or good evening, depending on the time
- Asks your name
- Keeps asking for commands until you say bye
- Listens and talks back in voice mode

| Command | What it does |
|---------|--------------|
| `time`  | Shows the current time |
| `date`  | Shows today's date |
| `note`  | Asks what to remember and saves it with today's date |
| `notes` | Shows all your saved notes, numbered |
| `open`  | Opens one of my websites, like `open leetcode`. On its own, it lists the sites |
| `voice` | Starts voice mode, so you can talk instead of type |
| `help`  | Lists the commands |
| `bye`   | Says goodbye and exits |

Commands work in any case, so `TIME` and `Time` both work.

## Voice mode

Type `voice`, wait for "Listening...", then speak. Jarvis prints what it heard, then prints its reply and says it out loud.

| Say something like | What happens |
|--------------------|--------------|
| "What time is it" | Tells the time |
| "What's the date" | Tells the date |
| "Take a note, buy milk" | Saves "buy milk" as a note |
| "Take a note" | Asks what to remember, then saves it |
| "Show my notes" | Reads your notes |
| "Open student vault" | Opens that website in the browser |
| "Open" | Lists the websites it can open |
| "Help" | Lists what you can say |
| "Stop listening", "stop" or "go back to typing" | Goes back to typing |
| "Goodbye" or "bye" | Says goodbye and exits |

Pressing Ctrl+C in voice mode also goes back to typing, and so does staying silent for about 25 seconds. Jarvis can't tell voices apart, so avoid using voice mode during a call. Speech recognition runs on your computer, so your voice isn't sent anywhere.

## How to run it

You need Python 3.

```
python jarvis.py
```

Typing needs no extra libraries. To use voice mode, set it up once:

1. Install the libraries:

   ```
   python -m pip install -r requirements.txt
   ```

2. Download the [small Indian English speech model](https://alphacephei.com/vosk/models/vosk-model-small-en-in-0.4.zip) (36 MB).
3. Unzip it into this project folder, so that `vosk-model-small-en-in-0.4` sits next to `jarvis.py`.
