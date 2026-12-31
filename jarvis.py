from datetime import datetime

import voice

# Make the goodbye message, using a default name if none was given
def goodbye(name):
    if name.strip() == "":
        name = "Poojitha"
    return "Goodbye, " + name + "! See you soon."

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
            reply("You can say: time, date, note, notes, help, bye, or stop listening.")
        else:
            print("I understand: time, date, note, notes, voice, help, bye")

    # Say goodbye and stop the loop
    elif command == "bye":
        reply(goodbye(name))
        break

    # Anything else is a command Jarvis doesn't know. In voice mode this is only printed,
    # so Jarvis doesn't keep talking when it hears other people
    elif voice_mode:
        print("Sorry, I don't know '" + command + "' yet. Say 'help' to see what I can do.")
    else:
        print("Sorry, I don't know '" + command + "' yet. Type 'help' to see what I can do.")
