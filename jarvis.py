from datetime import datetime

# Make the goodbye message, using a default name if none was given
def goodbye(name):
    if name.strip() == "":
        name = "Poojitha"
    return "Goodbye, " + name + "! See you soon."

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
    command = input("> ").strip().lower()

    # Tell the current time
    if command == "time":
        print("It's " + datetime.now().strftime("%H:%M") + ".")

    # Tell today's date
    elif command == "date":
        print("Today is " + datetime.now().strftime("%A, %d %B %Y") + ".")

    # Save a new note, with today's date, in notes.txt
    elif command == "note":
        note = input("What should I remember? ").strip()
        if note == "":
            print("That note was empty, so I didn't save it.")
        else:
            today = datetime.now().strftime("%d %B %Y")
            with open("notes.txt", "a", encoding="utf-8") as file:
                file.write(today + ": " + note + "\n")
            print("Got it, I'll remember that.")

    # Show all the saved notes, numbered
    elif command == "notes":
        try:
            with open("notes.txt", encoding="utf-8") as file:
                notes = file.readlines()
        except FileNotFoundError:
            # The file doesn't exist until the first note is saved
            notes = []

        if len(notes) == 0:
            print("You have no notes yet.")
        for number, note in enumerate(notes, start=1):
            print(str(number) + ". " + note.strip())

    # List the commands Jarvis understands
    elif command == "help":
        print("I understand: time, date, note, notes, help, bye")

    # Say goodbye and stop the loop
    elif command == "bye":
        print(goodbye(name))
        break

    # Anything else is a command Jarvis doesn't know
    else:
        print("Sorry, I don't know '" + command + "' yet. Type 'help' to see what I can do.")
