import cactus


class TranscriptionError(Exception):
    pass


def transcribe_audio(audio_path: str) -> dict:
    """
    Transcribe a 16 kHz mono WAV file using Cactus Whistle.
    """

    try:
        result = cactus.transcribe(
            audio_path,
            language="en",
            word_timestamps=True,
        )

        if not isinstance(result, dict):
            raise TranscriptionError(
                "The transcription engine returned an invalid response."
            )

        text = result.get("text", "").strip()

        if not text:
            raise TranscriptionError(
                "No speech could be recognized in this recording."
            )

        return result

    except TranscriptionError:
        raise

    except Exception as exc:
        raise TranscriptionError(
            f"Transcription failed: {exc}"
        ) from exc