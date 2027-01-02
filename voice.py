# Jarvis's voice: speaking out loud, listening, and matching phrases to commands.
# The voice libraries are only loaded when they are needed, so typing works without them.
import gc
import queue
import time
from pathlib import Path

# The speech model is downloaded once, into a folder next to this file
MODEL_NAME = "small.en"
MODEL_FOLDER = Path(__file__).parent / ("whisper-" + MODEL_NAME)
MODEL_SIZE = "500 MB"

# Names the model should expect to hear, so it spells them correctly
HOTWORDS = ("Enigma Lab, Student Vault, GitHub, LeetCode, TryHackMe, Jarvis, "
            "YouTube, Spotify, Instagram, Kaggle, Coursera, ChatGPT, Claude")

# Whisper needs 16000 samples a second. The microphone sends them in pieces this many seconds long
SAMPLE_RATE = 16000
SECONDS_PER_PIECE = 0.1

# How much sound to throw away before listening, so Jarvis doesn't hear the end of its own reply
SECONDS_TO_SKIP = 0.5

# How long to measure the room noise. Speech must be this many times louder than the noise
SECONDS_OF_ROOM_NOISE = 0.5
TIMES_LOUDER = 3

# Even in a silent room, anything quieter than this isn't speech (0 is silence, 1 is the loudest)
QUIETEST_SPEECH = 0.005

# Sounds shorter than this are ignored, like a click or a tap
SHORTEST_SPEECH = 0.2

# Keep this much sound from before the speech started, so the first word isn't cut off
SECONDS_TO_KEEP_BEFORE = 0.5

# A sentence ends after this much silence, or when it reaches the longest length
SECONDS_OF_SILENCE = 1
LONGEST_RECORDING = 30

# Jarvis goes back to typing after this many seconds without hearing any words
SECONDS_BEFORE_GIVING_UP = 25

# Commands are short. Anything longer is probably other people talking (notes can be any length)
MOST_COMMAND_WORDS = 8

# How many seconds to wait for any sound data before deciding the microphone is gone
MICROPHONE_TIMEOUT = 5

# Polite words to skip at the start, so "hey jarvis please tell me the time" still works
OPENING_WORDS = ["hey", "hi", "hello", "ok", "okay", "jarvis", "please", "can", "could", "you", "the"]

# Ways to leave voice mode. The last two are how the model sometimes mishears "stop listening"
STOP_PHRASES = ["stop listening", "back to typing", "stop listing", "stop listen"]

# Ways to leave voice mode that only count when they are all that was said
SHORT_STOP_PHRASES = ["stop", "stop now", "stop please"]

# Ways to start a note. Anything said after one of these is the note itself
NOTE_PHRASES = [
    "take a note", "make a note", "add a note", "save a note", "write a note",
    "take note", "take notes", "new note", "note down", "write down", "remember", "note",
]

# Little words between the note phrase and the note, like "remember to buy milk"
NOTE_JOINING_WORDS = ["that", "to", "saying"]

# Whisper adds these around words. They are taken off before matching
PUNCTUATION = ".,?!:;\"'()-\u2026\u2018\u2019\u201c\u201d"

# Ways to start an open command. The last two are how the model sometimes mishears "open"
OPEN_PHRASES = ["open", "oh penn", "oh pen"]

# Ways to start a calc command
CALC_WORDS = ["calc", "calculate"]

# Number words. Each word's place in the list gives its value, so "zero" is 0 and "twenty" is 2 tens
SMALL_NUMBERS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
                 "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]

# Words the model often "hears" in background noise
NOISE = ["", "the", "a", "huh", "uh", "um", "hmm", "oh", "you", "thank you", "thanks for watching"]

# These are filled in by start() and speak()
model = None
speaker_failed = False


# Say some text out loud, and wait until it's finished. If that fails, tell the user once and carry on.
# Returns False if the user pressed Ctrl+C
def speak(text):
    global speaker_failed
    if speaker_failed:
        return True
    speaker = None
    finished = True
    try:
        import pyttsx3
        # pyttsx3 goes silent if the same speaker is used twice, so make a new one
        # for each reply, then clear it away completely
        speaker = pyttsx3.init()
        speaker.say(text)
        speaker.runAndWait()
    except KeyboardInterrupt:
        finished = False
        if speaker is not None:
            speaker.stop()
    except Exception:
        speaker_failed = True
        print("(I can't speak out loud right now, so I'll just print my replies.)")
    del speaker
    gc.collect()
    return finished


# Forget anything typed during voice mode, so it doesn't run as a command afterwards
def forget_typing():
    try:
        import msvcrt  # Only Windows has this
        while msvcrt.kbhit():
            msvcrt.getwch()
    except ImportError:
        pass


# Get the speech model and microphone ready. Returns True if voice mode can start
def start():
    global model
    try:
        import sounddevice
        from faster_whisper import WhisperModel, download_model
    except Exception:
        print("Voice mode needs some extra libraries. The README explains how to set it up.")
        return False

    # Download the model the first time only
    try:
        if not (MODEL_FOLDER / "model.bin").is_file():
            print("I need to download my speech model once, about " + MODEL_SIZE + ". This can take a few minutes...")
            download_model(MODEL_NAME, output_dir=str(MODEL_FOLDER))
    except KeyboardInterrupt:
        print("Okay, I stopped the download.")
        return False
    except Exception:
        print("I couldn't download my speech model. Check your internet connection and try again.")
        return False

    # Load the model, unless it's still loaded from last time
    try:
        if model is None:
            print("Loading my speech model...")
            model = WhisperModel(str(MODEL_FOLDER), device="cpu", compute_type="int8")
    except KeyboardInterrupt:
        print("Okay, I stopped loading it.")
        return False
    except Exception:
        print("My speech model didn't load. Delete the folder " + MODEL_FOLDER.name + " and try again.")
        return False

    # Check that there is a microphone that can record for Whisper
    try:
        sounddevice.check_input_settings(samplerate=SAMPLE_RATE, channels=1, dtype="float32")
    except Exception:
        print("I can't find a working microphone. Check that it's plugged in and allowed in Windows settings.")
        return False

    return True


# Turn a number of seconds into a number of microphone pieces
def pieces_in(seconds):
    return round(seconds / SECONDS_PER_PIECE)


# Work out how loud a piece of sound is, from 0 (silence) to 1
def loudness(piece):
    return float((piece ** 2).mean() ** 0.5)


# Record one sentence. Returns None if nobody has spoken by the time to give up
def record(give_up_time):
    import numpy
    import sounddevice
    sounds = queue.Queue()

    # The microphone calls this again and again with small pieces of sound
    def save_sound(data, frames, when, status):
        sounds.put(data[:, 0].copy())

    # The microphone is only on inside this "with", so never while Jarvis is speaking
    with sounddevice.InputStream(samplerate=SAMPLE_RATE, blocksize=int(SAMPLE_RATE * SECONDS_PER_PIECE),
                                 channels=1, dtype="float32", callback=save_sound):
        for number in range(pieces_in(SECONDS_TO_SKIP)):
            sounds.get(timeout=MICROPHONE_TIMEOUT)

        # Measure the room noise, like a fan. The quietest piece is used in case someone is already talking
        noise = []
        for number in range(pieces_in(SECONDS_OF_ROOM_NOISE)):
            noise.append(loudness(sounds.get(timeout=MICROPHONE_TIMEOUT)))
        speech_level = max(min(noise) * TIMES_LOUDER, QUIETEST_SPEECH)
        print("Listening...")

        recording = []
        loud_pieces = 0
        quiet_pieces = 0
        while True:
            piece = sounds.get(timeout=MICROPHONE_TIMEOUT)
            recording.append(piece)

            # Count the loud pieces, and the quiet pieces since the last loud one
            if loudness(piece) >= speech_level:
                loud_pieces += 1
                quiet_pieces = 0
            else:
                quiet_pieces += 1

            # Nobody is speaking yet, so only keep the last moment of sound
            if loud_pieces == 0:
                recording = recording[-pieces_in(SECONDS_TO_KEEP_BEFORE):]
                if time.monotonic() >= give_up_time:
                    return None

            # The sentence is over. Return it, or ignore it if it was too short to be speech
            elif quiet_pieces >= pieces_in(SECONDS_OF_SILENCE) or len(recording) >= pieces_in(LONGEST_RECORDING):
                if loud_pieces >= pieces_in(SHORTEST_SPEECH):
                    return numpy.concatenate(recording)
                loud_pieces = 0


# Turn a recording into text, and print how long that took
def transcribe(recording):
    start_time = time.monotonic()
    parts, details = model.transcribe(recording, language="en", vad_filter=True,
                                      condition_on_previous_text=False, hotwords=HOTWORDS)
    # Whisper does the work while this line collects the parts
    text = " ".join(part.text.strip() for part in parts)
    seconds = time.monotonic() - start_time
    print("(Understanding that took " + str(round(seconds, 1)) + " seconds.)")
    return text


# Listen until the user finishes a sentence, and return it as text.
# Returns None if nobody spoke for a while, or if listening had to stop
def listen():
    give_up_time = time.monotonic() + SECONDS_BEFORE_GIVING_UP
    try:
        while time.monotonic() < give_up_time:
            recording = record(give_up_time)
            if recording is None:
                break
            # If it was only noise, listen again
            heard = transcribe(recording)
            if tidy(heard) not in NOISE:
                return heard
        print("I didn't hear anything, so I stopped listening.")
    except KeyboardInterrupt:
        print("Okay, I stopped listening.")
    except Exception:
        print("Something went wrong while listening, so I stopped. Check your microphone.")
    return None


# Take the capitals and punctuation off one word
def clean(word):
    return word.lower().strip(PUNCTUATION).replace("-", "")


# Clean every word, and take out any polite words at the start
def tidy(heard):
    words = [clean(word) for word in heard.split() if clean(word) != ""]
    while len(words) > 1 and words[0] in OPENING_WORDS:
        words.pop(0)
    return " ".join(words)


# Get the last few words exactly as they were heard, so notes keep their capitals and "10:30"
def last_words(heard, how_many):
    words = [word for word in heard.split() if clean(word) != ""]
    return " ".join(words[len(words) - how_many:]).rstrip(".")


# Turn number words into digits, so "two plus minus twenty-five" becomes "2 + -25". Knows words up to ninety-nine
def words_to_digits(heard):
    text = heard.lower().replace(",", "").replace("+", " + ").replace("plus", "+")
    for ten in TENS[2:]:
        text = text.replace(ten + "-", ten + " ")

    result = []
    sign = ""
    after_ten = False
    for word in text.split():
        word = word.rstrip(".?!")
        was_after_ten = after_ten
        after_ten = word in TENS[2:]

        # "Minus" makes a number negative only at the start or after "plus". "Five minus three" isn't adding
        if word in ["minus", "negative", "-"] and (len(result) == 0 or result[-1] == "+"):
            sign = "-"
            continue
        # "Two point five" becomes "2." here, and the 5 is joined on next
        if word == "point" and len(result) > 0 and result[-1][-1].isdigit():
            result[-1] += "."
            continue

        if word in SMALL_NUMBERS:
            word = str(SMALL_NUMBERS.index(word))
        elif after_ten:
            word = str(TENS.index(word) * 10)

        if len(result) > 0 and result[-1].endswith("."):
            result[-1] += word
        # "Twenty" then "five" is 25, so swap the 0 for the 5
        elif was_after_ten and len(word) == 1 and word in "123456789":
            result[-1] = result[-1][:-1] + word
        elif word != "":
            result.append(sign + word)
            sign = ""
    return " ".join(result)


# Get everything after "calc" exactly as it was heard, because tidy() would lose minus signs
def after_calc(heard):
    words = heard.split()
    while clean(words[0]) not in CALC_WORDS:
        words.pop(0)
    return " ".join(words[1:])


# Did the user ask to leave voice mode?
def wants_to_stop(heard):
    phrase = tidy(heard)
    return phrase in SHORT_STOP_PHRASES or any(stop in phrase for stop in STOP_PHRASES)


# Turn what was heard into a command and, for notes, the text of the note.
# If nothing matches, the command is just what was heard
def understand(heard):
    # Whisper sometimes joins two words, like "OpenSpotify", so split them again
    if heard.startswith("Open") and heard[4:5].isupper():
        heard = "Open " + heard[4:]

    phrase = tidy(heard)
    words = phrase.split()

    # Stopping comes first, so it always works
    if wants_to_stop(heard):
        return "stop listening", ""

    # Check notes next, so "take a note, call mum at lunch time" isn't mistaken for "time"
    for start_of_note in NOTE_PHRASES:
        if phrase == start_of_note or phrase.startswith(start_of_note + " "):
            note_words = phrase[len(start_of_note):].split()
            if len(note_words) > 0 and note_words[0] in NOTE_JOINING_WORDS:
                note_words.pop(0)
            return "note", last_words(heard, len(note_words))

    if len(words) > MOST_COMMAND_WORDS:
        return "too long", ""
    # Pass the numbers on as digits, so "calculate two plus three" becomes "calc 2 + 3"
    if len(words) > 0 and words[0] in CALC_WORDS:
        return ("calc " + words_to_digits(after_calc(heard))).strip(), ""
    # Check this before "open", so "open my notes" shows the notes
    if "notes" in words or "my note" in phrase:
        return "notes", ""
    # Check "open" before the rest, so "open date ideas" isn't mistaken for "date".
    # Keep the words after it, so Jarvis knows what to open
    for start_of_open in OPEN_PHRASES:
        if phrase == start_of_open or phrase.startswith(start_of_open + " "):
            return "open" + phrase[len(start_of_open):], ""
    # "by jarvis" is how the model sometimes mishears "bye jarvis"
    if "bye" in words or "goodbye" in words or phrase == "good bye" or phrase == "by jarvis":
        return "bye", ""
    if "time" in words:
        return "time", ""
    if "date" in words or "day" in words or "today" in words:
        return "date", ""
    if "help" in words or "what can you do" in phrase:
        return "help", ""
    return phrase, ""
