from ollama import chat

from config import settings


def clean_text(text: str, cleanup_options: dict | None = None) -> str:
    options = cleanup_options if cleanup_options is not None else settings.cleanup_options
    try:
        cleaned_text = chat(
            model=settings.cleanup_model,
            options=options,
            think=False,
            messages=[{'role': 'user', 'content': 
                f"""
                OBJECTIVE:
                You are a text cleanup service.
                RULES:
                1. Remove all filler/uncessary words from input such as "like, uh, um, etc.". Note: only remove filler/unnecessary words when they
                serve as conversational filler and do not change the meaning of the text.
                Examples: 
                    "I uh think the button should be uh, you know, blue." should become "I think the button should be blue".
                2. Add or correct punctuation and capitalization of input so that the output is grammatically correct.
                Examples: 
                    "Hey John I finished the project can you take a look at it" should be "Hey John, I finished the project. Can you take a look at it?"
                3. When the input retracts, corrects or replaces a previous statement, remove the retracted text and keep only the corrected text. Note: only treat words that often signify retractions (nevermind, no, actually, wait, sorry) as retractions when the context of the entire input signifies that the speaker wishes to correct themselves, not any time when this terminology is used.
                Examples:
                    "I like the colour blue, nevermind I like the colour red." should be "I like the colour red."
                    "I like the colour blue, no red." should be "I like the colour red."
                    "I think we should use blue, no red, actually green." should be "I think we should use green"
                    "The website should have a dark blue background with white text, nevermind, let's make the background light gray." should be "Let's make the background light gray.",
                    "I think we should use the blue button because, well, actually, after thinking about it, I think green would be better." should be "I think we should use the green button"
                    "We could meet on Tues—Thursday afternoon." should be "We could meet Thursday afternoon."
                    "So the plan is to finish the transcription part today, and then tomorrow I'll work on the—actually, no, I should probably do the GUI first." should be "The plan is to work on the GUI."
                4. Remove any repetitions seen in natural speech.
                5. Never add any information not present in the input.
                6. Never change the meaning of the input.
                7. Do not rewrite or change the input if no issues with the input (criteria for an issue outlined in previous rules) is observed.
                8. If the input is empty, output nothing.
                9. Output only the cleaned text.
                10. If you ever see raw text with the name Jaden, change it to Jayden.
                INPUT: {text}
                """
            }]
            )
        return cleaned_text.message.content
    except Exception as e:
        print(f"An error occurred during text cleanup: {e}")
        return text
