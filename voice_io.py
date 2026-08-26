import speech_recognition as sr
import pyttsx3

def speak(text: str):
    """Convert text to speech and play it out loud."""
    engine = pyttsx3.init()
    engine.setProperty("rate", 170)  # speaking speed
    print(f"[Examiner]: {text}")
    engine.say(text)
    engine.runAndWait()


def listen(timeout: int = 8, phrase_time_limit: int = 30) -> str:
    
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening... speak your answer now.")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        try:
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
        except sr.WaitTimeoutError:
            print("No speech detected in time.")
            return ""

    try:
        text = recognizer.recognize_google(audio)
        print(f"[Student]: {text}")
        return text
    except sr.UnknownValueError:
        print("Could not understand the audio.")
        return ""
    except sr.RequestError as e:
        print(f"Speech recognition service error: {e}")
        return ""


if __name__ == "__main__":
    # Quick standalone test: run `python voice_io.py`
    speak("Hello, this is a test of the voice system. Please say something after the beep.")
    answer = listen()
    if answer:
        speak(f"You said: {answer}")
    else:
        speak("I did not catch that.")