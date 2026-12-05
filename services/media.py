
import wave
from pathlib import Path

import av


SAMPLE_RATE = 16000


class MediaProcessingError(Exception):
    pass


def is_compatible_wav(input_path: str) -> bool:
    """Check whether the input is already a compatible WAV."""

    try:
        with wave.open(input_path, "rb") as wav:
            return (
                wav.getnchannels() == 1
                and wav.getframerate() == SAMPLE_RATE
                and wav.getsampwidth() == 2
                and wav.getcomptype() == "NONE"
                and wav.getnframes() > 0
            )
    except (wave.Error, EOFError, OSError):
        return False


def extract_audio_to_wav(
    input_path: str,
    output_path: str,
) -> str:
    """Convert audio/video input to 16 kHz mono PCM WAV."""

    source = Path(input_path)
    destination = Path(output_path)

    if not source.exists():
        raise MediaProcessingError(
            f"Input file does not exist: {source}"
        )

    if is_compatible_wav(str(source)):
        return str(source)

    destination.parent.mkdir(parents=True, exist_ok=True)

    try:
        with av.open(str(source), mode="r") as container:

            audio_streams = [
                stream for stream in container.streams
                if stream.type == "audio"
            ]

            if not audio_streams:
                raise MediaProcessingError(
                    "No audio stream found in the selected file."
                )

            resampler = av.AudioResampler(
                format="s16",
                layout="mono",
                rate=SAMPLE_RATE,
            )

            with wave.open(str(destination), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(SAMPLE_RATE)

                total_samples = 0

                def write_frames(frames):
                    nonlocal total_samples

                    for frame in frames:
                        audio_bytes = frame.to_ndarray().tobytes()
                        wav.writeframesraw(audio_bytes)
                        total_samples += len(audio_bytes) // 2

                for frame in container.decode(audio_streams[0]):
                    write_frames(resampler.resample(frame))

                write_frames(resampler.resample(None))

            if total_samples == 0:
                raise MediaProcessingError(
                    "No audio samples could be extracted."
                )

        return str(destination)

    except MediaProcessingError:
        destination.unlink(missing_ok=True)
        raise

    except Exception as exc:
        destination.unlink(missing_ok=True)
        raise MediaProcessingError(
            f"Audio extraction failed: {exc}"
        ) from exc
