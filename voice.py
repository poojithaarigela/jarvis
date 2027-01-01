# Jarvis's voice: speaking out loud, listening, and matching phrases to commands.
# The voice libraries are only loaded when they are needed, so typing works without them.
import gc
import json
import queue
from pathlib import Path

# The speech model folder sits next to this file
MODEL_NAME = "vosk-model-small-en-in-0.4"
MODEL_FOLDER = Path(__file__).parent / MODEL_NAME

# Jarvis goes back to typing after this many silent tries, each this many seconds long
SILENT_TRIES = 3
SECONDS_PER_TRY = 8

# How much sound to throw away before listening, so Jarvis doesn't hear the end of its own reply
SECONDS_TO_SKIP = 0.5

# The microphone sends sound in pieces this many seconds long
SECONDS_PER_PIECE = 0.25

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

# Ways to start an open command. The last two are how the model sometimes mishears "open"
OPEN_PHRASES = ["open", "oh penn", "oh pen"]

# Short sounds the model often "hears" in background noise
NOISE = ["", "the", "a", "huh", "uh", "um", "hmm", "oh"]

# These are filled in by start() and speak()
model = None
sample_rate = 16000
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
    global model, sample_rate
    try:
        import sounddevice
        import vosk
    except Exception:
        print("Voice mode needs some extra libraries. Install them with:")
        print("  python -m pip install -r requirements.txt")
        return False

    if not MODEL_FOLDER.is_dir():
        print("I can't find my speech model, the folder " + MODEL_NAME + ".")
        print("The README explains how to download it.")
        return False

    try:
        if model is None:
            print("Loading my speech model...")
            vosk.SetLogLevel(-1)  # Hide Vosk's technical messages
            model = vosk.Model(str(MODEL_FOLDER))
    except KeyboardInterrupt:
        print("Okay, I stopped loading it.")
        return False
    except Exception:
        print("My speech model didn't load. Try downloading it again, as the README explains.")
        return False

    try:
        # Vosk likes 16000 samples a second. If the microphone can't do that, use its own rate
        try:
            sample_rate = 16000
            sounddevice.check_input_settings(samplerate=sample_rate, channels=1, dtype="int16")
        except Exception:
            sample_rate = int(sounddevice.query_devices(kind="input")["default_samplerate"])
            sounddevice.check_input_settings(samplerate=sample_rate, channels=1, dtype="int16")
    except Exception:
        print("I can't find a working microphone. Check that it's plugged in and allowed in Windows settings.")
        return False

    return True


# Listen until the user finishes a sentence, and return it as text.
# Returns None if nobody spoke for a while, or if listening had to stop
def listen():
    sounds = queue.Queue()

    # The microphone calls this again and again with small pieces of sound
    def save_sound(data, frames, time, status):
        sounds.put(bytes(data))

    try:
        import sounddevice
        import vosk
        recognizer = vosk.KaldiRecognizer(model, sample_rate)
        # The microphone is only on inside this "with", so never while Jarvis is speaking
        with sounddevice.RawInputStream(samplerate=sample_rate, blocksize=int(sample_rate * SECONDS_PER_PIECE),
                                        channels=1, dtype="int16", callback=save_sound):
            for piece in range(int(SECONDS_TO_SKIP / SECONDS_PER_PIECE)):
                sounds.get(timeout=MICROPHONE_TIMEOUT)
            print("Listening...")

            silent_tries = 0
            silent_seconds = 0
            while silent_tries < SILENT_TRIES:
                # AcceptWaveform returns True when it hears a pause
                if recognizer.AcceptWaveform(sounds.get(timeout=MICROPHONE_TIMEOUT)):
                    heard = json.loads(recognizer.Result())["text"]
                    if heard not in NOISE:
                        return heard

                # Check the words so far, so "stop listening" works even if others keep talking
                # ("partial" is missing just after a pause, so use "" then)
                words_so_far = json.loads(recognizer.PartialResult()).get("partial", "")
                if any(stop in words_so_far for stop in STOP_PHRASES):
                    return words_so_far

                # Count the silence, starting again whenever someone speaks
                if words_so_far in NOISE:
                    silent_seconds += SECONDS_PER_PIECE
                else:
                    silent_seconds = 0
                    silent_tries = 0
                if silent_seconds >= SECONDS_PER_TRY:
                    silent_seconds = 0
                    silent_tries += 1
            print("I didn't hear anything, so I stopped listening.")
    except KeyboardInterrupt:
        print("Okay, I stopped listening.")
    except Exception:
        print("I lost the microphone, so I stopped listening.")
    return None


# Take out punctuation and any polite words at the start
def tidy(heard):
    words = heard.lower().replace(",", " ").replace("?", " ").replace(".", " ").split()
    while len(words) > 1 and words[0] in OPENING_WORDS:
        words.pop(0)
    return " ".join(words)


# Did the user ask to leave voice mode?
def wants_to_stop(heard):
    phrase = tidy(heard)
    return phrase in SHORT_STOP_PHRASES or any(stop in phrase for stop in STOP_PHRASES)


# Turn what was heard into a command and, for notes, the text of the note.
# If nothing matches, the command is just what was heard
def understand(heard):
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
            return "note", " ".join(note_words)

    if len(words) > MOST_COMMAND_WORDS:
        return phrase, ""
    # "by jarvis" is how the model sometimes mishears "bye jarvis"
    if "bye" in words or "goodbye" in words or phrase == "good bye" or phrase == "by jarvis":
        return "bye", ""
    if "notes" in words or "my note" in phrase:
        return "notes", ""
    if "time" in words:
        return "time", ""
    if "date" in words or "day" in words or "today" in words:
        return "date", ""
    if "help" in words or "what can you do" in phrase:
        return "help", ""
    # Keep the name of the site, like "open student vault", so Jarvis knows what to open.
    # This comes last, so "open my notes" still shows the notes
    for start_of_open in OPEN_PHRASES:
        if phrase == start_of_open or phrase.startswith(start_of_open + " "):
            return "open" + phrase[len(start_of_open):], ""
    return phrase, ""
