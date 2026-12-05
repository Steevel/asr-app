from pathlib import Path


class ExportError(Exception):
    pass


def save_text(text: str, output_path: str) -> str:
    try:
        path = Path(output_path)
        path.write_text(text, encoding="utf-8")
        return str(path)

    except Exception as exc:
        raise ExportError(
            f"Could not save transcript: {exc}"
        ) from exc


def format_timestamp(seconds: float) -> str:
    milliseconds = round(seconds * 1000)

    hours = milliseconds // 3_600_000
    milliseconds %= 3_600_000

    minutes = milliseconds // 60_000
    milliseconds %= 60_000

    secs = milliseconds // 1000
    milliseconds %= 1000

    return (
        f"{hours:02}:"
        f"{minutes:02}:"
        f"{secs:02},"
        f"{milliseconds:03}"
    )


def words_to_srt(
    words: list,
    max_chars: int = 42,
    max_duration: float = 5.0,
    max_words: int = 10,
) -> str:
    """
    Group word-level timestamps into subtitle blocks.
    """

    if not words:
        raise ExportError(
            "Word timestamps are unavailable. Cannot create SRT."
        )

    subtitles = []
    current_words = []

    def flush():
        if not current_words:
            return

        text = " ".join(
            str(item["word"]).strip()
            for item in current_words
        ).strip()

        if not text:
            return

        start = float(current_words[0]["start"])
        end = float(current_words[-1]["end"])

        subtitles.append(
            f"{len(subtitles) + 1}\n"
            f"{format_timestamp(start)} --> "
            f"{format_timestamp(end)}\n"
            f"{text}\n"
        )

    for word in words:
        try:
            item = {
                "word": str(word["word"]).strip(),
                "start": float(word["start"]),
                "end": float(word["end"]),
            }
        except (KeyError, TypeError, ValueError):
            continue

        if not item["word"] or item["end"] < item["start"]:
            continue

        if current_words:
            previous_end = current_words[-1]["end"]

            existing_text = " ".join(
                w["word"] for w in current_words
            )

            proposed_text = (
                existing_text + " " + item["word"]
            )

            should_flush = (
                item["start"] - previous_end > 0.8
                or item["end"] - current_words[0]["start"]
                > max_duration
                or len(proposed_text) > max_chars
                or len(current_words) >= max_words
            )

            if should_flush:
                flush()
                current_words.clear()

        current_words.append(item)

    flush()

    if not subtitles:
        raise ExportError(
            "No valid word timestamps were returned."
        )

    return "\n".join(subtitles)


def save_srt(words: list, output_path: str) -> str:
    try:
        content = words_to_srt(words)

        path = Path(output_path)
        path.write_text(content, encoding="utf-8")

        return str(path)

    except ExportError:
        raise

    except Exception as exc:
        raise ExportError(
            f"Could not save subtitles: {exc}"
        ) from exc