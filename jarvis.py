from datetime import datetime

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

    # List the commands Jarvis understands
    elif command == "help":
        print("I understand: time, date, help, bye")

    # Say goodbye and stop the loop
    elif command == "bye":
        print("Goodbye, " + name + "! See you soon.")
        break

    # Anything else is a command Jarvis doesn't know
    else:
        print("Sorry, I don't know '" + command + "' yet. Type 'help' to see what I can do.")
