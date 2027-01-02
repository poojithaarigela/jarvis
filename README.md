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
| `open`  | Opens one of my websites, like `open leetcode`, or a common one, like `open youtube`. Searches Google for anything else, like `open cat videos`. On its own, it lists the sites |
| `calc`  | Adds two numbers, like `calc 2 3`, `calc 2 + 3` or `calc 2 plus 3`. On its own, it asks for the numbers |
| `voice` | Starts voice mode, so you can talk instead of type |
| `help`  | Lists the commands |
| `bye`   | Says goodbye and exits |

Commands work in any case, so `TIME` and `Time` both work.

## Voice mode

Type `voice`, wait for "Listening...", then speak. Jarvis stops recording after about a second of silence. It prints what it heard, then prints its reply and says it out loud.

| Say something like | What happens |
|--------------------|--------------|
| "What time is it" | Tells the time |
| "What's the date" | Tells the date |
| "Take a note, buy milk" | Saves "buy milk" as a note |
| "Take a note" | Asks what to remember, then saves it |
| "Show my notes" | Reads your notes |
| "Open student vault" | Opens that website in the browser |
| "Open YouTube" | Opens a common website |
| "Open cat videos" | Searches Google for "cat videos" |
| "Open" | Lists the websites it can open |
| "Calculate two plus three" | Adds the numbers and says the answer |
| "Help" | Lists what you can say |
| "Stop listening", "stop" or "go back to typing" | Goes back to typing |
| "Goodbye" or "bye" | Says goodbye and exits |

Pressing Ctrl+C in voice mode also goes back to typing, and so does staying silent for about 25 seconds. Jarvis can't tell voices apart, so avoid using voice mode during a call. Speech recognition runs on your computer, so your voice isn't sent anywhere. If you ask Jarvis to open something it doesn't know, those words are sent to Google as a search. Sentences of more than 8 words are ignored, unless they are notes. A recording can be up to 30 seconds long.

## How to run it

You need Python 3.

```
python jarvis.py
```

Typing needs no extra libraries. Voice mode uses [faster-whisper](https://pypi.org/project/faster-whisper/), which doesn't work with Python 3.15 yet, so use Python 3.14 for it. On Windows, set it up once in this project folder:

1. Make a separate place for the libraries:

   ```
   py -3.14 -m venv .venv
   ```

2. Install them:

   ```
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

Then start Jarvis like this whenever you want to use voice mode:

```
.venv\Scripts\python jarvis.py
```

The first time you type `voice`, Jarvis downloads its speech model (about 500 MB) into the folder `whisper-small.en`. After that, voice mode works without the internet. It's free and needs no account.
