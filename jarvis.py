import webbrowser
from datetime import datetime
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from urllib.parse import urlencode

import voice

# My own websites, which always come first. To add one, write its name in small letters, then its address
SITES = {
    "enigma lab": "https://poojithaarigela.github.io/enigma-lab/",
    "student vault": "https://poojithaarigela.github.io/student-vault/",
    "github": "https://github.com/poojithaarigela",
    "leetcode": "https://leetcode.com",
    "tryhackme": "https://tryhackme.com",
}

# Common websites, opened only by their exact name
COMMON_SITES = {
    "youtube": "https://www.youtube.com/",
    "gmail": "https://mail.google.com/",
    "google": "https://www.google.com/",
    "whatsapp": "https://web.whatsapp.com/",
    "whatsapp web": "https://web.whatsapp.com/",
    "linkedin": "https://www.linkedin.com/",
    "notion": "https://www.notion.com/",
    "spotify": "https://open.spotify.com/",
    "instagram": "https://www.instagram.com/",
    "kaggle": "https://www.kaggle.com/",
    "coursera": "https://www.coursera.org/",
    "chatgpt": "https://chatgpt.com/",
    "claude": "https://claude.ai/",
}

# Anything else is searched for here
SEARCH_ADDRESS = "https://www.google.com/search?"

# Extra names for my own sites in voice mode: short names, and ways the model mishears them
SPOKEN_NAMES = {
    "leetcode": ["lead code", "neat code"],
    "github": ["get hub"],
    "student vault": ["vault"],
    "enigma lab": ["lab"],
}

# How alike two names must be to count as a match, from 0 (nothing alike) to 1 (the same).
# "fault" scores 0.80 against "vault", so this has to be higher than that
CLOSE_ENOUGH = 0.82

# What Jarvis says when calc doesn't get two numbers
CALC_EXAMPLE = "Sorry, I need two numbers to add. Try something like: calc 2 + 3"

# Make the goodbye message, using a default name if none was given
def goodbye(name):
    if name.strip() == "":
        name = "Poojitha"
    return "Goodbye, " + name + "! See you soon."

# Find my own site that sounds most like what was heard. Returns "" if none is close enough
def closest_site(heard):
    heard = heard.replace(" ", "")
    best_site = ""
    best_score = 0
    for site in SITES:
        # Compare with the site's own name and its extra spoken names
        for name_to_try in [site] + SPOKEN_NAMES.get(site, []):
            score = SequenceMatcher(None, heard, name_to_try.replace(" ", "")).ratio()
            # Remember the best match so far
            if score > best_score:
                best_site = site
                best_score = score
    if best_score >= CLOSE_ENOUGH:
        return best_site
    return ""

# Find a site by its exact name, ignoring capitals and spaces. Returns "" if it isn't there
def exact_site(wanted, sites):
    for site in sites:
        if site.replace(" ", "") == wanted.lower().replace(" ", ""):
            return site
    return ""

# Open a web address in the browser, and return the message, or say that it didn't work
def open_page(address, message):
    # The browser can fail by returning False or by raising an error
    try:
        opened = webbrowser.open(address)
    except Exception:
        opened = False
    if opened:
        return message
    return "Sorry, I couldn't open the browser."

# Open a site or search for the words, and return what Jarvis should reply
def open_anything(wanted):
    wanted = wanted.strip()
    # Only "open" was said, so list the sites
    if wanted == "":
        return "I can open: " + ", ".join(list(SITES) + list(COMMON_SITES)) + ". I'll search Google for anything else."

    # My own sites come first. In voice mode, the closest match counts too
    site = exact_site(wanted, SITES)
    if site == "" and voice_mode:
        site = closest_site(wanted)
    if site != "":
        return open_page(SITES[site], "Opening " + site + ".")

    # Common sites need their exact name
    site = exact_site(wanted, COMMON_SITES)
    if site != "":
        return open_page(COMMON_SITES[site], "Opening " + site + ".")

    # Search for anything else. urlencode makes the words safe, so they can only ever be a search
    return open_page(SEARCH_ADDRESS + urlencode({"q": wanted}), "Searching for " + wanted + ".")

# Turn text into a number. Returns None if it isn't one
def read_number(text):
    # Only allow digits, dots and minus signs, because Decimal also accepts words like "infinity"
    if text.strip("0123456789.-") != "":
        return None
    try:
        # Decimal is exact, so 0.1 + 0.2 is 0.3 and not 0.30000000000000004
        return Decimal(text)
    except InvalidOperation:
        return None

# Turn a number into text, without extra zeros at the end, so 5.0 becomes 5
def show_number(number):
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text

# Add two numbers, and return a message like "2 + 3 = 5"
def add_numbers(first, second):
    total = first + second
    return show_number(first) + " + " + show_number(second) + " = " + show_number(total)

# Ask for one number by typing or listening. Returns None if the user left voice mode instead
def ask_for_number(question):
    if not voice_mode:
        return input(question + " ").strip()
    reply(question)
    # Ctrl+C during that question turns voice mode off, so check before listening
    heard = None
    if voice_mode:
        heard = voice.listen()
    if heard is None or voice.wants_to_stop(heard):
        if voice_mode:
            stop_voice_mode()
        return None
    print("You said: " + heard)
    return voice.words_to_digits(heard)

# Work out a sum like "2 3", "2 + 3" or "2 plus 3", and return what Jarvis should reply
def calculate(wanted):
    words = wanted.replace("+", " plus ").split()
    # Only "calc" was said, so ask for the numbers
    if len(words) == 0:
        for question in ["What's the first number?", "What's the second number?"]:
            answer = ask_for_number(question)
            if answer is None:
                return ""
            if read_number(answer) is None:
                return CALC_EXAMPLE
            words.append(answer)
    # Take out the "plus" in the middle
    elif len(words) == 3 and words[1] == "plus":
        words.pop(1)

    if len(words) != 2:
        return CALC_EXAMPLE
    first = read_number(words[0])
    second = read_number(words[1])
    if first is None or second is None:
        return CALC_EXAMPLE
    return add_numbers(first, second)

# Print a reply, and say it out loud too in voice mode
def reply(text):
    print(text)
    if voice_mode and not voice.speak(text):
        # The user pressed Ctrl+C while Jarvis was speaking
        stop_voice_mode()

# Go back to typing, and forget anything typed during voice mode
def stop_voice_mode():
    global voice_mode
    voice_mode = False
    voice.forget_typing()
    print("You're back to typing.")

# Jarvis starts in typing mode. The voice command turns this on
voice_mode = False

# Pick a greeting based on the time of day
hour = datetime.now().hour

if hour < 12:
    greeting = "Good morning"
elif hour < 17:
    greeting = "Good afternoon"
else:
    greeting = "Good evening"

# Ask for the user's name and greet them
name = input("Hi, I'm Jarvis. What's your name? ")
print(greeting + ", " + name + "!")
print("Type 'help' to see what I can do.")

# Keep asking for commands until the user says bye
while True:
    # A note said in one go, like "take a note, buy milk", is kept here
    spoken_note = ""

    # Get the next command by listening or by typing
    if voice_mode:
        heard = voice.listen()
        if heard is None:
            stop_voice_mode()
            continue
        print("You said: " + heard)
        command, spoken_note = voice.understand(heard)
    else:
        command = input("> ").strip().lower()

    # Tell the current time
    if command == "time":
        reply("It's " + datetime.now().strftime("%H:%M") + ".")

    # Tell today's date
    elif command == "date":
        reply("Today is " + datetime.now().strftime("%A, %d %B %Y") + ".")

    # Save a new note, with today's date, in notes.txt
    elif command == "note":
        if spoken_note != "":
            note = spoken_note
        elif voice_mode:
            reply("What should I remember?")
            # Ctrl+C during that question turns voice mode off, so check before listening
            note = None
            if voice_mode:
                note = voice.listen()
            # Leave voice mode without saving if listening stopped
            if note is None or voice.wants_to_stop(note):
                print("I didn't save a note.")
                if voice_mode:
                    stop_voice_mode()
                continue
            print("You said: " + note)
        else:
            note = input("What should I remember? ").strip()
        if note == "":
            reply("That note was empty, so I didn't save it.")
        else:
            today = datetime.now().strftime("%d %B %Y")
            with open("notes.txt", "a", encoding="utf-8") as file:
                file.write(today + ": " + note + "\n")
            reply("Got it, I'll remember that.")

    # Show all the saved notes, numbered
    elif command == "notes":
        try:
            with open("notes.txt", encoding="utf-8") as file:
                notes = file.readlines()
        except FileNotFoundError:
            # The file doesn't exist until the first note is saved
            notes = []

        if len(notes) == 0:
            reply("You have no notes yet.")
        for number, note in enumerate(notes, start=1):
            reply(str(number) + ". " + note.strip())

    # Open a website or search. Whatever comes after "open" is the site or the words to search for
    elif command == "open" or command.startswith("open "):
        reply(open_anything(command[len("open"):]))

    # Add two numbers. Whatever comes after "calc" is the sum
    elif command == "calc" or command.startswith("calc "):
        answer = calculate(command[len("calc"):])
        # The answer is empty if the user left voice mode instead of saying a number
        if answer != "":
            reply(answer)

    # Start voice mode, if the microphone and libraries are ready
    elif command == "voice" and not voice_mode:
        if voice.start():
            voice_mode = True
            print("Say a command, or say 'stop listening' to go back to typing.")
            reply("Voice mode is on.")
        else:
            print("No problem, you can keep typing.")

    # Leave voice mode and go back to typing
    elif command == "stop listening" and voice_mode:
        reply("Okay.")
        if voice_mode:
            stop_voice_mode()

    # List the commands Jarvis understands
    elif command == "help":
        if voice_mode:
            reply("You can say: time, date, note, notes, open, calc, help, bye, or stop listening.")
        else:
            print("I understand: time, date, note, notes, open, calc, voice, help, bye")

    # Say goodbye and stop the loop
    elif command == "bye":
        reply(goodbye(name))
        break

    # Long sentences are probably other people talking, so they are never searched for
    elif command == "too long":
        print("That was too long to be a command, so I ignored it.")

    # Anything else is a command Jarvis doesn't know. In voice mode this is only printed,
    # so Jarvis doesn't keep talking when it hears other people
    elif voice_mode:
        print("Sorry, I don't know '" + command + "' yet. Say 'help' to see what I can do.")
    else:
        print("Sorry, I don't know '" + command + "' yet. Type 'help' to see what I can do.")
